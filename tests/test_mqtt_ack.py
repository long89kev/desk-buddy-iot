import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace

from gateway.core import Core
from gateway.mqtt_bridge import Bridge

GATEWAY = 'v1/devices/me/telemetry'
CHILD = 'v1/gateway/telemetry'


class MQTTackTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.core = Core(Path(temp.name) / 'ack.sqlite3')
        self.addCleanup(self.core.close)
        self.bridge = Bridge(self.core, settings={})
        self.client = SimpleNamespace(subscribe=lambda *args, **kwargs: None)
        self.bridge.client = self.client
        self.bridge.on_connect(self.client, None, None, 0)

    def deliver(self, mid, reason=None):
        self.bridge.on_publish(self.client, None, mid, reason)

    def test_callback_does_not_wait_for_gateway_lock_during_publish(self):
        callback_returned = threading.Event()
        received_before_return = []
        threads = []

        def ack():
            self.deliver(41)
            callback_returned.set()

        def publish(topic, payload, qos):
            self.assertEqual(qos, 1)
            thread = threading.Thread(target=ack, daemon=True)
            threads.append(thread)
            thread.start()
            received_before_return.append(callback_returned.wait(1))
            return SimpleNamespace(rc=0, mid=41)

        self.client.publish = publish
        try:
            self.bridge.publish(GATEWAY, {})
        finally:
            for thread in threads:
                thread.join(2)
        self.assertEqual(received_before_return, [True])
        cloud = self.core.snapshot()['cloud']
        self.assertIsNotNone(cloud['last_gateway_ack'])
        self.assertIsNone(cloud['last_telemetry_ack'])
        self.assertEqual(cloud['ack_count'], 1)

    def test_failed_and_duplicate_acks_do_not_count(self):
        failure = SimpleNamespace(is_failure=True)
        mid = iter((42, 43))
        self.client.publish = lambda *args, **kwargs: SimpleNamespace(rc=0, mid=next(mid))
        self.bridge.publish(GATEWAY, {})
        self.bridge.publish(CHILD, {})
        self.deliver(99)
        self.deliver(42)
        self.deliver(42)
        self.deliver(43, failure)
        self.deliver(43)
        cloud = self.core.snapshot()['cloud']
        self.assertEqual(cloud['ack_count'], 1)
        self.assertIsNotNone(cloud['last_gateway_ack'])
        self.assertIsNone(cloud['last_telemetry_ack'])

    def test_immediate_ack_with_failed_publish_is_not_counted(self):
        def publish(topic, payload, qos):
            self.deliver(44)
            return SimpleNamespace(rc=1, mid=44)

        self.client.publish = publish
        self.bridge.publish(GATEWAY, {})
        self.assertEqual(self.core.snapshot()['cloud']['ack_count'], 0)
        self.deliver(44)
        self.assertEqual(self.core.snapshot()['cloud']['ack_count'], 0)

    def test_reconnect_clears_old_mids_and_fences_other_clients(self):
        mid = iter((45, 46))
        self.client.publish = lambda *args, **kwargs: SimpleNamespace(rc=0, mid=next(mid))
        self.bridge.publish(GATEWAY, {})
        self.bridge.on_disconnect(self.client, None, None, 0)
        self.deliver(45)
        self.assertEqual(self.core.snapshot()['cloud']['ack_count'], 0)
        self.bridge.on_connect(self.client, None, None, 0)
        self.deliver(45)
        self.assertEqual(self.core.snapshot()['cloud']['ack_count'], 0)
        self.bridge.publish(CHILD, {})
        self.bridge.on_publish(object(), None, 46)
        self.assertEqual(self.core.snapshot()['cloud']['ack_count'], 0)
        self.deliver(46)
        cloud = self.core.snapshot()['cloud']
        self.assertIsNone(cloud['last_gateway_ack'])
        self.assertIsNotNone(cloud['last_telemetry_ack'])
        self.assertEqual(cloud['ack_count'], 1)
