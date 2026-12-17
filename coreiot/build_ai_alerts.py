"""Build a non-root AI alarm/email chain. No account access, credentials or email sending."""
import json
import copy
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / 'import'
LIVE_FILTER = """return msgType === 'POST_TELEMETRY_REQUEST' &&
  metadata.deviceName === 'DeskBuddy Gateway' &&
  msg.ai_online === true && msg.ai_replay === false && msg.ai_simulated === false &&
  msg.ai_source === 'camera' && typeof msg.ai_presence === 'boolean' &&
  typeof msg.ai_frame_ts_ms === 'number' && isFinite(msg.ai_frame_ts_ms) &&
  Math.abs(Date.now() - msg.ai_frame_ts_ms) <= 15000;"""
AWAY_FILTER = """return msg.ai_presence === false &&
  typeof msg.ai_absence_s === 'number' && isFinite(msg.ai_absence_s) &&
  typeof msg.ai_away_threshold_s === 'number' && isFinite(msg.ai_away_threshold_s) &&
  msg.ai_away_threshold_s >= 5 && msg.ai_away_threshold_s <= 3600 &&
  msg.ai_absence_s >= msg.ai_away_threshold_s;"""


def node(name, kind, config, x, y):
    return {'name':name, 'type':kind, 'debugMode':False,
            'additionalInfo':{'layoutX':x, 'layoutY':y}, 'configuration':config}


def build():
    filter_type = 'org.thingsboard.rule.engine.filter.TbJsFilterNode'
    def js(name, script, x, y):return node(name, filter_type, {'scriptLang':'JS', 'jsScript':script}, x, y)
    nodes = [
        js('Fresh live camera inference only', LIVE_FILTER, 180, 150),
        js('No detection exceeds configured threshold', AWAY_FILTER, 430, 150),
        node('Create or update no-person alarm', 'org.thingsboard.rule.engine.action.TbCreateAlarmNode',
             {'alarmType':'DeskBuddy No Person Detected', 'severity':'WARNING', 'propagate':False, 'scriptLang':'JS',
              'alarmDetailsBuildJs':"return {absence_s:msg.ai_absence_s, threshold_s:msg.ai_away_threshold_s, model:msg.ai_model, replay:false, frame_ts_ms:msg.ai_frame_ts_ms};"}, 700, 80),
        js('Clear only on confirmed person detection', 'return msg.ai_presence === true;', 700, 300),
        node('Clear no-person alarm', 'org.thingsboard.rule.engine.action.TbClearAlarmNode',
             {'alarmType':'DeskBuddy No Person Detected', 'scriptLang':'JS',
              'alarmDetailsBuildJs':"var d=metadata.prevAlarmDetails ? JSON.parse(metadata.prevAlarmDetails) : {}; d.clearedBy='confirmed person detection'; return d;"}, 970, 300),
        js('Email disabled - configure SMTP and addresses first', 'return false;', 970, 80),
        node('Prepare no-person email', 'org.thingsboard.rule.engine.mail.TbMsgToEmailNode',
             {'fromTemplate':'deskbuddy@example.invalid', 'toTemplate':'recipient@example.invalid',
              'ccTemplate':'', 'bccTemplate':'', 'subjectTemplate':'[DeskBuddy] No person detected', 'mailBodyType':'false',
              'bodyTemplate':'DeskBuddy detected no person for $[details.absence_s] seconds (threshold $[details.threshold_s]). This is an ML detection result, not proof that the room is empty. Check the local dashboard.'}, 1220, 80),
        node('Send email using configured SMTP', 'org.thingsboard.rule.engine.mail.TbSendEmailNode',
             {'useSystemSmtpSettings':True, 'smtpHost':'localhost', 'smtpPort':25, 'smtpProtocol':'smtp',
              'timeout':10000, 'enableTls':False, 'tlsVersion':'TLSv1.2', 'enableProxy':False}, 1480, 80)
    ]
    edges = [(0,1,'True'), (1,2,'True'), (1,3,'False'), (3,4,'True'), (2,5,'Created'), (5,6,'True'), (6,7,'Success')]
    return {'ruleChain':{'name':'Desk Buddy - Live AI absence and email', 'root':False, 'debugMode':False,
                         'firstRuleNodeId':None, 'configuration':None, 'additionalInfo':None},
            'metadata':{'firstNodeIndex':0, 'nodes':nodes,
                        'connections':[{'fromIndex':a, 'toIndex':b, 'type':t} for a,b,t in edges],
                        'ruleChainConnections':None}}


def build_web():
    """Alarm lifecycle for the existing Web notification rules, without SMTP."""
    chain = copy.deepcopy(build())
    chain['ruleChain']['name'] = 'Desk Buddy - Live AI absence (Web)'
    chain['metadata']['nodes'] = chain['metadata']['nodes'][:5]
    chain['metadata']['connections'] = [
        edge for edge in chain['metadata']['connections']
        if edge['fromIndex'] < 5 and edge['toIndex'] < 5
    ]
    return chain


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    (OUT/'desk_buddy_ai_absence_email_rule_chain.json').write_text(json.dumps(build(), ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (OUT/'desk_buddy_ai_absence_web_rule_chain.json').write_text(json.dumps(build_web(), ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (OUT/'ai_alert_manifest.json').write_text(json.dumps({
        'deployed':False, 'email_enabled':False, 'delivery_verified':False,
        'alarm':'DeskBuddy No Person Detected', 'originator':'DeskBuddy Gateway (Device API telemetry)',
        'route':'Attach as a separate branch after existing Root Save Timeseries / Success. Do not make root.',
        'deduplication':'Only Created sends email; Updated has no email connection.',
        'sources':['https://thingsboard.io/docs/reference/rule-engine/nodes/action/create-alarm/',
                   'https://thingsboard.io/docs/reference/rule-engine/nodes/transformation/to-email/',
                   'https://thingsboard.io/docs/reference/rule-engine/nodes/external/send-email/']}, indent=2)+'\n', encoding='utf-8')
    print('Created AI alarm/email chain; email is disabled and no cloud changes were made.')
