"""Build the current two-S3 cloud dashboard without changing legacy imports."""
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / 'import' / 'desk_buddy_dashboard_s3_hardware_vi.json'
TITLE = 'Desk Buddy — Hai S3 · DHT22'


def build():
    source = ROOT / 'import' / 'desk_buddy_dashboard_vi_status_fix.json'
    dashboard = copy.deepcopy(json.loads(source.read_text(encoding='utf-8')))
    dashboard.update(title=TITLE, name=TITLE)
    config = dashboard['configuration']
    # Matches the time window saved and verified on CoreIOT 4.3.1.9.
    # The inherited AVG configuration left charts empty and raised aggMap errors.
    config['timewindow'] = {
        'selectedTab': 0,
        'realtime': {'realtimeType': 0, 'timewindowMs': 1800000},
        'aggregation': {'type': 'NONE', 'limit': 20000},
    }
    config['states']['default']['name'] = TITLE
    for widget in config['widgets'].values():
        cfg = widget['config']
        if widget['type'] == 'static':
            widget['title'] = cfg['title'] = TITLE
            cfg['settings']['cardHtml'] = (
                '<div class="desk-header"><h1>' + TITLE + '</h1>'
                '<p>DHT22 và quang trở CdS · Ánh sáng tương đối (%) · '
                'LED kênh 1, quạt kênh 2 · Trạng thái relay sau ACK của bo.</p></div>')
        for datasource in cfg.get('datasources', []):
            for key in datasource.get('dataKeys', []):
                if key['name'] == 'presence':
                    widget['title'] = cfg['title'] = key['label'] = 'Loại dữ liệu'
                    key['name'] = 'simulated'
                    key.update(units='', decimals=0, usePostProcessing=True,
                               postFuncBody=(
                                   'var v = typeof value === "string" ? value.trim().toLowerCase() : value;\n'
                                   'if (v === false || v === 0 || v === "false" || v === "0") return "THIẾT BỊ THẬT";\n'
                                   'if (v === true || v === 1 || v === "true" || v === "1") return "GIẢ LẬP";\n'
                                   'return "—";'))
                elif key['name'] == 'light':
                    key.update(label='Ánh sáng tương đối', units='%', decimals=0)
                    title = ('Ánh sáng tương đối · 30 phút gần nhất'
                             if widget['type'] == 'timeseries' else 'Ánh sáng tương đối')
                    widget['title'] = cfg['title'] = title
    return dashboard


if __name__ == '__main__':
    OUTPUT.write_text(json.dumps(build(), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(OUTPUT)
