import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from gateway.ai import AIManager
from gateway.core import Core
from gateway.mqtt_bridge import Bridge


class Clock:
    def __init__(self):self.now=1800000000.0
    def __call__(self):return self.now
    def advance(self, n):self.now+=n


class AIFixture(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.clock=Clock()
        self.core=Core(Path(self.tmp.name)/'ai.sqlite3', clock=self.clock)
        self.core.ai_configure({'confirm_samples':2, 'away_after_s':5})
    def tearDown(self):self.core.close();self.tmp.cleanup()
    def sample(self,count=0):
        self.core.ai_observe(count, .8 if count else None, 20, 1);self.clock.advance(1)
    def begin(self,replay=False):self.core.ai_start('video' if replay else 'camera', replay)


class PresenceTests(AIFixture):
    def test_confirmation_away_event_and_recovery(self):
        self.begin();self.sample();self.assertIsNone(self.core.snapshot()['ai']['presence'])
        self.sample();self.assertFalse(self.core.snapshot()['ai']['presence'])
        for _ in range(7):self.sample()
        self.assertEqual(sum(e['kind']=='ai_away' for e in self.core.detected_events()),1)
        self.sample(1);self.assertIsNone(self.core.snapshot()['ai']['presence'])
        self.sample(1);self.assertTrue(self.core.snapshot()['ai']['presence'])
        self.assertEqual(self.core.snapshot()['ai']['absence_s'],0)

    def test_camera_gap_is_unknown_and_cannot_extend_absence(self):
        self.begin();self.sample();self.sample();self.clock.advance(8);self.core.tick()
        ai=self.core.snapshot()['ai'];self.assertIsNone(ai['presence']);self.assertFalse(ai['away'])
        self.assertNotIn('ai_presence',ai['telemetry']);self.assertFalse(ai['telemetry']['ai_online'])
        self.sample();self.sample();self.assertLess(self.core.snapshot()['ai']['absence_s'],2)

    def test_single_positive_cancels_an_absence_action_window(self):
        self.begin()
        for _ in range(8):self.sample()
        self.assertTrue(self.core.snapshot()['ai']['away'])
        self.sample(1)
        self.assertFalse(self.core.snapshot()['ai']['away']);self.assertIsNone(self.core.snapshot()['ai']['presence'])

    def test_recorded_video_never_auto_switches_relays(self):
        self.core.ai_configure({'auto_off':True});self.begin(replay=True)
        self.core.relays['1']=True
        for _ in range(8):self.sample();self.core.tick()
        self.assertTrue(self.core.relays['1']);self.assertEqual(self.core.snapshot()['commands'],[])
        self.assertTrue(self.core.snapshot()['ai']['telemetry']['ai_replay'])

    def test_live_camera_policy_issues_command_then_waits_for_ack(self):
        self.core.ai_configure({'auto_off':True});self.begin();self.core.relays['1']=True
        for _ in range(7):self.sample();self.core.tick()
        commands=self.core.snapshot()['commands'];self.assertEqual(len(commands),1)
        self.assertEqual(commands[0]['source'],'ai-rule');self.assertFalse(commands[0]['params']['value'])
        self.assertEqual(commands[0]['status'],'pending');self.assertTrue(self.core.relays['1'])

    def test_default_policy_does_not_actuate_and_telemetry_is_provenanced(self):
        self.begin();self.core.relays['1']=True
        for _ in range(8):self.sample();self.core.tick()
        self.assertTrue(self.core.relays['1']);self.assertEqual(self.core.snapshot()['commands'],[])
        rows=[r for r in self.core.samples() if r['device']=='gateway-ai']
        self.assertGreater(len(rows),0);self.assertFalse(json.loads(rows[0]['data'])['simulated'])

    def test_policy_validation_is_atomic(self):
        old=self.core.snapshot()['ai']['policy']
        for body in ({'auto_off':'true'}, {'confirm_samples':True}, {'away_after_s':0}, {'auto_off':True,'oops':1}):
            with self.assertRaises(ValueError):self.core.ai_configure(body)
        self.assertEqual(self.core.snapshot()['ai']['policy'],old)

    def test_invalid_observations_do_not_become_presence(self):
        self.begin()
        for count,score,duration in [(True,None,20),(0,float('nan'),20),(1,.5,float('inf'))]:
            with self.assertRaises(ValueError):self.core.ai_observe(count,score,duration,1)
        self.assertIsNone(self.core.snapshot()['ai']['last_seen'])

    def test_finish_clears_actionable_state_and_events_survive_restart(self):
        self.begin();self.sample();self.sample();self.core.ai_finish('error','Camera failed')
        self.assertIsNone(self.core.snapshot()['ai']['presence']);self.assertFalse(self.core.snapshot()['ai']['telemetry']['ai_online'])
        before=len(self.core.detected_events());self.core.close()
        self.core=Core(Path(self.tmp.name)/'ai.sqlite3',clock=self.clock)
        self.assertEqual(len(self.core.detected_events()),before);self.assertEqual(self.core.snapshot()['ai']['status'],'disabled')

    def test_mqtt_gateway_telemetry_contains_real_model_results_separate_from_fake_nodes(self):
        self.begin(replay=True);self.sample(1);self.sample(1)
        messages=[]
        class Client:
            def publish(self, topic, payload, qos=1):messages.append((topic,json.loads(payload)));return SimpleNamespace(rc=0)
        bridge=Bridge(self.core,settings={});bridge.client=Client();bridge.connected=True;bridge.tick()
        values=[p['values'] for topic,p in messages if topic=='v1/devices/me/telemetry'][0]
        self.assertTrue(values['ai_presence']);self.assertFalse(values['ai_simulated']);self.assertTrue(values['ai_replay'])
        self.assertTrue(values['simulated'])  # Device simulator is still a separate source.


class FakeCapture:
    def __init__(self):self.frames=0;self.released=False
    def isOpened(self):return True
    def get(self,key):return 60
    def read(self):
        self.frames+=1
        return (True,object()) if self.frames<=2 else (False,None)
    def release(self):self.released=True


class ManagerTests(AIFixture):
    def manager(self,detector_factory):
        self.video_dir=Path(self.tmp.name)/'videos';self.video_dir.mkdir();(self.video_dir/'sample.avi').write_bytes(b'fixture')
        self.capture=FakeCapture()
        return AIManager(self.core,self.video_dir,detector_factory=detector_factory,capture_factory=lambda target:self.capture)

    def test_video_lifecycle_releases_capture_and_does_not_open_camera(self):
        class Detector:
            def infer(self, frame):return {'count':1,'score':.9,'inference_ms':5,'jpeg':b'JPEG'}
        manager=self.manager(Detector)
        try:
            manager.start({'source':'video','file':'sample.avi'});manager.thread.join(timeout=3)
            self.assertFalse(manager.thread.is_alive());self.assertTrue(self.capture.released)
            self.assertEqual(self.core.snapshot()['ai']['status'],'completed');self.assertTrue(self.core.snapshot()['ai']['replay'])
        finally:manager.stop()


    def test_untrusted_paths_camera_types_and_urls_are_rejected(self):
        manager=self.manager(lambda:None)
        for body in ({'source':'video','file':'../secret.mp4'}, {'source':'video','file':'https://example.com/v.mp4'},
                     {'source':'camera','camera':True}, {'source':'camera','camera':'0'}):
            with self.assertRaises(ValueError):manager.start(body)
        self.assertIsNone(manager.thread)

    def test_missing_dependency_or_inference_error_reports_unknown(self):
        def broken():raise ImportError('dependency absent')
        manager=self.manager(broken)
        try:
            manager.start({'source':'video','file':'sample.avi'});manager.thread.join(timeout=3)
            self.assertEqual(self.core.snapshot()['ai']['status'],'error');self.assertIsNone(self.core.snapshot()['ai']['presence'])
            self.assertIsNone(manager.image())
        finally:manager.stop()


class AIHTTPTests(AIFixture):
    def setUp(self):
        super().setUp()
        from gateway.server import make_server
        self.videos=Path(self.tmp.name)/'videos';self.videos.mkdir();(self.videos/'local.avi').write_bytes(b'fixture')
        class Detector:
            def infer(self, frame):return {'count':1,'score':.8,'inference_ms':5,'jpeg':b'\xff\xd8JPEG'}
        self.manager=AIManager(self.core,self.videos,detector_factory=Detector,capture_factory=lambda _:FakeCapture())
        self.server=make_server(self.core,port=0,ai=self.manager)
        self.http_thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.http_thread.start()
        self.base=f'http://127.0.0.1:{self.server.server_port}'
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.http_thread.join();self.manager.stop();super().tearDown()
    def request(self,path,body=None,origin=None):
        headers={'Content-Type':'application/json'}
        if origin:headers['Origin']=origin
        request=Request(self.base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
        try:
            with urlopen(request,timeout=5) as response:return response.status,response.read()
        except HTTPError as error:
            with error:return error.code,error.read()

    def test_source_listing_start_events_and_preview(self):
        status,body=self.request('/api/ai/sources');self.assertEqual(status,200);self.assertEqual(json.loads(body)['videos'],['local.avi'])
        self.assertNotIn(self.tmp.name.encode(),body)
        self.assertEqual(self.request('/api/ai/preview.jpg')[0],404)
        self.assertEqual(self.request('/api/ai/start',{'source':'video','file':'local.avi'})[0],202)
        self.manager.thread.join(timeout=3)
        status,body=self.request('/api/events');self.assertEqual(status,200)
        self.assertIn('ai_completed',[event['kind'] for event in json.loads(body)])
        status,body=self.request('/api/ai/preview.jpg');self.assertEqual(status,200);self.assertTrue(body.startswith(b'\xff\xd8'))

    def test_policy_is_validated_and_cross_origin_cannot_start_or_arm_it(self):
        self.assertEqual(self.request('/api/ai/policy',{'auto_off':True},'https://example.com')[0],403)
        self.assertFalse(self.core.snapshot()['ai']['policy']['auto_off'])
        self.assertEqual(self.request('/api/ai/policy',{'auto_off':'true'})[0],400)
        self.assertEqual(self.request('/api/ai/policy',{'away_after_s':9})[0],202)
        self.assertEqual(self.core.snapshot()['ai']['policy']['away_after_s'],9)
        self.assertEqual(self.request('/api/ai/start',{'source':'video','file':'../secret.mp4'})[0],400)

if __name__=='__main__':unittest.main()
