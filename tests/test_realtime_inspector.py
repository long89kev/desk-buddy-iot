import copy
import unittest
from coreiot.inspect_realtime import inspect_export


class RealtimeInspectorTests(unittest.TestCase):
    def root(self,config):
        return {'ruleChain':{'name':'Root Rule Chain'},'metadata':{'nodes':[
            {'name':'Save Timeseries','type':'org.thingsboard.rule.engine.telemetry.TbMsgTimeseriesNode','configuration':config},
            {'name':'Other node','type':'other.Type','configuration':{'password':'do-not-print'}}],
            'connections':[{'fromIndex':0,'toIndex':1,'type':'Success'}]}}
    def test_skip_is_distinguished_from_latest_persistence(self):
        data=self.root({'processingSettings':{'type':'ADVANCED','latest':{'type':'ON_EVERY_MESSAGE'},'webSockets':{'type':'SKIP'}}})
        before=copy.deepcopy(data);report=inspect_export(data)
        self.assertTrue(report['explicit_websocket_suppression'])
        self.assertEqual(report['save_timeseries_nodes'][0]['latest_strategy'],'ON_EVERY_MESSAGE')
        self.assertEqual(data,before)
        self.assertNotIn('do-not-print',str(report))
    def test_every_message_is_not_reported_as_failure(self):
        report=inspect_export(self.root({'processingSettings':{'type':'ON_EVERY_MESSAGE'}}))
        self.assertFalse(report['explicit_websocket_suppression'])
        self.assertEqual(report['save_timeseries_nodes'][0]['websocket_status'],'enabled')
    def test_deduplication_retains_interval(self):
        report=inspect_export(self.root({'processingSettings':{'type':'ADVANCED','webSockets':{'type':'DEDUPLICATE','deduplicationIntervalSecs':60}}}))
        self.assertEqual(report['save_timeseries_nodes'][0]['websocket_status'],'deduplicated')
        self.assertEqual(report['save_timeseries_nodes'][0]['interval_seconds'],60)
    def test_old_schema_does_not_invent_a_websocket_toggle(self):
        report=inspect_export(self.root({'defaultTTL':0,'skipLatestPersistence':False,'useServerTs':False}))
        self.assertEqual(report['save_timeseries_nodes'][0]['websocket_status'],'legacy_or_unspecified')
        self.assertFalse(report['explicit_websocket_suppression'])
    def test_unrecognized_schema_remains_unknown(self):
        report=inspect_export(self.root({'processingSettings':{'type':'FUTURE_STRATEGY'}}))
        self.assertEqual(report['save_timeseries_nodes'][0]['websocket_status'],'unknown')


if __name__=='__main__':unittest.main()
