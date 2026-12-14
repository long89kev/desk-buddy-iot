"""Run: python -m gateway.server (Python 3.10+, no mandatory packages)."""
import argparse
import csv
import io
import json
import logging
import mimetypes
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from .core import Core, Conflict
from .serial_transport import SerialTransport
from .mqtt_bridge import BridgeManager, mqtt_examples
from .ai import AIManager

ROOT = Path(__file__).resolve().parent.parent
STATIC = Path(__file__).parent/'static'
LOG = logging.getLogger('deskbuddy')


def make_server(core, host='127.0.0.1', port=8765, cloud=None, ai=None, https_origin=None):
    class Handler(BaseHTTPRequestHandler):
        server_version = 'DeskBuddy/0.1'

        def log_message(self, fmt, *args):
            LOG.debug(fmt,*args)

        def send(self, status, data, content_type='application/json; charset=utf-8', extra=None):
            body = data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False,allow_nan=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type',content_type)
            self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            if extra:
                for k,v in extra.items():self.send_header(k,v)
            self.end_headers()
            try:self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError):pass

        def request_origin(self):
            authority = self.headers.get('Host', '')
            if https_origin and 'https://' + authority.lower() == https_origin:
                return https_origin
            local_origin = 'http://' + authority
            actual = urlparse(local_origin)
            if actual.hostname in ('localhost', '127.0.0.1') and actual.port == self.server.server_port:
                return local_origin

        def do_GET(self):
            try:
                if not self.request_origin():
                    return self.send(403,{'error':'Host không hợp lệ'})
                path = urlparse(self.path).path
                if path == '/api/health':
                    return self.send(200,{'app':'desk-buddy','status':'ok','mode':core.mode})
                if path == '/api/state':return self.send(200,core.snapshot())
                if path == '/api/events':return self.send(200,core.detected_events(1000))
                if path == '/api/ai/sources':return self.send(200,{'videos':ai.sources() if ai else []})
                if path == '/api/ai/preview.jpg':
                    picture=ai.image() if ai else None
                    return self.send(200,picture,'image/jpeg') if picture else self.send(404,{'error':'Chưa có khung hình AI'})
                if path == '/api/export/mqtt':return self.send(200,mqtt_examples(core.snapshot()))
                if path == '/api/export/csv':
                    out=io.StringIO(newline=''); writer=csv.writer(out)
                    writer.writerow(['timestamp_unix','device','values_json','simulated'])
                    for row in reversed(core.samples()):
                        simulated=json.loads(row['data']).get('simulated',core.mode=='simulation')
                        writer.writerow([row['ts'],row['device'],row['data'],simulated])
                    return self.send(200,('\ufeff'+out.getvalue()).encode('utf-8'),'text/csv; charset=utf-8',{'Content-Disposition':'attachment; filename="desk-buddy-telemetry.csv"'})
                if path.startswith('/api/commands/'):
                    cmd = core.get_command(path.rsplit('/',1)[-1])
                    return self.send(200,cmd) if cmd else self.send(404,{'error':'Không tìm thấy lệnh'})
                files = {
                    '/': 'index.html', '/help': 'help.html', '/app.js': 'app.js', '/i18n.js': 'i18n.js',
                    '/style.css': 'style.css', '/ui-enhancements.css': 'ui-enhancements.css',
                    '/desk-scene.css': 'desk-scene.css', '/desk-scene.js': 'desk-scene.js',
                    '/vendor/three/three-r187.js': 'vendor/three/three-r187.js',
                    '/vendor/three/LICENSE': 'vendor/three/LICENSE',
                }
                if path in files:
                    file=STATIC/files[path]
                    mime = 'text/javascript' if file.suffix == '.js' else (
                        mimetypes.guess_type(str(file))[0] or 'text/plain')
                    return self.send(200,file.read_bytes(),mime+'; charset=utf-8')
                self.send(404,{'error':'Không tìm thấy đường dẫn'})
            except ValueError:
                self.send(400,{'error':'Yêu cầu không hợp lệ'})
            except Exception:
                LOG.exception('GET failed')
                self.send(500,{'error':'Lỗi gateway; kiểm tra log'})

        def do_POST(self):
            try:
                expected_origin = self.request_origin()
                if not expected_origin:return self.send(403,{'error':'Host không hợp lệ'})
                length=int(self.headers.get('Content-Length','0'))
                if not 0 < length <= 65536:return self.send(413,{'error':'Kích thước yêu cầu không hợp lệ'})
                raw=self.rfile.read(length)
                origin=self.headers.get('Origin')
                if origin and origin != expected_origin:
                    return self.send(403,{'error':'Origin không hợp lệ'})
                if self.headers.get_content_type()!='application/json':return self.send(415,{'error':'Cần Content-Type application/json'})
                body=json.loads(raw)
                if not isinstance(body,dict):raise ValueError('Nội dung phải là JSON object')
                path=urlparse(self.path).path
                if path in ('/api/ai/start','/api/ai/stop','/api/ai/policy'):
                    if ai is None:return self.send(503,{'error':'AI adapter chưa sẵn sàng'})
                    if path=='/api/ai/start':ai.start(body)
                    elif path=='/api/ai/stop':
                        if body:raise ValueError('Stop takes no parameters')
                        ai.stop()
                    else:core.ai_configure(body)
                    return self.send(202,{'ok':True})
                if path=='/api/cloud/connect':
                    if cloud is None:return self.send(503,{'error':'Cloud adapter chưa sẵn sàng'})
                    cloud.connect(body)
                    return self.send(202,{'ok':True})
                if path=='/api/cloud/disconnect':
                    if body:raise ValueError('Không cần tham số cho ngắt kết nối')
                    if cloud is None:return self.send(503,{'error':'Cloud adapter chưa sẵn sàng'})
                    cloud.disconnect()
                    return self.send(200,{'ok':True})
                if path=='/api/commands':
                    if set(body)-{'device','method','params','request_id'}:raise ValueError('Trường lệnh không hợp lệ')
                    cmd=core.command(body.get('device'),body.get('method'),body.get('params'),request_key=body.get('request_id'))
                    return self.send(202,cmd)
                if path=='/api/simulation':
                    core.configure_simulation(body)
                    return self.send(200,{'ok':True})
                if path=='/api/pomodoro':
                    if set(body)-{'action','minutes'}:raise ValueError('Trường Pomodoro không hợp lệ')
                    core.timer(body.get('action'),body.get('minutes'))
                    return self.send(200,{'ok':True})
                self.send(404,{'error':'Không tìm thấy đường dẫn'})
            except Conflict as exc:self.send(409,{'error':str(exc)})
            except (ValueError,TypeError,UnicodeDecodeError) as exc:self.send(400,{'error':str(exc)})
            except Exception:
                LOG.exception('POST failed')
                self.send(500,{'error':'Lỗi gateway; kiểm tra log'})

    server=ThreadingHTTPServer((host,port),Handler)
    server.daemon_threads=True
    return server


def run():
    parser=argparse.ArgumentParser(description='Desk Buddy simulator and local gateway')
    parser.add_argument('--port',type=int,default=8765)
    parser.add_argument('--db',help='SQLite path; hardware and simulation have separate defaults')
    parser.add_argument('--mode',choices=['simulation','hardware'],default='simulation')
    parser.add_argument('--serial-port',help='Explicit Yolo UNO port, e.g. COM5')
    parser.add_argument('--https-origin', help='Public-facing HTTPS origin of a trusted reverse proxy, e.g. https://host.example:8765')
    args=parser.parse_args()
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
    if args.mode=='hardware' and not args.serial_port:parser.error('--serial-port is required for hardware')
    if args.mode=='simulation' and args.serial_port:parser.error('Serial is disabled in simulation mode')
    if args.https_origin:
        try:
            proxy_url = urlparse(args.https_origin)
            if (proxy_url.scheme != 'https' or not proxy_url.hostname or proxy_url.username is not None
                    or (proxy_url.port is not None and proxy_url.port < 1)
                    or args.https_origin != 'https://' + proxy_url.netloc):
                raise ValueError
        except ValueError:
            parser.error('--https-origin must be an HTTPS origin with no path, credentials, query, or fragment')
        args.https_origin = 'https://' + proxy_url.netloc.lower()
    db_path=args.db or str(ROOT/'data'/('deskbuddy-hardware.sqlite3' if args.mode=='hardware' else 'deskbuddy.sqlite3'))
    core=Core(db_path,mode=args.mode); bridge=BridgeManager(core); stop=threading.Event()
    transport=SerialTransport(core,args.serial_port) if args.mode=='hardware' else None
    ai=AIManager(core,ROOT/'data'/'videos')
    try:
        server=make_server(core,port=args.port,cloud=bridge,ai=ai,https_origin=args.https_origin)
    except OSError:
        core.close(); raise
    def worker():
        while not stop.wait(.2):
            try:
                core.tick()
                ai.tick()
                if transport:transport.tick()
                bridge.tick()
            except Exception:LOG.exception('Gateway worker failed')
    bridge.start()
    thread=threading.Thread(target=worker,name='desk-buddy-worker',daemon=True);thread.start()
    LOG.info('Desk Buddy: http://127.0.0.1:%s | %s',args.port,args.mode.upper())
    try:server.serve_forever(poll_interval=.25)
    except KeyboardInterrupt:pass
    finally:
        stop.set();thread.join();bridge.stop();server.server_close()
        ai.stop()
        if transport:transport.close()
        core.close()


if __name__=='__main__':run()
