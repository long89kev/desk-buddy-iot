"""Hardware mode and the actual SerialTransport with a deterministic fake serial wire."""
import json
import csv
import io
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from gateway.core import Core, Conflict
from gateway.mqtt_bridge import telemetry_payload
from gateway.serial_transport import LineDecoder, SerialTransport, validate_frame
from gateway.server import make_server


def states(on=False):
    return {'1':on,'2':False,'3':False,'4':False}


def heartbeat():
    return {'v':1,'type':'heartbeat','device':'relay-s3','state':states(),'simulated':False}


class Clock:
    def __init__(self):self.now=1800000000.0
    def __call__(self):return self.now
    def advance(self,seconds):self.now+=seconds


class FakeSerial:
    def __init__(self):self.incoming=bytearray();self.writes=[];self.closed=False;self.broken=False;self.short=False
    @property
    def in_waiting(self):
        if self.broken:raise OSError('USB disconnected')
        return len(self.incoming)
    def read(self,n):
        data=bytes(self.incoming[:n]);del self.incoming[:n];return data
    def write(self,data):
        self.writes.append(json.loads(data));return len(data)-1 if self.short else len(data)
    def close(self):self.closed=True
    def inject(self,frame):self.incoming.extend((json.dumps(frame)+'\n').encode())


class DecoderTests(unittest.TestCase):
    def test_removed_c3_device_id_is_rejected(self):
        frame = dict(heartbeat(), device='relay-' + 'c3')
        with self.assertRaises(ValueError):
            validate_frame(frame)

    def test_fragments_multiple_lines_and_boot_noise(self):
        decoder=LineDecoder();raw=json.dumps(heartbeat()).encode()
        self.assertEqual(decoder.feed(b'ESP-ROM boot log\n'+raw[:12]),[])
        self.assertEqual(decoder.feed(raw[12:]+b'\r\n'+raw+b'\n'),[heartbeat(),heartbeat()])
        self.assertEqual(decoder.errors,1)

    def test_oversize_resync_and_invalid_utf8(self):
        decoder=LineDecoder();decoder.feed(b'x'*2000)
        self.assertLessEqual(len(decoder.buffer),512)
        self.assertEqual(decoder.feed(b'\n\xff\n'+json.dumps(heartbeat()).encode()+b'\n'),[heartbeat()])
        self.assertEqual(decoder.errors,2)

    def test_schema_rejects_ambiguous_types(self):
        bad=[dict(heartbeat(),v=True),dict(heartbeat(),state={'1':1,'2':False,'3':False,'4':False}),
             dict(heartbeat(),state=states()|{'5':False}),dict(heartbeat(),simulated='false'),
             {'v':1,'type':'ack','device':'desk-main','id':'x','ok':True},
             {'v':1,'type':'telemetry','device':'desk-main','values':{'temperature':float('nan')}},
             {'v':1,'type':'telemetry','device':'desk-main','values':{'presence':1}},
             {'v':1,'type':'telemetry','device':'desk-main','values':{'humidity':True}},
             {'v':1,'type':'telemetry','device':'desk-main','values':{'illuminance':500}},
             {'v':1,'type':'telemetry','device':'desk-main','values':{'light':-1}},
             {'v':1,'type':'telemetry','device':'desk-main','values':{'light':100.5}}]
        for frame in bad:
            with self.subTest(frame=frame),self.assertRaises(ValueError):validate_frame(frame)

    def test_light_is_relative_percent_from_dht22_bridge_frame(self):
        # Same shape the bridge firmware prints: DHT22 rounded to 0.1, light as integer 0-100 %.
        frame={'v':1,'type':'telemetry','device':'desk-main','simulated':False,
               'values':{'temperature':27.3,'humidity':58.1,'light':0}}
        validate_frame(frame)
        validate_frame(dict(frame,values={'light':100}))
        self.assertEqual(LineDecoder().feed(json.dumps(frame).encode()+b'\n'),[frame])


class HardwareTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.clock=Clock()
        self.core=Core(Path(self.tmp.name)/'hw.sqlite3',clock=self.clock,mode='hardware')
        self.wires=[]
        def factory(port,baud):
            self.assertEqual((port,baud),('COM99',115200))
            wire=FakeSerial();self.wires.append(wire);return wire
        self.transport=SerialTransport(self.core,'COM99',factory=factory)
        self.transport.tick();self.wire=self.wires[-1]
    def tearDown(self):self.transport.close();self.core.close();self.tmp.cleanup()
    def command(self):return self.core.command('relay-s3','setRelay',{'channel':1,'value':True})
    def connect_relay(self):self.wire.inject(heartbeat());self.transport.tick()
    def ack(self,cid,ok=True,on=True):
        return {'v':1,'type':'ack','device':'relay-s3','id':cid,'ok':ok,'state':states(on),'simulated':False}

    def test_no_hardware_means_no_synthetic_values_or_commands(self):
        self.clock.advance(10);self.core.tick();snapshot=self.core.snapshot()
        self.assertFalse(any(d['online'] for d in snapshot['devices']))
        self.assertEqual(snapshot['sensors'],{});self.assertIsNone(snapshot['relays']['1'])
        self.assertEqual(snapshot['history'],[]);self.assertEqual(telemetry_payload(snapshot),{})
        with self.assertRaises(Conflict):self.command()
        with self.assertRaises(Conflict):self.core.configure_simulation({'scenario':'hot'})

    def test_command_crosses_serial_once_and_only_matching_ack_confirms(self):
        self.connect_relay();cmd=self.command();self.transport.tick();self.transport.tick()
        sent=[f for f in self.wire.writes if f['type']=='command']
        self.assertEqual(len(sent),1);self.assertEqual(sent[0]['id'],cmd['id'])
        self.clock.advance(1);self.core.tick()
        self.assertEqual(self.core.get_command(cmd['id'])['status'],'pending');self.assertFalse(self.core.relays['1'])
        self.wire.inject(self.ack('unknown'));self.wire.inject(self.ack(cmd['id'],on=False));self.transport.tick()
        self.assertEqual(self.core.get_command(cmd['id'])['status'],'pending');self.assertFalse(self.core.relays['1'])
        self.wire.inject(self.ack(cmd['id']));self.transport.tick()
        self.assertEqual(self.core.get_command(cmd['id'])['status'],'acknowledged');self.assertTrue(self.core.relays['1'])
        self.assertFalse(telemetry_payload(self.core.snapshot())['relay-s3'][0]['values']['simulated'])

    def test_timeout_and_late_ack_cannot_fabricate_success(self):
        self.connect_relay();cmd=self.command();self.transport.tick()
        self.clock.advance(8);self.core.tick();self.wire.inject(self.ack(cmd['id']));self.transport.tick()
        self.assertEqual(self.core.get_command(cmd['id'])['status'],'timed_out');self.assertFalse(self.core.relays['1'])

    def test_device_rejection_preserves_reported_state(self):
        self.connect_relay();cmd=self.command();self.transport.tick()
        self.wire.inject(self.ack(cmd['id'],ok=False,on=False));self.transport.tick()
        self.assertEqual(self.core.get_command(cmd['id'])['status'],'failed');self.assertFalse(self.core.relays['1'])

    def test_reconnect_does_not_replay_previous_session_command(self):
        self.connect_relay();cmd=self.command();self.transport.tick();self.wire.broken=True;self.transport.tick()
        self.assertTrue(self.wire.closed);self.assertFalse(self.core.online('relay-s3'))
        self.assertEqual(self.core.transport['status'],'disconnected')
        self.clock.advance(2.1);self.transport.tick();replacement=self.wires[-1]
        replacement.inject(heartbeat());self.transport.tick()
        self.assertFalse(any(f['type']=='command' for f in replacement.writes))
        self.clock.advance(6);self.core.tick()
        self.assertEqual(self.core.get_command(cmd['id'])['status'],'timed_out')

    def test_partial_serial_write_disconnects_and_does_not_retry_command(self):
        self.connect_relay();self.command();self.wire.short=True;self.transport.tick()
        self.assertEqual(self.core.transport['status'],'disconnected');self.assertFalse(self.core.online('relay-s3'))

    def test_partial_telemetry_has_independent_freshness_and_demo_flag(self):
        self.wire.inject({'v':1,'type':'telemetry','device':'desk-main','simulated':True,'values':{'temperature':27}})
        self.transport.tick();self.clock.advance(3)
        self.wire.inject({'v':1,'type':'telemetry','device':'desk-main','values':{'humidity':60}});self.transport.tick()
        self.assertEqual(self.core.snapshot()['sensors'],{'temperature':27,'humidity':60})
        self.assertNotIn('temperature',self.core.history()[-1])
        self.clock.advance(3.1);self.core.tick()
        snapshot=self.core.snapshot();self.assertEqual(snapshot['sensors'],{'humidity':60})
        self.assertTrue(snapshot['devices'][0]['simulated'])
        self.transport.close();self.assertEqual(self.core.snapshot()['sensors'],{})

    def test_heartbeat_without_sensor_samples_does_not_publish_fake_readings(self):
        self.wire.inject({'v':1,'type':'heartbeat','device':'desk-main'});self.transport.tick()
        self.assertTrue(self.core.online('desk-main'));self.assertNotIn('desk-main',telemetry_payload(self.core.snapshot()))

    def test_hardware_temperature_events_hold_hysteresis_and_do_not_clear_when_stale(self):
        def temperature(value):
            self.wire.inject({'v':1,'type':'telemetry','device':'desk-main','simulated':False,'values':{'temperature':value}})
            self.transport.tick();self.core.tick()
        temperature(31);temperature(29.5)
        self.assertEqual([e['kind'] for e in self.core.detected_events()],['temperature_high'])
        self.clock.advance(7);self.core.tick()
        self.assertEqual(len(self.core.detected_events()),1)
        temperature(29);self.core.tick()
        self.assertEqual([e['kind'] for e in self.core.detected_events()],['temperature_normal','temperature_high'])

    def test_hardware_http_state_csv_and_rejected_simulation(self):
        self.wire.inject({'v':1,'type':'telemetry','device':'desk-main','simulated':False,'values':{'temperature':28}})
        self.transport.tick()
        server=make_server(self.core,port=0);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base=f'http://127.0.0.1:{server.server_port}'
        try:
            with urlopen(base+'/api/health') as r:self.assertEqual(json.load(r)['mode'],'hardware')
            with urlopen(base+'/api/state') as r:self.assertEqual(json.load(r)['sensors'],{'temperature':28})
            with urlopen(base+'/api/export/csv') as r:
                rows=list(csv.DictReader(io.StringIO(r.read().decode('utf-8-sig'))))
            self.assertEqual(rows[0]['simulated'],'False')
            request=Request(base+'/api/simulation',data=b'{"scenario":"hot"}',headers={'Content-Type':'application/json'})
            with self.assertRaises(HTTPError) as error:urlopen(request)
            self.assertEqual(error.exception.code,409);error.exception.close()
        finally:server.shutdown();server.server_close();thread.join()


if __name__=='__main__':unittest.main()
