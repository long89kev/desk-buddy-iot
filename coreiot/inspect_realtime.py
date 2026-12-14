"""Read an exported RuleChain; report persistence/notification settings without editing it."""
import argparse
import hashlib
import json
from pathlib import Path


def inspect_export(data):
    found=[]
    def walk(value,path='$'):
        if isinstance(value,dict):
            if str(value.get('type','')).endswith('.TbMsgTimeseriesNode'):
                config=value.get('configuration',{})
                if isinstance(config,str):
                    try:config=json.loads(config)
                    except ValueError:config={}
                if not isinstance(config,dict):config={}
                settings=config.get('processingSettings')
                result={'path':path,'name':value.get('name','Save Timeseries'),
                        'websocket_status':'unknown','evidence':[]}
                if isinstance(settings,dict):
                    mode=settings.get('type')
                    result['processing_mode']=mode
                    if mode=='ADVANCED':
                        ws=settings.get('webSockets',{})
                        ws=ws if isinstance(ws,dict) else {}
                        result['websocket_strategy']=ws.get('type')
                        if ws.get('type')=='SKIP':
                            result.update(websocket_status='suppressed',evidence=['processingSettings.webSockets.type=SKIP'])
                        elif ws.get('type')=='DEDUPLICATE':
                            result.update(websocket_status='deduplicated',evidence=['WebSocket notifications are rate-limited'])
                            result['interval_seconds']=ws.get('deduplicationIntervalSecs')
                        elif ws.get('type')=='ON_EVERY_MESSAGE':
                            result.update(websocket_status='enabled',evidence=['WebSockets configured ON_EVERY_MESSAGE'])
                        # Preserve the distinction between current snapshot and push updates.
                        result['latest_strategy']=(settings.get('latest') or {}).get('type') if isinstance(settings.get('latest'),dict) else None
                    elif mode in ('ON_EVERY_MESSAGE','WEBSOCKETS_ONLY'):
                        result.update(websocket_status='enabled',evidence=[f'Basic processing mode {mode} sends WebSocket notifications'])
                    elif mode=='DEDUPLICATE':
                        result.update(websocket_status='deduplicated',evidence=['Basic deduplication also limits WebSocket notifications'])
                        result['interval_seconds']=settings.get('deduplicationIntervalSecs')
                else:
                    result.update(websocket_status='legacy_or_unspecified',evidence=[
                        'No processingSettings block. Older schemas do not expose an independent WebSocket strategy.',
                        'This export alone does not prove realtime delivery or a WebSocket failure.'])
                    if 'skipLatestPersistence' in config:
                        result['skip_latest_persistence']=config['skipLatestPersistence']
                found.append(result)
            for key,item in value.items():walk(item,f'{path}.{key}')
        elif isinstance(value,list):
            for i,item in enumerate(value):walk(item,f'{path}[{i}]')
    walk(data)
    return {'save_timeseries_nodes':found,'found_count':len(found),
            'explicit_websocket_suppression':any(n['websocket_status']=='suppressed' for n in found),
            'notes':['Read-only inspection: no Root/node/connection changes.',
                     'Enabled configuration does not verify browser authentication/subscription or server runtime routing.',
                     'Only relevant strategy fields are reported; unrelated node credentials are not printed.']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('export',type=Path,help='Actual exported Root RuleChain JSON')
    parser.add_argument('--output',type=Path,help='Optional JSON report path; never replaces the input')
    args=parser.parse_args()
    raw=args.export.read_bytes()
    data=json.loads(raw.decode('utf-8-sig'))
    report=inspect_export(data)
    report['source_sha256']=hashlib.sha256(raw).hexdigest()
    rendered=json.dumps(report,indent=2,ensure_ascii=False)+'\n'
    if args.output:
        if args.output.resolve()==args.export.resolve():parser.error('Output must differ from input')
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(rendered,encoding='utf-8')
    print(rendered)


if __name__=='__main__':main()
