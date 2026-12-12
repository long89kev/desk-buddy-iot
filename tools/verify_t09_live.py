"""Real replay inference + live MQTT evidence; CoreIOT persistence needs UI confirmation.

Does not open a camera, restart the gateway, expose credentials, or claim that PUBACK
proves cloud storage. The longer video leaves time to inspect Latest telemetry.
"""
import hashlib
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = 'http://127.0.0.1:8765'
ROOT = Path(__file__).resolve().parent.parent


def call(path, body=None):
    request = urllib.request.Request(BASE+path, data=json.dumps(body).encode() if body is not None else None,
                                     headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(request, timeout=5) as response:return json.load(response)


def prepare_video():
    import cv2
    import numpy as np
    from tools.prepare_ai_demo import SHA256, SOURCE
    image_path = ROOT/'data'/'ai-fixtures'/'basketball1.png'
    if not image_path.exists():raise RuntimeError('Run python -m tools.prepare_ai_demo first')
    if hashlib.sha256(image_path.read_bytes()).hexdigest() != SHA256:raise ValueError('Fixture checksum mismatch')
    people = cv2.resize(cv2.imread(str(image_path)), (640,480))
    blank = np.zeros_like(people)
    output = ROOT/'data'/'videos'/'deskbuddy-coreiot-t09.avi'
    output.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(str(output), cv2.VideoWriter_fourcc(*'MJPG'), 8, (640,480))
    if not writer.isOpened():raise RuntimeError('Cannot create diagnostic video')
    try:
        for frame, seconds in ((people,20),(blank,40),(people,30)):
            for _ in range(seconds*8):writer.write(frame)
    finally:writer.release()
    return output.name, {'source':SOURCE,'source_sha256':SHA256,'duration_s':90,
                         'segments_s':{'people_first':20,'blank':40,'people_last':30},
                         'constructed_diagnostic_sequence':True,'opencv':cv2.__version__}


def main():
    initial = call('/api/state')
    if initial['cloud']['status'] != 'connected':raise RuntimeError('Connect CoreIOT first; no changes made')
    if initial['ai']['status'] in ('starting','running','stale','stopping'):
        raise RuntimeError('An AI session is already active; no changes made')
    filename, fixture = prepare_video()
    old_policy = initial['ai']['policy']
    run = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    directory = ROOT/'data'/'ai-evidence'
    directory.mkdir(parents=True, exist_ok=True)
    path = directory/('t09-live-'+run+'.json')
    report = {'run':run,'status':'running','fixture':fixture,'camera_opened':False,'replay':True,
              'cloud_entity':'DeskBuddy Gateway','topic':'v1/devices/me/telemetry',
              'broker_ack_verified':False,'cloud_persistence_verified':False,
              'cloud_persistence_note':'Awaiting user observation of CoreIOT Latest telemetry',
              'observations':[],'events':[]}
    (directory/'t09-current.json').write_text(json.dumps({'report':str(path)}), encoding='utf-8')
    session = None
    def save():path.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    save()
    try:
        call('/api/ai/start', {'source':'video','file':filename})
        state = call('/api/state');session = state['ai']['session']
        report.update(session=session, started_ts=state['ts'])
        call('/api/ai/policy', {'confirm_samples':3,'away_after_s':10,'auto_off':False})
        print(json.dumps({'phase':'started','session':session,'report':str(path)}), flush=True)
        deadline = time.monotonic()+130
        previous_frame = None
        previous_presence = 'initial'
        while time.monotonic()<deadline:
            state = call('/api/state');ai = state['ai'];cloud = state['cloud']
            if ai['session'] != session:raise RuntimeError('AI session changed; leaving the new session alone')
            if cloud['status'] != 'connected':raise RuntimeError('MQTT disconnected during verification')
            if ai['last_seen'] != previous_frame:
                previous_frame = ai['last_seen']
                report['observations'].append({'observed_ts':state['ts'],'ai':ai['telemetry'],
                    'gateway_last_publish':cloud.get('gateway_last_publish'),
                    'last_gateway_ack':cloud.get('last_gateway_ack'), 'ack_count':cloud.get('ack_count')})
                save()
            if ai['presence'] is not previous_presence:
                previous_presence = ai['presence']
                print(json.dumps({'phase':'presence','presence':ai['presence'],'count':ai['count'],
                                  'frame_ts_ms':ai['telemetry'].get('ai_frame_ts_ms')}), flush=True)
            if ai['status'] in ('error','stopped','completed'):break
            time.sleep(.25)
        if ai['status'] != 'completed':raise RuntimeError('AI replay did not complete normally')
        report['events'] = [e for e in call('/api/events') if e['data'].get('session')==session]
        ack_times = sorted({row['last_gateway_ack'] for row in report['observations']
                            if row['ai'].get('ai_online') and row['last_gateway_ack'] is not None
                            and row['last_gateway_ack']>=report['started_ts']})
        observed = {row['ai'].get('ai_presence') for row in report['observations']}
        if not {True,False}.issubset(observed):raise RuntimeError('Missing confirmed presence transitions')
        if len(ack_times)<3:raise RuntimeError('Insufficient live gateway PUBACK evidence')
        if not all(row['ai']['ai_replay'] is True and row['ai']['ai_simulated'] is False for row in report['observations']):
            raise RuntimeError('Inference provenance mismatch')
        report.update(status='local inference and live broker ACK verified', broker_ack_verified=True,
                      distinct_gateway_ack_count=len(ack_times), finished_ts=state['ts'],
                      presence_event_order=[e['kind'] for e in reversed(report['events'])],
                      last_observed_ai=report['observations'][-1]['ai'])
    except Exception as error:
        report.update(status='failed', error=str(error))
        raise
    finally:
        current = call('/api/state')['ai']
        if session is not None and current['session']==session:
            call('/api/ai/stop', {})
            call('/api/ai/policy', old_policy)
            report['policy_restored']=True
        save()
    print(json.dumps({key:report[key] for key in ('status','distinct_gateway_ack_count','cloud_persistence_verified','presence_event_order')}), flush=True)


if __name__=='__main__':main()
