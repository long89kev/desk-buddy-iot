"""Bounded simulated temperature cycle. MQTT ACK is evidence, not notification delivery."""
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = 'http://127.0.0.1:8765'
OUT = Path(__file__).resolve().parent.parent / 'data' / 'notification-evidence'


def call(path, body=None):
    request = urllib.request.Request(BASE+path, data=json.dumps(body).encode() if body is not None else None,
                                     headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(request, timeout=5) as response:return json.load(response)


def main():
    state = call('/api/state')
    if state['mode'] != 'simulation' or state['cloud']['status'] != 'connected':
        raise RuntimeError('Requires simulation mode with MQTT connected; no changes made')
    if not next(d['online'] for d in state['devices'] if d['id']=='desk-main'):
        raise RuntimeError('desk-main must be online; no changes made')
    OUT.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    finish = OUT / (run_id+'.finish')
    report_path = OUT / (run_id+'.json')
    report = {'run':run_id, 'status':'running', 'mode':'simulation', 'originator':'desk-main',
              'alarm_type':'DeskBuddy High Temperature', 'expected_notification_channel':'WEB',
              'notification_delivery':'awaiting user observation', 'finish_flag':str(finish), 'samples':[]}
    def save():
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        (OUT/'current-run.json').write_text(json.dumps({'report':str(report_path),'finish_flag':str(finish)}), encoding='utf-8')
    def phase(name, scenario, seconds):
        call('/api/simulation', {'scenario':scenario})
        print('Phase '+name+' started', flush=True)
        deadline = time.monotonic()+seconds
        while time.monotonic()<deadline:
            s = call('/api/state');cloud = s['cloud']
            report['samples'].append({'phase':name,'ts':s['ts'],'temperature':s['sensors'].get('temperature'),
                'cloud_status':cloud['status'],'last_telemetry_ack':cloud.get('last_telemetry_ack'),
                'last_gateway_ack':cloud.get('last_gateway_ack'),'ack_count':cloud.get('ack_count')})
            save()
            if cloud['status']!='connected':raise RuntimeError('MQTT disconnected during test')
            if name=='hot' and finish.exists():break
            time.sleep(1)
    save()
    try:
        phase('baseline','normal',8)
        phase('hot','hot',30)
        report['status']='temperature cycle sent'
    except Exception as error:
        report['status']='failed';report['error']=type(error).__name__
        raise
    finally:
        try:phase('recovery','normal',8)
        finally:save()
    print(json.dumps({'report':str(report_path),'status':report['status'],
                      'scenario_restored':'normal','notification_delivery':report['notification_delivery']}), flush=True)


if __name__=='__main__':main()
