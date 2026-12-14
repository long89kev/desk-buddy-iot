"""Optional ThingsBoard-compatible Gateway MQTT adapter; disabled without configuration."""
import json
import logging
import os
import re
import threading

LOG = logging.getLogger(__name__)
RPC_TOPIC = 'v1/gateway/rpc'


def telemetry_payload(state):
    result = {}
    for device in state['devices']:
        if not device['online']:
            continue
        values = dict(state['sensors']) if device['id'] == 'desk-main' else {f'relay_{k}':v for k,v in state['relays'].items()}
        values['simulated'] = device.get('simulated',state['mode']=='simulation')
        values={k:v for k,v in values.items() if v is not None}
        if len(values)==1:continue
        result[device['id']] = [{'ts':int(state['ts']*1000),'values':values}]
    return result


def mqtt_examples(state):
    return {'connect':[{'topic':'v1/gateway/connect','payload':{'device':d['id']}} for d in state['devices']],
            'telemetry':{'topic':'v1/gateway/telemetry','payload':telemetry_payload(state)},
            'rpc_request':{'topic':RPC_TOPIC,'payload':{'device':'relay-s3','data':{'id':1,'method':'setRelay','params':{'channel':1,'value':True}}}},
            'rpc_reply_after_ack':{'topic':RPC_TOPIC,'payload':{'device':'relay-s3','id':1,'data':{'success':True,'channel':1,'value':True}}}}


class Bridge:
    def __init__(self, core, settings=None, client_factory=None):
        self.core = core
        self.settings = settings if settings is not None else os.environ
        self.client_factory = client_factory
        self.client = None
        self.connected = False
        self.announced = set()
        self.awaiting = {}
        self.last_sent = 0
        self.last_gateway_sent = None
        self.last_monitoring_signature = None
        # Under cloud_ack_lock. core.lock still serializes publish calls.
        self.pending_mids = {}
        self._early_acks = None

    def status(self, status, message):
        with self.core.lock:
            self.core.cloud.update(status=status,message=message)

    def start(self):
        host = self.settings.get('COREIOT_HOST','').strip()
        token = self.settings.get('COREIOT_TOKEN','')
        if not host and not token:
            return
        if not host or not token or '://' in host or '/' in host:
            self.status('error','Cần COREIOT_HOST dạng hostname và COREIOT_TOKEN')
            return
        try:
            if self.client_factory:
                self.client = self.client_factory()
            else:
                import paho.mqtt.client as mqtt
                self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
            self.client.username_pw_set(token)
            tls = self.settings.get('COREIOT_TLS','1') != '0'
            if tls:
                self.client.tls_set()
            self.client.max_queued_messages_set(100)
            self.client.reconnect_delay_set(min_delay=1,max_delay=30)
            self.client.on_connect = self.on_connect
            self.client.on_disconnect = self.on_disconnect
            self.client.on_message = self.on_message
            self.client.on_publish = self.on_publish
            port = int(self.settings.get('COREIOT_PORT', '8883' if tls else '1883'))
            if not 1 <= port <= 65535:
                raise ValueError('port')
            self.status('connecting','Đang kết nối MQTT')
            self.client.connect_async(host,port,keepalive=30)
            self.client.loop_start()
        except ImportError:
            self.status('error','Thiếu paho-mqtt; xem hướng dẫn cài MQTT tùy chọn')
        except Exception:
            self.status('error','Không khởi tạo được MQTT; kiểm tra cấu hình và chứng chỉ')
            LOG.warning('MQTT initialization failed (credentials omitted)')

    def on_connect(self, client, userdata, flags, reason_code, properties=None):
        if reason_code != 0:
            self.connected = False
            self.status('error','Broker từ chối kết nối MQTT')
            return
        with self.core.lock:
            self.connected = True
            self.announced.clear()
            self.status('connected','MQTT đã kết nối')
            self.last_sent = 0
            self.last_gateway_sent = None
            with self.core.cloud_ack_lock:
                self.pending_mids.clear()
                self.core.cloud.update(last_broker_ack=None,last_gateway_ack=None,last_telemetry_ack=None,
                                       gateway_last_publish=None,ack_count=0)
        client.subscribe(RPC_TOPIC,qos=1)

    def on_disconnect(self, client, userdata, flags, reason_code, properties=None):
        with self.core.lock:
            self.connected = False
            self.announced.clear()
            self.status('disconnected','MQTT mất kết nối; đang thử lại')
            with self.core.cloud_ack_lock:
                self.pending_mids.clear()

    def publish(self, topic, payload):
        with self.core.lock:
            data = json.dumps(payload, ensure_ascii=False)
            with self.core.cloud_ack_lock:
                self._early_acks = {}
            info = None
            try:
                # Paho may call on_publish while holding its outbound lock.
                # Do not hold cloud_ack_lock across a call into Paho.
                info = self.client.publish(topic, data, qos=1)
                return info
            finally:
                with self.core.cloud_ack_lock:
                    early = self._early_acks
                    self._early_acks = None
                    mid = getattr(info, 'mid', None)
                    if info is not None and info.rc == 0 and mid is not None:
                        if mid in early:
                            self._record_ack(topic, *early[mid])
                        else:
                            self.pending_mids[mid] = topic

    def _record_ack(self, topic, received_at, failed):
        # Caller holds cloud_ack_lock.
        if failed:
            return
        self.core.cloud['last_broker_ack'] = received_at
        self.core.cloud['ack_count'] = self.core.cloud.get('ack_count', 0) + 1
        if topic == 'v1/devices/me/telemetry':
            self.core.cloud['last_gateway_ack'] = received_at
        elif topic == 'v1/gateway/telemetry':
            self.core.cloud['last_telemetry_ack'] = received_at

    def on_publish(self, client, userdata, mid, reason_code=None, properties=None):
        if client is not self.client:
            return
        received = (self.core.clock(), bool(getattr(reason_code, 'is_failure', False)))
        with self.core.cloud_ack_lock:
            topic = self.pending_mids.pop(mid, None)
            if topic is not None:
                self._record_ack(topic, *received)
            elif self._early_acks is not None:
                # Publish has not returned its MID yet. Keep just this send's ACKs.
                self._early_acks.setdefault(mid, received)

    def on_message(self, client, userdata, msg):
        if msg.topic != RPC_TOPIC:
            return
        try:
            obj = json.loads(msg.payload)
            if not isinstance(obj,dict) or not isinstance(obj.get('data'),dict) or 'method' not in obj['data']:
                return  # Ignore our own replies on the shared request/reply topic.
            data = obj['data']
            rid = data.get('id')
            device = obj.get('device')
            if type(rid) not in (int,str) or len(str(rid)) > 80 or not isinstance(device,str):
                return
            try:
                result = self.core.command(device,data.get('method'),data.get('params'),source='coreiot',
                                           request_key=f'rpc:{device}:{type(rid).__name__}:{rid}',cloud_id=rid)
                with self.core.lock:
                    self.awaiting[result['id']] = (device,rid)
            except ValueError as exc:
                self.publish(RPC_TOPIC,{'device':device,'id':rid,'data':{'success':False,'error':str(exc)}})
        except (ValueError,TypeError,KeyError):
            LOG.warning('Ignored malformed MQTT RPC')

    def tick(self):
        if not self.connected:
            return
        with self.core.lock:
            state = self.core.snapshot()
            online = {d['id'] for d in state['devices'] if d['online']}
            for device in online-self.announced:
                self.publish('v1/gateway/connect',{'device':device})
                simulated=next(d['simulated'] for d in state['devices'] if d['id']==device)
                self.publish('v1/gateway/attributes',{device:{'simulated':simulated,'project':'Desk Buddy'}})
            for device in self.announced-online:
                self.publish('v1/gateway/disconnect',{'device':device})
            self.announced = online
            # Device API telemetry belongs to the gateway entity itself.
            # Gateway API telemetry below belongs to downstream child entities.
            ai_values=state.get('ai',{}).get('telemetry',{})
            camera=ai_values.get('ai_presence') if ai_values.get('ai_online') and ai_values.get('ai_replay') is False else None
            camera_state={True:'present',False:'absent',None:'unknown'}[camera]
            signature=tuple(ai_values.get(k) for k in ('ai_online','ai_status','ai_presence','ai_replay','ai_away_threshold_s'))
            interval=2 if ai_values.get('ai_online') else 10
            if self.last_gateway_sent is None or signature!=self.last_monitoring_signature or state['ts']-self.last_gateway_sent >= interval:
                info = self.publish('v1/devices/me/telemetry',{
                    'ts':int(state['ts']*1000),
                    'values':{'gateway_online':True,'connected_devices':len(online),
                              'uptime_s':max(0,int(state['ts']-state['started'])),'simulated':state['mode']=='simulation',
                              'webcam_presence_state':camera_state, **ai_values}})
                if info.rc == 0:
                    self.last_gateway_sent = state['ts']
                    self.last_monitoring_signature = signature
                    self.core.cloud['gateway_last_publish'] = state['ts']
            for cid,(device,rid) in list(self.awaiting.items()):
                cmd = self.core.get_command(cid)
                if cmd and cmd['status'] != 'pending':
                    ok = cmd['status'] == 'acknowledged'
                    data = {'success':ok, **cmd['params']} if ok else {'success':False,'error':cmd['message']}
                    info = self.publish(RPC_TOPIC,{'device':device,'id':rid,'data':data})
                    if info.rc == 0:
                        del self.awaiting[cid]
            if state['ts']-self.last_sent >= 2:
                payload = telemetry_payload(state)
                if payload:
                    info = self.publish('v1/gateway/telemetry',payload)
                    if info.rc == 0:
                        self.core.cloud['last_publish'] = state['ts']
                self.last_sent = state['ts']

    def stop(self):
        if self.client:
            self.client.disconnect()
            self.client.loop_stop()


class BridgeManager:
    """Serialize connection changes with the worker. Credentials stay in process memory."""
    def __init__(self, core, factory=Bridge):
        self.core = core
        self.factory = factory
        self.lock = threading.RLock()
        self.bridge = factory(core)

    @staticmethod
    def validate(body):
        if not isinstance(body, dict) or set(body) != {'host','port','tls','token'}:
            raise ValueError('Cần host, port, tls và token')
        host, port, tls, token = (body[k] for k in ('host','port','tls','token'))
        if not isinstance(host,str) or len(host) > 253 or not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?',host):
            raise ValueError('Hostname MQTT không hợp lệ')
        if type(port) is not int or not 1 <= port <= 65535 or type(tls) is not bool:
            raise ValueError('Cổng hoặc TLS không hợp lệ')
        if not isinstance(token,str) or not 1 <= len(token) <= 4096 or token != token.strip():
            raise ValueError('Access token không hợp lệ')
        return {'COREIOT_HOST':host,'COREIOT_PORT':str(port),'COREIOT_TLS':'1' if tls else '0','COREIOT_TOKEN':token}

    def connect(self, body):
        settings = self.validate(body)  # Reject before interrupting an existing connection.
        with self.lock:
            self.bridge.stop()
            self.bridge = self.factory(self.core, settings=settings)
            with self.core.lock:
                self.core.cloud.update(status='connecting',message='Đang kết nối MQTT',last_publish=None,
                                       host=body['host'],port=body['port'],tls=body['tls'])
            self.bridge.start()

    def start(self):
        with self.lock:self.bridge.start()

    def tick(self):
        with self.lock:self.bridge.tick()

    def disconnect(self):
        with self.lock:
            self.bridge.stop()
            self.bridge = self.factory(self.core,settings={})
            with self.core.lock:
                self.core.cloud.update(status='disabled',message='Đã ngắt MQTT',last_publish=None)

    def stop(self):
        with self.lock:self.bridge.stop()
