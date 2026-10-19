#!/usr/bin/env python3
"""Loopback-only educational cache model; synthetic selectors are not authentication."""
import argparse
import json
from pathlib import Path
import signal
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

USERS = {'ALICE-LAB', 'BOB-LAB'}
SCENARIOS = {'broken', 'context', 'public', 'no-store'}
ROOT = Path(__file__).parent / 'static'


class CacheModel:
    def __init__(self):
        self.lock = threading.Lock()
        self.clear()

    def clear(self):
        self.scenario = None
        self.entries = {}
        self.events = []
        self.sequence = 0
        self.origin_calls = 0

    def snapshot(self):
        return {'scenario': self.scenario, 'events': list(self.events),
                'cache_entries': len(self.entries), 'sequence': self.sequence,
                'origin_calls': self.origin_calls}

    def reset(self):
        with self.lock:
            self.clear()
            return self.snapshot()

    def request(self, scenario, user):
        if scenario not in SCENARIOS or user not in USERS:
            raise ValueError('Fixed synthetic choices only')
        with self.lock:
            if self.scenario != scenario:
                self.clear()
                self.scenario = scenario
            path = '/catalog' if scenario == 'public' else '/profile'
            key = path + ('|user=' + user if scenario == 'context' else '')
            expected = 'PUBLIC-CATALOG' if scenario == 'public' else user
            stored = None if scenario == 'no-store' else self.entries.get(key)
            hit = stored is not None
            origin_marker = None
            if not hit:
                self.origin_calls += 1
                origin_marker = expected
                stored = {'marker': expected, 'generation': self.origin_calls}
                if scenario != 'no-store':
                    self.entries[key] = stored
            self.sequence += 1
            event = {'sequence': self.sequence, 'scenario': scenario, 'user': user,
                     'path': path, 'key': key, 'status': 'HIT' if hit else 'MISS',
                     'stored': scenario != 'no-store', 'expected_marker': expected,
                     'origin_marker': origin_marker, 'returned_marker': stored['marker'],
                     'returned_generation': stored['generation'],
                     'violation': stored['marker'] != expected}
            self.events.append(event)
            self.events = self.events[-200:]
            return {'event': dict(event), **self.snapshot()}


class Server(ThreadingHTTPServer):
    daemon_threads = True


def create_server(port=8767):
    model = CacheModel()

    class Handler(BaseHTTPRequestHandler):
        server_version = 'CacheIsolationLab/1.0'

        def log_message(self, *_):
            pass

        def reply(self, status, value, kind='application/json; charset=utf-8'):
            body = value if isinstance(value, bytes) else json.dumps(value, ensure_ascii=False).encode()
            self.send_response(status)
            for name, val in [('Content-Type', kind), ('Content-Length', str(len(body))),
                              ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff'),
                              ('X-Frame-Options', 'DENY'), ('Referrer-Policy', 'no-referrer'),
                              ('Content-Security-Policy', "default-src 'self'; object-src 'none'; frame-ancestors 'none'")]:
                self.send_header(name, val)
            self.end_headers()
            self.wfile.write(body)

        def handle_request(self):
            origin = f'http://127.0.0.1:{self.server.server_port}'
            if self.headers.get('Host') != f'127.0.0.1:{self.server.server_port}':
                return self.reply(421, {'error': 'Loopback Host required'})
            if self.headers.get('Origin') not in (None, origin):
                return self.reply(403, {'error': 'Origin rejected'})
            if self.headers.get('Transfer-Encoding'):
                return self.reply(400, {'error': 'Transfer-Encoding rejected'})
            path = urlsplit(self.path)
            if path.query or path.fragment or not self.path.startswith('/') or self.path.startswith('//'):
                return self.reply(400, {'error': 'Fixed paths only'})
            static = {'/': ('index.html', 'text/html; charset=utf-8'), '/app.js': ('app.js', 'text/javascript; charset=utf-8'), '/style.css': ('style.css', 'text/css; charset=utf-8')}
            if self.command == 'GET' and path.path in static:
                name, mime = static[path.path]
                return self.reply(200, (ROOT / name).read_bytes(), mime)
            if self.command != 'POST' or path.path not in {'/lab/request', '/lab/reset'}:
                return self.reply(404, {'error': 'Unknown route'})
            if self.headers.get('Origin') != origin:
                return self.reply(403, {'error': 'Origin required'})
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if not 0 < size <= 128:
                    raise ValueError()
                data = json.loads(self.rfile.read(size))
                if path.path == '/lab/reset':
                    if data != {}:
                        raise ValueError()
                    return self.reply(200, model.reset())
                if not isinstance(data, dict) or set(data) != {'scenario', 'user'}:
                    raise ValueError()
                return self.reply(200, model.request(data['scenario'], data['user']))
            except (ValueError, TypeError):
                return self.reply(400, {'error': 'Fixed synthetic choices only'})

        do_GET = do_POST = do_OPTIONS = do_PATCH = do_PUT = do_DELETE = handle_request

    return Server(('127.0.0.1', port), Handler), model


def main():
    parser = argparse.ArgumentParser(description='Cache Isolation Lab — loopback only')
    parser.add_argument('--port', type=int, default=8767)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error('Choose a port from 1024 to 65535')
    server, _ = create_server(args.port)
    stop = threading.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stop.set())
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f'Cache Isolation Lab: http://127.0.0.1:{server.server_port}', flush=True)
    try:
        stop.wait()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    main()
