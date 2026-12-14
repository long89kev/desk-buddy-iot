"""Exercise the optional Paho client against a tiny loopback MQTT peer, never CoreIOT."""
import importlib.util
import json
import socketserver
import tempfile
import threading
import time
import unittest
from pathlib import Path
from gateway.core import Core
from gateway.mqtt_bridge import BridgeManager

try:
    import paho.mqtt.client
    HAVE_PAHO=True
except ImportError:
    HAVE_PAHO=False


@unittest.skipUnless(HAVE_PAHO,'Optional paho-mqtt is not installed')
class MQTTTransportTest(unittest.TestCase):
    def test_connect_and_publish_with_real_paho(self):
        records=[];ready=threading.Event()
        class Peer(socketserver.BaseRequestHandler):
            def exact(self,count):
                data=b''
                while len(data)<count:
                    chunk=self.request.recv(count-len(data))
                    if not chunk:raise EOFError
                    data+=chunk
                return data
            def handle(self):
                self.request.settimeout(5)
                try:
                    while True:
                        header=self.exact(1)[0];remaining=0;multiplier=1
                        while True:
                            digit=self.exact(1)[0];remaining+=(digit&127)*multiplier
                            if digit<128:break
                            multiplier*=128
                        packet=self.exact(remaining)
                        kind=header>>4
                        if kind==1:self.request.sendall(b'\x20\x02\x00\x00')
                        elif kind==8:self.request.sendall(b'\x90\x03'+packet[:2]+b'\x01')
                        elif kind==3:
                            size=int.from_bytes(packet[:2],'big');topic=packet[2:2+size].decode()
                            qos=(header>>1)&3;offset=2+size
                            if qos:
                                mid=packet[offset:offset+2];offset+=2
                                self.request.sendall(b'\x40\x02'+mid)
                            records.append((topic,json.loads(packet[offset:])))
                            if topic=='v1/gateway/telemetry':ready.set()
                        elif kind==12:self.request.sendall(b'\xd0\x00')
                        elif kind==14:break
                except (EOFError,ConnectionError,TimeoutError):pass
        peer=socketserver.ThreadingTCPServer(('127.0.0.1',0),Peer);peer.daemon_threads=True
        thread=threading.Thread(target=peer.serve_forever,daemon=True);thread.start()
        with tempfile.TemporaryDirectory() as temp:
            core=Core(Path(temp)/'transport.sqlite3');manager=BridgeManager(core)
            core.ai_configure({'confirm_samples':1});core.ai_start('video',True);core.ai_observe(1,.8,20,0)
            try:
                manager.connect({'host':'127.0.0.1','port':peer.server_address[1],'tls':False,'token':'local-test-token'})
                end=time.monotonic()+4
                while core.snapshot()['cloud']['status']!='connected' and time.monotonic()<end:time.sleep(.01)
                self.assertEqual(core.snapshot()['cloud']['status'],'connected')
                manager.tick();self.assertTrue(ready.wait(3),'No telemetry arrived at the loopback peer')
                children={obj['device'] for topic,obj in records if topic=='v1/gateway/connect'}
                self.assertEqual(children,{'desk-main','relay-s3'})
                payload=next(obj for topic,obj in records if topic=='v1/gateway/telemetry')
                self.assertTrue(payload['desk-main'][0]['values']['simulated'])
                end=time.monotonic()+3
                while (core.snapshot()['cloud'].get('last_gateway_ack') is None or core.snapshot()['cloud'].get('last_telemetry_ack') is None) and time.monotonic()<end:time.sleep(.01)
                cloud=core.snapshot()['cloud']
                self.assertIsNotNone(cloud.get('last_gateway_ack'),'Gateway heartbeat PUBACK was not received')
                self.assertIsNotNone(cloud.get('last_telemetry_ack'),'Child telemetry PUBACK was not received')
                heartbeat=next(obj for topic,obj in records if topic=='v1/devices/me/telemetry')
                self.assertEqual(heartbeat['values']['connected_devices'],2)
                self.assertTrue(heartbeat['values']['ai_presence'])
                self.assertTrue(heartbeat['values']['ai_replay'])
                self.assertFalse(heartbeat['values']['ai_simulated'])
                self.assertEqual(heartbeat['values']['webcam_presence_state'],'unknown')
                self.assertFalse(any(key.startswith('wifi_') for key in heartbeat['values']))
                core.ai_finish()
                manager.tick()
                end=time.monotonic()+3
                while time.monotonic()<end:
                    message=next((obj['values'] for topic,obj in records if topic=='v1/devices/me/telemetry' and obj['values'].get('ai_status')=='stopped'),None)
                    if message is not None:break
                    time.sleep(.01)
                self.assertIsNotNone(message,'Stopping AI must publish immediately')
                self.assertEqual(message['webcam_presence_state'],'unknown')
                self.assertFalse(any(key.startswith('wifi_') for key in message))
                self.assertEqual(core.snapshot()['commands'],[])
                self.assertNotIn('local-test-token',json.dumps(core.snapshot()))
            finally:
                manager.stop();core.close();peer.shutdown();peer.server_close();thread.join()


if __name__=='__main__':unittest.main()
