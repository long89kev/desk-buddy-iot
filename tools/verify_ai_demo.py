"""Run the attributed replay through an already running local gateway; restore policy afterward."""
import json
import time
import urllib.request
from pathlib import Path

BASE='http://127.0.0.1:8765'
ROOT=Path(__file__).resolve().parent.parent


def call(path, body=None):
    request=urllib.request.Request(BASE+path, data=json.dumps(body).encode() if body is not None else None,
                                   headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=5) as response:return json.load(response)


def main():
    state=call('/api/state')
    if state['ai']['status'] in ('starting','running','stale','stopping'):raise RuntimeError('An AI session is already active; no changes made')
    old_policy=state['ai']['policy'];session=None;summary={}
    evidence=ROOT/'data'/'ai-evidence';evidence.mkdir(parents=True,exist_ok=True)
    try:
        call('/api/ai/policy', {'confirm_samples':3,'away_after_s':5,'auto_off':False})
        call('/api/ai/start', {'source':'video','file':'deskbuddy-demo.avi'})
        started=time.monotonic();samples=[];seen=None;saved_preview=False
        while time.monotonic()-started<35:
            state=call('/api/state');ai=state['ai'];session=ai['session']
            if ai['last_seen']!=seen:
                seen=ai['last_seen'];samples.append({k:ai[k] for k in ('status','presence','count','inference_ms','absence_s','replay','frame')})
                if ai['count'] and not saved_preview:
                    with urllib.request.urlopen(BASE+'/api/ai/preview.jpg',timeout=5) as response:(evidence/'sample-preview.jpg').write_bytes(response.read())
                    saved_preview=True
            if ai['status'] in ('error','completed','stopped'):break
            time.sleep(.25)
        events=[e for e in call('/api/events') if e['data'].get('session')==session]
        kinds=[e['kind'] for e in reversed(events)]
        if ai['status']!='completed' or not all(k in kinds for k in ('ai_present','ai_absent','ai_away','ai_completed')):
            raise RuntimeError('Replay did not complete the expected transitions: '+str(kinds))
        if not all(e['data']['replay'] for e in events):raise RuntimeError('Replay provenance missing')
        summary={'session':session,'elapsed_s':round(time.monotonic()-started,2),'camera_opened':False,
                 'source':'deskbuddy-demo.avi','replay':True,'cloud_delivery_test':'separate loopback Paho unittest; not live CoreIOT',
                 'observations':samples,'events':events,'event_order':kinds,
                 'auto_off':False,'status':'passed'}
        (evidence/'gateway-replay-result.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({k:summary[k] for k in ('status','elapsed_s','camera_opened','replay','event_order')},ensure_ascii=False))
    finally:
        current=call('/api/state')['ai']
        if session is None or current['session']==session:
            call('/api/ai/stop',{})
            call('/api/ai/policy',old_policy)


if __name__=='__main__':main()
