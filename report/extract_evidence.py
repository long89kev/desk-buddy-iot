"""Export a bounded, non-sensitive summary of the existing local evidence."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    'ai_trial': 'data/ai-evidence/t09-live-20261107T112457Z.json',
    'cloud_readback': 'data/ai-evidence/t09-live-20261107T112457Z-coreiot-readback.json',
    'notification': 'data/notification-evidence/20261107T111836Z.json',
}


def main():
    records = {key: json.loads((ROOT / path).read_text(encoding='utf-8-sig'))
               for key, path in FILES.items()}
    ai, readback, notification = (records[key] for key in FILES)
    times = [row['ai']['ai_inference_ms'] for row in ai['observations']]
    matched = next(row['ai'] for row in ai['observations']
                   if row['ai']['ai_frame_ts_ms'] == readback['matched_frame_ts_ms'])
    fields = readback['matched_local_fields']
    if not all(matched[key] == readback['values'][key] for key in fields):
        raise ValueError('The recorded cloud values do not match the local frame')
    output = {
        'scope': 'Existing historical records; not a new experiment',
        'sources': {key: {'path': path, 'sha256': hashlib.sha256((ROOT / path).read_bytes()).hexdigest()}
                    for key, path in FILES.items()},
        'ai_trial': {
            'run': ai['run'], 'fixture': ai['fixture'],
            'fresh_sample_count': len(times),
            'inference_min_ms': min(times), 'inference_max_ms': max(times),
            'distinct_gateway_ack_count': ai['distinct_gateway_ack_count'],
            'presence_event_order': ai['presence_event_order'],
            'replay': ai['replay'], 'camera_opened': ai['camera_opened'],
            'policy_restored': ai['policy_restored'],
        },
        'cloud_readback': {
            'source': readback['source'], 'matched_field_count': len(fields),
            'matched_fields': fields, 'matched_frame_ts_ms': readback['matched_frame_ts_ms'],
            'matched_values': {key: readback['values'][key] for key in fields},
            'cloud_transition_history_verified': readback['cloud_transition_history_verified'],
        },
        'notification': {key: notification[key] for key in (
            'run', 'mode', 'alarm_type', 'expected_notification_channel', 'notification_delivery')},
    }
    destination = Path(__file__).with_name('evidence') / 'summary.json'
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(json.dumps(output, indent=2) + '\n', encoding='utf-8')
    print(f'Evidence summarized: {len(times)} frames, {len(fields)} matching cloud fields, '
          f'inference {min(times):.2f}--{max(times):.2f} ms')


if __name__ == '__main__':
    main()
