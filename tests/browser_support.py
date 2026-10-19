"""Small stdlib CDP client for installed Chromium; no downloaded browser/runtime."""
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import urllib.request


class Browser:
    def __enter__(self):
        executable = os.environ.get('CHROMIUM_BIN') or shutil.which('chromium') or shutil.which('google-chrome')
        if not executable:
            raise RuntimeError('Install Chromium separately or set CHROMIUM_BIN; no automatic installation')
        self.temp = tempfile.TemporaryDirectory(prefix='lab-chromium-')
        self.version = subprocess.check_output([executable, '--version'], text=True).strip()
        self.process = subprocess.Popen([executable, '--headless', '--no-first-run', '--no-default-browser-check',
                                         '--disable-background-networking', '--disable-component-update',
                                         '--remote-debugging-address=127.0.0.1', '--remote-debugging-port=0',
                                         '--user-data-dir=' + self.temp.name, 'about:blank'],
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            active = Path(self.temp.name) / 'DevToolsActivePort'
            self.until(lambda: active.exists(), 15)
            port = int(active.read_text().splitlines()[0])
            def find_page():
                with urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list', timeout=2) as response:
                    return next((p for p in json.load(response) if p['type'] == 'page'), None)
            page = self.until(find_page, 10)
            from urllib.parse import urlsplit
            address = urlsplit(page['webSocketDebuggerUrl'])
            self.socket = socket.create_connection((address.hostname, address.port), timeout=10)
            key = base64.b64encode(os.urandom(16)).decode()
            request = f'GET {address.path} HTTP/1.1\r\nHost: {address.netloc}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n'
            self.socket.sendall(request.encode())
            response = b''
            while not response.endswith(b'\r\n\r\n'):
                response += self.socket.recv(1)
            accept = base64.b64encode(hashlib.sha1((key + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest())
            if b' 101 ' not in response or accept not in response:
                raise RuntimeError('WebSocket handshake failed')
            self.counter = 0
            self.call('Page.enable')
            self.call('Runtime.enable')
            return self
        except BaseException:
            self.__exit__(None, None, None)
            raise

    @staticmethod
    def until(predicate, seconds=8):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            result = predicate()
            if result:
                return result
            time.sleep(.05)
        raise TimeoutError('Browser condition timed out')

    def read(self, size):
        value = b''
        while len(value) < size:
            chunk = self.socket.recv(size - len(value))
            if not chunk:
                raise RuntimeError('Browser socket closed')
            value += chunk
        return value

    def call(self, method, params=None):
        self.counter += 1
        data = json.dumps({'id':self.counter, 'method':method, 'params':params or {}}).encode()
        mask = os.urandom(4)
        header = bytes([0x81, 0x80 | len(data)]) if len(data) < 126 else bytes([0x81, 0xfe]) + struct.pack('!H', len(data))
        self.socket.sendall(header + mask + bytes(c ^ mask[i % 4] for i, c in enumerate(data)))
        while True:
            first, second = self.read(2)
            length = second & 127
            if length == 126:
                length = struct.unpack('!H', self.read(2))[0]
            elif length == 127:
                length = struct.unpack('!Q', self.read(8))[0]
            if second & 128:
                raise RuntimeError('Unexpected masked server frame')
            payload = self.read(length)
            if first & 15 == 8:
                raise RuntimeError('Browser closed connection')
            value = json.loads(payload)
            if value.get('id') == self.counter:
                if 'error' in value:
                    raise RuntimeError(value['error'])
                return value.get('result', {})

    def evaluate(self, expression):
        result = self.call('Runtime.evaluate', {'expression':expression, 'returnByValue':True, 'awaitPromise':True})
        if 'exceptionDetails' in result:
            raise RuntimeError(result['exceptionDetails'])
        return result.get('result', {}).get('value')

    def navigate(self, url):
        self.call('Page.navigate', {'url':url})
        self.until(lambda:self.evaluate("document.readyState === 'complete' && !!document.getElementById('run')"))

    def screenshot(self, path, width=1080, height=1250):
        self.call('Emulation.setDeviceMetricsOverride', {'width':width, 'height':height, 'deviceScaleFactor':1, 'mobile':False})
        data = self.call('Page.captureScreenshot', {'format':'png', 'captureBeyondViewport':False})
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(base64.b64decode(data['data']))

    def __exit__(self, *_):
        if hasattr(self, 'socket'):
            self.socket.close()
        if hasattr(self, 'process'):
            self.process.terminate()
            try:
                self.process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        if hasattr(self, 'temp'):
            self.temp.cleanup()
