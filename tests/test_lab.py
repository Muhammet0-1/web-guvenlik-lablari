import http.client
import json
import os
from pathlib import Path
import platform
import sys
import threading
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab import create_servers
from browser_support import Browser


class LabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ui, cls.api, cls.lab = create_servers(0, 0)
        cls.origin = f'http://127.0.0.1:{cls.ui.server_port}'
        for server in (cls.ui, cls.api):
            threading.Thread(target=server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        for server in (cls.ui, cls.api):
            server.shutdown()
            server.server_close()

    def request(self, server, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
        try:
            connection.request(method, path, body, headers or {})
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            connection.close()

    def test_01_guards(self):
        for server in (self.ui, self.api):
            self.assertEqual(server.server_address[0], '127.0.0.1')
            self.assertEqual(self.request(server, 'GET', '/', headers={'Host':'evil.example'})[0], 421)
            self.assertEqual(self.request(server, 'GET', '/', headers={'Origin':'https://evil.example'})[0], 403)
            self.assertEqual(self.request(server, 'GET', '/', headers={'Origin':'null'})[0], 403)
        self.assertEqual(self.request(self.ui, 'POST', '/lab/start', '{"scenario":"simple"}')[0], 403)
        self.assertEqual(self.request(self.ui, 'POST', '/lab/start', '{"scenario":"external"}', {'Origin':self.origin})[0], 400)
        self.assertEqual(self.request(self.ui, 'GET', '/../../lab.py')[0], 404)
        self.assertEqual(self.request(self.ui, 'POST', '/lab/start', 'x'*129, {'Origin':self.origin})[0], 400)
        self.assertEqual(self.request(self.api, 'GET', '/exercise/invalid/simple', headers={'Origin':self.origin})[0], 403)

    def test_02_real_chromium(self):
        seen = set()
        observations = []
        expected = {'simple':(['GET'], False), 'denied':(['OPTIONS'], False),
                    'allowed':(['OPTIONS','PATCH'], True), 'missing':(['OPTIONS','PATCH'], False)}
        with Browser() as browser:
            browser.navigate(self.origin)
            for repeat in range(3):
                for scenario, (methods, readable) in expected.items():
                    browser.evaluate(f"document.getElementById('scenario').value={json.dumps(scenario)}; document.getElementById('scenario').dispatchEvent(new Event('change')); window.lastRun=null; document.getElementById('run').click()")
                    run = browser.until(lambda:browser.evaluate('window.lastRun'))
                    self.assertNotIn('error', run)
                    self.assertNotIn(run['id'], seen)
                    seen.add(run['id'])
                    self.assertEqual(run['readable'], readable, run)
                    self.assertEqual([event['method'] for event in run['events']], methods, run)
                    self.assertEqual({event['id'] for event in run['events']}, {run['id']})
                    self.assertEqual(self.lab.events, run['events'])
                    if readable:
                        self.assertEqual(run['responseBody'], {'marker':'SYNTHETIC-LAB','id':run['id']})
                    else:
                        self.assertIsNone(run['responseBody'])
                    observations.append({'repeat':repeat+1,'scenario':scenario,'methods':methods,'readable':readable,'unique_run':True})
                    if repeat == 0 and os.environ.get('LAB_SCREENSHOTS'):
                        browser.screenshot(str(Path(os.environ['LAB_SCREENSHOTS']) / (scenario + '.png')))
            old = next(iter(seen))
            if old != self.lab.run['id']:
                self.assertEqual(self.request(self.ui, 'GET', '/lab/log?id='+old)[0], 404)
                self.assertEqual(self.request(self.api, 'GET', '/exercise/'+old+'/simple', headers={'Origin':self.origin})[0], 409)
            browser.call('Emulation.setDeviceMetricsOverride', {'width':390,'height':844,'deviceScaleFactor':1,'mobile':True})
            self.assertFalse(browser.evaluate('document.documentElement.scrollWidth > innerWidth'))
            print('\nBROWSER_EVIDENCE=' + json.dumps({'browser':browser.version,'python':platform.python_version(),'os':'CachyOS Linux','observations':observations,'mobile_width_390_no_overflow':True}, ensure_ascii=False))


if __name__ == '__main__':
    unittest.main(verbosity=2)
