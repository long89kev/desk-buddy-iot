"""State, durable telemetry, and device command lifecycle shared by all transports."""
import json
import math
import sqlite3
import threading
import time
import uuid
from pathlib import Path

from .presence import MODEL, PresenceState


class Conflict(ValueError):
    pass


class Core:
    DEVICES = {'desk-main': 'ESP32-S3 · cảm biến', 'relay-s3': 'ESP32-S3 · điều khiển'}

    def __init__(self, db_path, clock=time.time, mode='simulation'):
        if mode not in ('simulation','hardware'):raise ValueError('Invalid gateway mode')
        self.mode = mode
        self.clock = clock
        self.lock = threading.RLock()
        # Paho PUBACK callbacks take this lock, never the gateway lock.
        # Snapshot readers acquire the gateway lock before this one.
        self.cloud_ack_lock = threading.Lock()
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(db_path), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript('''
          PRAGMA journal_mode=WAL;
          CREATE TABLE IF NOT EXISTS telemetry(id INTEGER PRIMARY KEY, ts REAL, device TEXT, data TEXT);
          CREATE INDEX IF NOT EXISTS telemetry_time ON telemetry(ts);
          CREATE TABLE IF NOT EXISTS commands(
            id TEXT PRIMARY KEY, request_key TEXT UNIQUE, device TEXT, method TEXT, params TEXT,
            status TEXT, created REAL, updated REAL, source TEXT, message TEXT, cloud_id TEXT);
          CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, ts REAL, kind TEXT, message TEXT);
          CREATE TABLE IF NOT EXISTS detected_events(id INTEGER PRIMARY KEY, ts REAL, source TEXT, kind TEXT, data TEXT);
        ''')
        now = clock()
        self.db.execute("UPDATE commands SET status='timed_out', updated=?, message='Gateway đã khởi động lại' WHERE status='pending'", (now,))
        self.db.commit()
        self.started = now
        self.enabled = dict.fromkeys(self.DEVICES, True)
        self.seen = dict.fromkeys(self.DEVICES, None)
        self.values = {}
        self.sensor_seen = {}
        self.relays = {str(i): False if mode=='simulation' else None for i in range(1, 5)}
        self.device_simulated = dict.fromkeys(self.DEVICES,mode=='simulation')
        self.transport = {'status':'disabled','port':None}
        self.scenario = 'normal'
        self.auto_off = False
        self.absent_since = None
        self.hot = False
        self.last_sample = float('-inf')
        self.last_prune = now
        self.pomodoro = {'status': 'idle', 'duration': 1500, 'remaining': 1500, 'deadline': None, 'sessions': 0}
        self.cloud = {'status': 'disabled', 'message': 'Chưa cấu hình', 'last_publish': None}
        self.presence = PresenceState(clock, self._ai_event, self._ai_sample)
        self.event('info', 'Gateway khởi động ở chế độ giả lập. Chưa kết nối phần cứng.' if mode=='simulation' else 'Chế độ phần cứng: đang chờ USB Serial.')
        self.tick()

    def close(self):
        with self.lock:
            self.db.close()

    def event(self, kind, message):
        with self.lock:
            self.db.execute('INSERT INTO events(ts,kind,message) VALUES(?,?,?)', (self.clock(), kind, message))
            self.db.commit()

    def online(self, device):
        return bool(self.enabled[device] and self.seen[device] is not None and self.clock() - self.seen[device] < 6)

    @staticmethod
    def validate_relay(params):
        if not isinstance(params, dict) or set(params) != {'channel', 'value'}:
            raise ValueError('params phải gồm channel và value')
        if type(params['channel']) is not int or params['channel'] not in range(1, 5):
            raise ValueError('channel phải là số nguyên từ 1 đến 4')
        if type(params['value']) is not bool:
            raise ValueError('value phải là true hoặc false')

    def command(self, device, method, params, source='dashboard', request_key=None, cloud_id=None):
        if device != 'relay-s3' or method != 'setRelay':
            raise ValueError('Chỉ hỗ trợ relay-s3 / setRelay')
        self.validate_relay(params)
        if request_key is not None and (not isinstance(request_key, str) or not 1 <= len(request_key) <= 160):
            raise ValueError('request_id không hợp lệ')
        with self.lock:
            if request_key:
                old = self.db.execute('SELECT * FROM commands WHERE request_key=?', (request_key,)).fetchone()
                if old:
                    result = self.decode_command(old)
                    if result['device'] != device or result['method'] != method or result['params'] != params:
                        raise Conflict('request_id đã được dùng cho lệnh khác')
                    return result
            if not self.online(device):
                raise Conflict('Thiết bị đang offline; chưa gửi lệnh')
            for row in self.db.execute("SELECT params FROM commands WHERE device=? AND status='pending'", (device,)):
                if json.loads(row['params'])['channel'] == params['channel']:
                    raise Conflict('Kênh này đang chờ thiết bị xác nhận')
            now = self.clock()
            cid = str(uuid.uuid4())
            self.db.execute('INSERT INTO commands VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                            (cid, request_key, device, method, json.dumps(params), 'pending', now, now,
                             source, 'Đang chờ thiết bị xác nhận', json.dumps(cloud_id) if cloud_id is not None else None))
            self.db.commit()
            return self.get_command(cid)

    @staticmethod
    def decode_command(row):
        result = dict(row)
        result['params'] = json.loads(result['params'])
        result['cloud_id'] = json.loads(result['cloud_id']) if result['cloud_id'] else None
        result.pop('request_key', None)
        return result

    def get_command(self, cid):
        with self.lock:
            row = self.db.execute('SELECT * FROM commands WHERE id=?', (cid,)).fetchone()
            return self.decode_command(row) if row else None

    def configure_simulation(self, body):
        if self.mode != 'simulation':raise Conflict('Simulation controls are disabled in hardware mode')
        if not isinstance(body, dict) or not body or set(body) - {'scenario', 'device', 'enabled', 'auto_off'}:
            raise ValueError('Cấu hình giả lập không hợp lệ')
        if 'scenario' in body and body['scenario'] not in ('normal', 'hot', 'away'):
            raise ValueError('Kịch bản không hợp lệ')
        if ('device' in body) != ('enabled' in body):
            raise ValueError('Cần cả device và enabled')
        if 'device' in body and (body['device'] not in self.DEVICES or type(body['enabled']) is not bool):
            raise ValueError('Thiết bị hoặc enabled không hợp lệ')
        if 'auto_off' in body and type(body['auto_off']) is not bool:
            raise ValueError('auto_off phải là boolean')
        with self.lock:
            if 'scenario' in body:
                self.scenario = body['scenario']
            if 'auto_off' in body:
                self.auto_off = body['auto_off']
            if 'device' in body:
                d = body['device']
                self.enabled[d] = body['enabled']
                if not body['enabled']:
                    self.seen[d] = None
                self.event('info', f"{d}: {'bật' if body['enabled'] else 'ngắt'} giả lập")

    def timer(self, action, minutes=None):
        if action not in ('start', 'pause', 'reset'):
            raise ValueError('Thao tác Pomodoro không hợp lệ')
        if minutes is not None and (type(minutes) is not int or not 1 <= minutes <= 120):
            raise ValueError('Thời lượng phải từ 1 đến 120 phút')
        with self.lock:
            p = self.pomodoro
            self._timer_tick()
            if action == 'reset':
                duration = (minutes * 60) if minutes is not None else p['duration']
                p.update(status='idle', duration=duration, remaining=duration, deadline=None)
            elif action == 'pause' and p['status'] == 'running':
                p.update(status='paused', deadline=None)
            elif action == 'start' and p['status'] != 'running':
                if p['status'] in ('idle', 'finished'):
                    duration = (minutes * 60) if minutes is not None else p['duration']
                    p.update(duration=duration, remaining=duration)
                p.update(status='running', deadline=self.clock()+p['remaining'])

    def _timer_tick(self):
        p = self.pomodoro
        if p['status'] == 'running':
            p['remaining'] = max(0, math.ceil(p['deadline'] - self.clock()))
            if p['remaining'] == 0:
                p.update(status='finished', deadline=None, sessions=p['sessions']+1)
                self.event('success', 'Hoàn thành một phiên tập trung. Đến lúc nghỉ ngắn!')

    def tick(self):
        with self.lock:
            now = self.clock()
            self.presence.expire()
            self._ai_rules()
            if self.mode == 'hardware':
                self._hardware_sensor_rules()
                self._timer_tick()
                self.db.execute("UPDATE commands SET status='timed_out',updated=?,message='Hết 8 giây chờ xác nhận' WHERE status='pending' AND created<=?",(now,now-8))
                self._prune(now)
                self.db.commit()
                return
            phase = (now-self.started)/25
            if self.enabled['desk-main']:
                self.seen['desk-main'] = now
                self.values = {'temperature': round((33 if self.scenario == 'hot' else 27)+.6*math.sin(phase), 1),
                               'humidity': round(62+3*math.sin(phase*.7), 1),
                               'light': round(60+8*math.sin(phase*.4)),
                               'presence': self.scenario != 'away'}
            if self.enabled['relay-s3']:
                self.seen['relay-s3'] = now
            for row in self.db.execute("SELECT * FROM commands WHERE status='pending'").fetchall():
                age = now-row['created']
                if age >= 8:
                    self.db.execute("UPDATE commands SET status='timed_out', updated=?, message=? WHERE id=?", (now, 'Hết 8 giây chờ xác nhận', row['id']))
                    self.event('warning', 'Lệnh relay hết thời gian chờ; giữ trạng thái đã xác nhận gần nhất.')
                elif age >= .65 and self.online(row['device']):
                    p = json.loads(row['params'])
                    self.relays[str(p['channel'])] = p['value']
                    self.db.execute("UPDATE commands SET status='acknowledged', updated=?, message=? WHERE id=?", (now, 'Thiết bị giả đã xác nhận', row['id']))
                    self.event('success', f"Relay {p['channel']}: {'bật' if p['value'] else 'tắt'} · đã xác nhận")
            self.db.commit()
            if self.online('desk-main'):
                hot = self.values['temperature'] > 30
                if hot and not self.hot:
                    self.event('warning', 'Nhiệt độ vượt 30 °C. Kiểm tra thông gió tại bàn.')
                self.hot = hot
                if not self.values['presence']:
                    if self.absent_since is None:
                        self.absent_since = now
                    if self.auto_off and now-self.absent_since >= 10 and self.online('relay-s3'):
                        pending = [json.loads(r[0])['channel'] for r in self.db.execute("SELECT params FROM commands WHERE status='pending'")]
                        for ch, on in self.relays.items():
                            if on and int(ch) not in pending:
                                self.command('relay-s3', 'setRelay', {'channel': int(ch), 'value': False}, source='rule')
                else:
                    self.absent_since = None
            else:
                self.absent_since = None
            self._timer_tick()
            if now-self.last_sample >= 2:
                for d in self.DEVICES:
                    if self.online(d):
                        values = self.values if d == 'desk-main' else {f'relay_{k}': v for k,v in self.relays.items()}
                        self.db.execute('INSERT INTO telemetry(ts,device,data) VALUES(?,?,?)', (now,d,json.dumps(values)))
                self.last_sample = now
                self.db.commit()
            self._prune(now)

    def _prune(self, now):
        if now-self.last_prune >= 120:
            for table,limit in [('telemetry',20000),('events',1000),('detected_events',5000)]:
                self.db.execute(f'DELETE FROM {table} WHERE id NOT IN (SELECT id FROM {table} ORDER BY id DESC LIMIT ?)', (limit,))
            self.db.execute("DELETE FROM commands WHERE status!='pending' AND id NOT IN (SELECT id FROM commands ORDER BY created DESC LIMIT 1000)")
            self.db.commit()
            self.last_prune = now

    def _ai_event(self, kind, data):
        self.db.execute('INSERT INTO detected_events(ts,source,kind,data) VALUES(?,?,?,?)',
                        (self.clock(), 'gateway-ai', kind, json.dumps(data)))
        self.db.commit()

    def _ai_sample(self, data):
        self.db.execute('INSERT INTO telemetry(ts,device,data) VALUES(?,?,?)',
                        (self.clock(), 'gateway-ai', json.dumps({**data, 'simulated':False})))
        self.db.commit()

    def ai_start(self, source, replay, model=MODEL):
        with self.lock:self.presence.start(source, replay, model)

    def ai_finish(self, status='stopped', error=None):
        with self.lock:self.presence.finish(status, error)

    def ai_observe(self, count, score, inference_ms, frame):
        with self.lock:return self.presence.observe(count, score, inference_ms, frame)

    def ai_configure(self, body):
        with self.lock:self.presence.configure(body)

    def _ai_rules(self):
        ai = self.presence
        # Recorded footage never controls physical outputs. Missing frames are unknown.
        if not ai.policy['auto_off'] or ai.data['replay'] or not ai.telemetry()['ai_online'] or not ai.data['away']:
            return
        if not self.online('relay-s3'):return
        pending = [json.loads(r[0])['channel'] for r in self.db.execute("SELECT params FROM commands WHERE status='pending'")]
        for channel, on in self.relays.items():
            if on is True and int(channel) not in pending:
                self.command('relay-s3', 'setRelay', {'channel':int(channel), 'value':False}, source='ai-rule')

    def _hardware_sensor_rules(self):
        if not self.online('desk-main') or self.clock()-self.sensor_seen.get('temperature',0) >= 6:return
        temperature = self.values['temperature']
        hot = temperature > 30 or (self.hot and temperature > 29)
        if hot != self.hot:
            self.db.execute('INSERT INTO detected_events(ts,source,kind,data) VALUES(?,?,?,?)',
                            (self.clock(),'desk-main','temperature_high' if hot else 'temperature_normal',
                             json.dumps({'temperature':self.values['temperature'],'simulated':self.device_simulated['desk-main']})))
            self.event('warning' if hot else 'success', 'Nhiệt độ vượt 30 °C. Kiểm tra thông gió tại bàn.' if hot else 'Nhiệt độ đã về bình thường.')
        self.hot = hot

    def history(self, limit=180):
        with self.lock:
            return [{'ts':r['ts'], **json.loads(r['data'])} for r in reversed(self.db.execute("SELECT ts,data FROM telemetry WHERE device='desk-main' ORDER BY id DESC LIMIT ?",(limit,)).fetchall())]

    def hardware_frame(self, frame):
        from .serial_transport import validate_frame
        validate_frame(frame)
        if self.mode != 'hardware':raise ValueError('Hardware frames disabled in simulation mode')
        with self.lock:
            device=frame['device'];kind=frame['type'];now=self.clock()
            if kind=='ack':
                cmd=self.get_command(frame['id'])
                if not cmd or cmd['status']!='pending' or cmd['device']!=device or now-cmd['created']>=8:
                    return False
                desired=cmd['params'];confirmed=frame['state'][str(desired['channel'])]
                if frame['ok'] and confirmed!=desired['value']:raise ValueError('ACK state does not match requested state')
                self.relays.update(frame['state'])
                self.db.execute('UPDATE commands SET status=?,updated=?,message=? WHERE id=?',
                    ('acknowledged' if frame['ok'] else 'failed',now,'Bo relay đã xác nhận GPIO' if frame['ok'] else 'Bo relay từ chối lệnh',frame['id']))
            elif device=='relay-s3':self.relays.update(frame['state'])
            elif kind=='telemetry':
                self.values.update(frame['values'])
                self.sensor_seen.update({key:now for key in frame['values']})
            self.seen[device]=now
            if 'simulated' in frame:self.device_simulated[device]=frame['simulated']
            if kind in ('telemetry','ack'):
                values=dict(frame['values']) if device=='desk-main' else {f'relay_{k}':v for k,v in self.relays.items()}
                values['simulated']=self.device_simulated[device]
                self.db.execute('INSERT INTO telemetry(ts,device,data) VALUES(?,?,?)',(now,device,json.dumps(values)))
            self.db.commit()
            return True

    def hardware_disconnected(self):
        with self.lock:
            for device in self.DEVICES:self.seen[device]=None
            self.values.clear();self.sensor_seen.clear()

    def samples(self):
        with self.lock:
            return [dict(r) for r in self.db.execute('SELECT ts,device,data FROM telemetry ORDER BY id DESC LIMIT 20000')]

    def detected_events(self, limit=100):
        with self.lock:
            return [{**dict(row),'data':json.loads(row['data'])} for row in self.db.execute('SELECT * FROM detected_events ORDER BY id DESC LIMIT ?', (limit,))]

    def snapshot(self):
        with self.lock:
            self._timer_tick()
            commands = [self.decode_command(r) for r in self.db.execute('SELECT * FROM commands ORDER BY created DESC LIMIT 30')]
            with self.cloud_ack_lock:
                cloud = dict(self.cloud)
            return {'app': 'desk-buddy', 'mode': self.mode, 'ts': self.clock(), 'started': self.started,
                    'devices': [{'id':d,'name':n,'online':self.online(d),'enabled':self.enabled[d],'last_seen':self.seen[d],'simulated':self.device_simulated[d]} for d,n in self.DEVICES.items()],
                    'sensors':{k:v for k,v in self.values.items() if self.mode=='simulation' or self.clock()-self.sensor_seen.get(k,0)<6}, 'relays':dict(self.relays), 'history':self.history(),
                    'commands':commands, 'events':[dict(r) for r in self.db.execute('SELECT * FROM events ORDER BY id DESC LIMIT 20')],
                    'simulation':{'scenario':self.scenario,'auto_off':self.auto_off},
                    'pomodoro':dict(self.pomodoro), 'cloud':cloud, 'transport':dict(self.transport),
                    'ai':self.presence.snapshot(), 'detected_events':self.detected_events(20)}
