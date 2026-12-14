import json
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from gateway.core import Core, Conflict
from gateway.mqtt_bridge import Bridge, BridgeManager, telemetry_payload, RPC_TOPIC
from gateway.server import make_server


class Clock:
    def __init__(self):self.value=1800000000.0
    def __call__(self):return self.value
    def advance(self,n):self.value+=n


class CoreFixture(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'test.sqlite3'
        self.clock=Clock();self.core=Core(self.path,clock=self.clock)
    def tearDown(self):self.core.close();self.tmp.cleanup()
    def command(self,**kw):return self.core.command('relay-s3','setRelay',{'channel':1,'value':True},**kw)


class CoreTests(CoreFixture):
    def test_command_requires_ack(self):
        cmd=self.command();self.assertFalse(self.core.relays['1']);self.assertEqual(cmd['status'],'pending')
        self.clock.advance(.7);self.core.tick()
        self.assertTrue(self.core.relays['1']);self.assertEqual(self.core.get_command(cmd['id'])['status'],'acknowledged')
    def test_strict_types(self):
        for params in [{'channel':True,'value':True},{'channel':1,'value':'false'},{'channel':5,'value':True},None,{'channel':1,'value':True,'pin':4}]:
            with self.assertRaises(ValueError):self.core.command('relay-s3','setRelay',params)
    def test_idempotency_and_conflict(self):
        a=self.command(request_key='same');b=self.command(request_key='same');self.assertEqual(a['id'],b['id'])
        with self.assertRaises(Conflict):self.core.command('relay-s3','setRelay',{'channel':1,'value':False},request_key='same')
        with self.assertRaises(Conflict):self.command()
    def test_offline_device_rejects_new_command(self):
        self.core.configure_simulation({'device':'relay-s3','enabled':False})
        with self.assertRaises(Conflict):self.command()
    def test_pending_timeout_does_not_change_reported_state(self):
        cmd=self.command();self.core.configure_simulation({'device':'relay-s3','enabled':False})
        self.clock.advance(9);self.core.tick()
        self.assertEqual(self.core.get_command(cmd['id'])['status'],'timed_out');self.assertFalse(self.core.relays['1'])
        self.core.configure_simulation({'device':'relay-s3','enabled':True});self.core.tick()
        self.assertFalse(self.core.relays['1'])
    def test_telemetry_history_does_not_fabricate_offline_samples(self):
        before=len(self.core.history());self.core.configure_simulation({'device':'desk-main','enabled':False})
        self.clock.advance(3);self.core.tick();self.assertEqual(len(self.core.history()),before)
        payload=telemetry_payload(self.core.snapshot());self.assertNotIn('desk-main',payload)
    def test_heat_alarm_transition_does_not_spam(self):
        self.core.configure_simulation({'scenario':'hot'});self.core.tick();self.core.tick()
        warnings=[e for e in self.core.snapshot()['events'] if e['kind']=='warning'];self.assertEqual(len(warnings),1)
    def test_away_rule_and_ack(self):
        self.command();self.clock.advance(1);self.core.tick()
        self.core.configure_simulation({'scenario':'away','auto_off':True});self.core.tick()
        self.clock.advance(11);self.core.tick();self.assertTrue(self.core.relays['1'])
        self.clock.advance(1);self.core.tick();self.assertFalse(self.core.relays['1'])
        self.assertEqual(self.core.snapshot()['commands'][0]['source'],'rule')
    def test_timer_pause_resume_finish_once(self):
        self.core.timer('start',1);self.clock.advance(20);self.core.timer('pause')
        self.assertEqual(self.core.pomodoro['remaining'],40)
        self.clock.advance(100);self.core.tick();self.assertEqual(self.core.pomodoro['remaining'],40)
        self.core.timer('start');self.clock.advance(40);self.core.tick();self.core.tick()
        self.assertEqual(self.core.pomodoro['sessions'],1);self.assertEqual(self.core.pomodoro['status'],'finished')
    def test_pending_interrupted_on_restart_and_telemetry_persists(self):
        cmd=self.command();self.core.close();self.core=Core(self.path,clock=self.clock)
        self.assertEqual(self.core.get_command(cmd['id'])['status'],'timed_out');self.assertGreaterEqual(len(self.core.history()),1)
    def test_simulation_validation_is_atomic(self):
        with self.assertRaises(ValueError):self.core.configure_simulation({'scenario':'hot','enabled':'yes','device':'relay-s3'})
        self.assertEqual(self.core.scenario,'normal')


class MQTTTests(CoreFixture):
    class Client:
        def __init__(self):self.messages=[]
        def subscribe(self,*args,**kw):pass
        def publish(self,topic,payload,qos=1):self.messages.append((topic,json.loads(payload)));return SimpleNamespace(rc=0)
    def setUp(self):
        super().setUp();self.client=self.Client();self.bridge=Bridge(self.core,settings={});self.bridge.client=self.client
        self.bridge.on_connect(self.client,None,None,0)
    def request(self,rid=1,params=None):
        msg=SimpleNamespace(topic=RPC_TOPIC,payload=json.dumps({'device':'relay-s3','data':{'id':rid,'method':'setRelay','params':params or {'channel':1,'value':True}}}).encode())
        self.bridge.on_message(self.client,None,msg)
    def test_rpc_reply_only_after_device_ack(self):
        self.request();self.bridge.tick()
        self.assertFalse(any(topic==RPC_TOPIC for topic,_ in self.client.messages))
        self.clock.advance(1);self.core.tick();self.bridge.tick()
        replies=[obj for topic,obj in self.client.messages if topic==RPC_TOPIC]
        self.assertEqual(replies[-1],{'device':'relay-s3','id':1,'data':{'success':True,'channel':1,'value':True}})
    def test_rpc_failure_for_offline_node(self):
        self.core.configure_simulation({'device':'relay-s3','enabled':False});self.request()
        self.assertFalse(self.client.messages[-1][1]['data']['success'])
    def test_reconnect_announces_children_again(self):
        self.bridge.tick();self.client.messages=[]
        self.bridge.on_connect(self.client,None,None,0);self.bridge.tick()
        self.assertEqual(sum(t=='v1/gateway/connect' for t,_ in self.client.messages),2)
    def test_own_rpc_reply_is_ignored(self):
        msg=SimpleNamespace(topic=RPC_TOPIC,payload=b'{"device":"relay-s3","id":1,"data":{"success":true}}')
        self.bridge.on_message(self.client,None,msg);self.assertEqual(len(self.core.snapshot()['commands']),0)
    def test_telemetry_uses_millisecond_timestamp_and_simulation_flag(self):
        payload=telemetry_payload(self.core.snapshot())
        self.assertEqual(payload['desk-main'][0]['ts'],1800000000000)
        self.assertTrue(payload['relay-s3'][0]['values']['simulated'])
    def test_gateway_heartbeat_is_independent_of_children(self):
        self.bridge.tick()
        own=[p for t,p in self.client.messages if t=='v1/devices/me/telemetry']
        self.assertEqual(len(own),1)
        self.assertTrue(own[0]['values']['gateway_online'])
        self.assertEqual(own[0]['values']['connected_devices'],2)
        self.clock.advance(5);self.bridge.tick()
        self.assertEqual(sum(t=='v1/devices/me/telemetry' for t,p in self.client.messages),1)
        self.core.configure_simulation({'device':'desk-main','enabled':False})
        self.core.configure_simulation({'device':'relay-s3','enabled':False})
        self.clock.advance(5);self.bridge.tick()
        own=[p for t,p in self.client.messages if t=='v1/devices/me/telemetry']
        self.assertEqual(len(own),2);self.assertEqual(own[-1]['values']['connected_devices'],0)
    def test_gateway_heartbeat_immediately_after_reconnect(self):
        self.bridge.tick();self.client.messages=[]
        self.bridge.on_connect(self.client,None,None,0);self.bridge.tick()
        self.assertTrue(any(t=='v1/devices/me/telemetry' for t,p in self.client.messages))


class FakeManagedBridge:
    def __init__(self,core,settings=None):self.core=core;self.settings=settings or {};self.stopped=False
    def start(self):
        with self.core.lock:self.core.cloud.update(status='connected',message='MQTT đã kết nối')
    def stop(self):self.stopped=True
    def tick(self):pass


class CloudConfigTests(CoreFixture):
    def setUp(self):
        super().setUp();self.manager=BridgeManager(self.core,factory=FakeManagedBridge)
        self.config={'host':'app.coreiot.io','port':1883,'tls':False,'token':'test-secret-not-real'}
    def test_reconfigure_in_memory_without_leaking_token(self):
        self.manager.connect(self.config)
        self.assertEqual(self.core.cloud['status'],'connected')
        self.assertNotIn(self.config['token'],json.dumps(self.core.snapshot()))
        self.assertNotIn(self.config['token'],'\n'.join(self.core.db.iterdump()))
        self.assertEqual(self.manager.bridge.settings['COREIOT_TOKEN'],self.config['token'])
    def test_invalid_config_preserves_existing_connection(self):
        self.manager.connect(self.config);old=self.manager.bridge
        with self.assertRaises(ValueError):self.manager.connect({**self.config,'host':'https://app.coreiot.io'})
        self.assertIs(self.manager.bridge,old);self.assertFalse(old.stopped)
    def test_disconnect_drops_saved_connection_settings(self):
        self.manager.connect(self.config);self.manager.disconnect()
        self.assertEqual(self.manager.bridge.settings,{})
        self.assertEqual(self.core.cloud['status'],'disabled')
    def test_reject_invalid_types_without_echoing_secret(self):
        for change in [{'port':True},{'tls':'false'},{'token':''},{'host':'host/path'}]:
            with self.assertRaises(ValueError) as caught:self.manager.connect({**self.config,**change})
            self.assertNotIn(self.config['token'],str(caught.exception))


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.core=Core(Path(self.tmp.name)/'http.sqlite3')
        self.cloud=BridgeManager(self.core,factory=FakeManagedBridge)
        self.server=make_server(self.core,port=0,cloud=self.cloud);self.base=f'http://127.0.0.1:{self.server.server_port}'
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.core.close();self.tmp.cleanup()
    def request(self,path,body=None,headers=None):
        req=Request(self.base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers or {'Content-Type':'application/json'})
        try:r=urlopen(req,timeout=3)
        except HTTPError as exc:r=exc
        return r.status,r.read(),r.headers
    def test_page_and_state(self):
        self.assertEqual(self.request('/')[0],200)
        self.assertEqual(json.loads(self.request('/api/state')[1])['mode'],'simulation')
    def test_command_validation_and_dispatch(self):
        status,raw,_=self.request('/api/commands',{'device':'relay-s3','method':'setRelay','params':{'channel':1,'value':True}})
        self.assertEqual(status,202);self.assertEqual(json.loads(raw)['status'],'pending')
        self.assertEqual(self.request('/api/commands',{'device':'relay-s3','method':'setRelay','params':{'channel':2,'value':'false'}})[0],400)
    def test_reject_cross_origin_mutation(self):
        self.assertEqual(self.request('/api/simulation',{'scenario':'hot'},{'Content-Type':'application/json','Origin':'https://example.com'})[0],403)
    def test_csv_and_mqtt_exports(self):
        status,data,headers=self.request('/api/export/csv');self.assertEqual(status,200);self.assertIn(b'simulated',data)
        self.assertIn('attachment',headers['Content-Disposition'])
        self.assertIn('rpc_reply_after_ack',json.loads(self.request('/api/export/mqtt')[1]))
    def test_no_path_traversal(self):
        self.assertEqual(self.request('/../README.md')[0],404)
    def test_cloud_form_api_does_not_return_token(self):
        cfg={'host':'app.coreiot.io','port':1883,'tls':False,'token':'http-test-secret'}
        status,body,_=self.request('/api/cloud/connect',cfg)
        self.assertEqual(status,202);self.assertNotIn(b'http-test-secret',body)
        self.assertNotIn(b'http-test-secret',self.request('/api/state')[1])
        self.assertEqual(self.request('/api/cloud/disconnect',{})[0],200)
    def test_cloud_form_cross_origin_is_rejected(self):
        cfg={'host':'app.coreiot.io','port':1883,'tls':False,'token':'http-test-secret'}
        self.assertEqual(self.request('/api/cloud/connect',cfg,{'Content-Type':'application/json','Origin':'https://example.com'})[0],403)
    def test_language_asset_is_served(self):
        self.assertEqual(self.request('/i18n.js')[0],200)


if __name__=='__main__':unittest.main()
