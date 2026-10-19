#!/usr/bin/env python3
"""Two loopback origins, genuine CORS enforcement, synthetic ephemeral events."""
import argparse
import json
import re
import secrets
import signal
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

SCENARIOS = {'simple', 'denied', 'allowed', 'missing'}
ROOT = Path(__file__).parent / 'static'


class Lab:
    def __init__(self):
        self.lock = threading.Lock()
        self.run = None
        self.events = []

    def start(self, scenario):
        with self.lock:
            self.run = {'id': secrets.token_hex(16), 'scenario': scenario}
            self.events = []
            return dict(self.run)

    def record(self, run, method):
        with self.lock:
            if self.run != run:
                return False
            self.events.append({'sequence': len(self.events) + 1, 'method': method,
                                'id': run['id'], 'scenario': run['scenario']})
            return True


class Server(ThreadingHTTPServer):
    daemon_threads = True


def create_servers(ui_port=8765, api_port=8766):
    lab = Lab()

    class Handler(BaseHTTPRequestHandler):
        server_version = 'CORSLocalLab/1.0'

        def log_message(self, *_):
            pass  # Events are deliberately kept only in the current in-memory run.

        def reply(self, code, value, kind='application/json; charset=utf-8', cors=False):
            body = value if isinstance(value, bytes) else json.dumps(value, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('X-Frame-Options', 'DENY')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Content-Security-Policy', "default-src 'self'; connect-src 'self' " + api_origin + "; object-src 'none'; frame-ancestors 'none'")
            if cors:
                self.send_header('Access-Control-Allow-Origin', ui_origin)
                self.send_header('Vary', 'Origin')
                if self.command == 'OPTIONS':
                    self.send_header('Access-Control-Allow-Methods', 'PATCH')
                    self.send_header('Access-Control-Allow-Headers', 'content-type, x-lab-run')
                    self.send_header('Access-Control-Max-Age', '0')
            self.end_headers()
            self.wfile.write(body)

        def valid(self):
            port = self.server.server_port
            if self.headers.get('Host') != f'127.0.0.1:{port}':
                self.reply(421, {'error': 'Loopback Host required'})
                return False
            origin = self.headers.get('Origin')
            if origin is not None and origin != ui_origin:
                self.reply(403, {'error': 'Origin rejected'})
                return False
            if self.headers.get('Transfer-Encoding'):
                self.reply(400, {'error': 'Transfer-Encoding rejected'})
                return False
            return True

        def handle_request(self):
            if not self.valid():
                return
            path = urlsplit(self.path)
            if path.fragment or not self.path.startswith('/') or self.path.startswith('//'):
                return self.reply(400, {'error': 'Invalid path'})
            is_ui = self.server is ui
            if is_ui:
                if self.command == 'GET' and path.path == '/config.js':
                    return self.reply(200, ('window.LAB_API=' + json.dumps(api_origin) + ';').encode(), 'text/javascript; charset=utf-8')
                static = {'/': ('index.html', 'text/html; charset=utf-8'), '/app.js': ('app.js', 'text/javascript; charset=utf-8'), '/style.css': ('style.css', 'text/css; charset=utf-8')}
                if self.command == 'GET' and path.path in static:
                    filename, mime = static[path.path]
                    return self.reply(200, (ROOT / filename).read_bytes(), mime)
                if self.command == 'POST' and path.path == '/lab/start':
                    if self.headers.get('Origin') != ui_origin:
                        return self.reply(403, {'error': 'Origin required'})
                    try:
                        size = int(self.headers.get('Content-Length', '0'))
                        if not 0 < size <= 128:
                            raise ValueError()
                        data = json.loads(self.rfile.read(size))
                        if not isinstance(data, dict) or set(data) != {'scenario'} or data['scenario'] not in SCENARIOS:
                            raise ValueError()
                    except (ValueError, TypeError):
                        return self.reply(400, {'error': 'Select a known scenario'})
                    return self.reply(200, lab.start(data['scenario']))
                if self.command == 'GET' and path.path == '/lab/log':
                    query = parse_qs(path.query)
                    with lab.lock:
                        if not lab.run or query != {'id': [lab.run['id']]}:
                            return self.reply(404, {'error': 'No current run'})
                        return self.reply(200, {'events': list(lab.events)})
                return self.reply(404, {'error': 'Unknown route'})
            match = re.fullmatch(r'/exercise/([0-9a-f]{32})/(simple|denied|allowed|missing)', path.path)
            if not match or path.query or self.headers.get('Origin') != ui_origin:
                return self.reply(403, {'error': 'Controlled exercise only'})
            run = {'id': match[1], 'scenario': match[2]}
            scenario = run['scenario']
            if self.command == 'OPTIONS':
                requested = {x.strip().lower() for x in self.headers.get('Access-Control-Request-Headers', '').split(',')}
                if scenario == 'simple' or self.headers.get('Access-Control-Request-Method') != 'PATCH' or requested != {'content-type', 'x-lab-run'}:
                    return self.reply(400, {'error': 'Unexpected preflight'})
            elif self.command == 'GET':
                if scenario != 'simple':
                    return self.reply(405, {'error': 'Method rejected'})
            elif self.command == 'PATCH':
                if scenario not in {'allowed', 'missing'} or self.headers.get('X-Lab-Run') != run['id']:
                    return self.reply(403, {'error': 'Method rejected'})
                try:
                    size = int(self.headers.get('Content-Length', '0'))
                    if not 0 < size <= 128 or json.loads(self.rfile.read(size)) != {'marker': 'SYNTHETIC-LAB'}:
                        raise ValueError()
                except (ValueError, TypeError):
                    return self.reply(400, {'error': 'Synthetic body required'})
            else:
                return self.reply(405, {'error': 'Method rejected'})
            if not lab.record(run, self.command):
                return self.reply(409, {'error': 'Stale run'})
            if self.command == 'OPTIONS' and scenario == 'denied':
                return self.reply(403, {'error': 'Preflight intentionally denied'})
            return self.reply(200, {'marker': 'SYNTHETIC-LAB', 'id': run['id']}, cors=(self.command == 'OPTIONS' or scenario == 'allowed'))

        do_GET = do_POST = do_PATCH = do_OPTIONS = do_DELETE = do_PUT = handle_request

    ui = Server(('127.0.0.1', ui_port), Handler)
    try:
        api = Server(('127.0.0.1', api_port), Handler)
    except BaseException:
        ui.server_close()
        raise
    ui_origin = f'http://127.0.0.1:{ui.server_port}'
    api_origin = f'http://127.0.0.1:{api.server_port}'
    return ui, api, lab


def main():
    parser = argparse.ArgumentParser(description='CORS Local Lab — loopback only')
    parser.add_argument('--ui-port', type=int, default=8765)
    parser.add_argument('--api-port', type=int, default=8766)
    args = parser.parse_args()
    if not all(1024 <= p <= 65535 for p in (args.ui_port, args.api_port)) or args.ui_port == args.api_port:
        parser.error('Choose two different ports from 1024 to 65535')
    ui, api, _ = create_servers(args.ui_port, args.api_port)
    stop = threading.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stop.set())
    for server in (ui, api):
        threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f'CORS Local Lab: http://127.0.0.1:{ui.server_port}', flush=True)
    try:
        stop.wait()
    finally:
        for server in (ui, api):
            server.shutdown()
            server.server_close()


if __name__ == '__main__':
    main()
