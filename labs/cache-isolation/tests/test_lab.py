import http.client
import json
import os
from pathlib import Path
import platform
import sys
import threading
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab import CacheModel, create_server
from browser_support import Browser


class ModelTests(unittest.TestCase):
    def test_acceptance_and_event_bound(self):
        model = CacheModel()
        for first, second in [('ALICE-LAB','BOB-LAB'),('BOB-LAB','ALICE-LAB')]:
            model.reset()
            a = model.request('broken', first)['event']
            b = model.request('broken', second)['event']
            self.assertEqual(a['status'], 'MISS')
            self.assertEqual(b['status'], 'HIT')
            self.assertTrue(b['violation'])
            self.assertEqual(b['returned_marker'], first)
            self.assertEqual(a['key'], b['key'])
            self.assertIsNone(b['origin_marker'])
            model.reset()
            a = model.request('context', first)['event']
            b = model.request('context', second)['event']
            self.assertNotEqual(a['key'], b['key'])
            for user in (first, second):
                own = model.request('context', user)['event']
                self.assertEqual(own['status'], 'HIT')
                self.assertEqual(own['returned_marker'], user)
                self.assertFalse(own['violation'])
            self.assertEqual(len(model.entries), 2)
            model.reset()
            a = model.request('public', first)['event']
            b = model.request('public', second)['event']
            self.assertEqual(a['status'], 'MISS')
            self.assertEqual(b['status'], 'HIT')
            self.assertEqual(b['returned_marker'], 'PUBLIC-CATALOG')
            self.assertFalse(b['violation'])
            self.assertEqual(a['key'], b['key'])
            model.reset()
            for user in (first, second, first):
                data = model.request('no-store', user)
                self.assertEqual(data['event']['status'], 'MISS')
                self.assertEqual(data['event']['origin_marker'], user)
                self.assertEqual(data['event']['returned_marker'], user)
                self.assertFalse(data['event']['stored'])
                self.assertEqual(data['cache_entries'], 0)
            self.assertEqual(data['origin_calls'], 3)
            self.assertEqual(model.reset(), {'scenario':None,'events':[],'cache_entries':0,'sequence':0,'origin_calls':0})
        for _ in range(205):
            model.request('context','ALICE-LAB')
        self.assertEqual(len(model.events), 200)
        self.assertEqual(model.events[0]['sequence'], 6)
        changed = model.request('public','BOB-LAB')
        self.assertEqual(changed['sequence'], 1)
        self.assertEqual(changed['cache_entries'], 1)
        with self.assertRaises(ValueError):
            model.request('remote', 'ALICE-LAB')
        with self.assertRaises(ValueError):
            model.request('context', 'REAL-USER')


class HTTPAndBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server, cls.model = create_server(0)
        cls.origin = f'http://127.0.0.1:{cls.server.server_port}'
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def request(self, method, path, body=None, headers=None):
        connection=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=5)
        try:
            connection.request(method,path,body,headers or {})
            response=connection.getresponse()
            return response.status,dict(response.getheaders()),response.read()
        finally:
            connection.close()

    def test_01_http_guards_and_reset(self):
        self.assertEqual(self.server.server_address[0],'127.0.0.1')
        self.assertEqual(self.request('GET','/',headers={'Host':'evil.example'})[0],421)
        for origin in ['https://evil.example','null']:
            self.assertEqual(self.request('GET','/',headers={'Origin':origin})[0],403)
        self.assertEqual(self.request('POST','/lab/reset','{}')[0],403)
        for body in ['{"scenario":"broken","user":"REAL-USER"}','{"scenario":"remote","user":"ALICE-LAB"}','x'*129,'[]']:
            self.assertEqual(self.request('POST','/lab/request',body,{'Origin':self.origin})[0],400)
        self.assertEqual(self.request('GET','/../lab.py')[0],404)
        self.assertEqual(self.request('POST','/lab/reset','{"unknown":1}',{'Origin':self.origin})[0],400)
        for user in ['ALICE-LAB','BOB-LAB']:
            status,headers,body=self.request('POST','/lab/request',json.dumps({'scenario':'broken','user':user}),{'Origin':self.origin})
            self.assertEqual(status,200)
            self.assertEqual(headers['Cache-Control'],'no-store')
        status,_,body=self.request('POST','/lab/reset','{}',{'Origin':self.origin})
        self.assertEqual(status,200)
        self.assertEqual(json.loads(body),{'scenario':None,'events':[],'cache_entries':0,'sequence':0,'origin_calls':0})

    def test_02_real_chromium(self):
        observations=[]
        with Browser() as browser:
            browser.navigate(self.origin)
            def click(button='run'):
                browser.evaluate(f"window.lastResult=null;document.getElementById('{button}').click()")
                data=browser.until(lambda:browser.evaluate('window.lastResult'))
                self.assertNotIn('error',data)
                return data
            def select(scenario):
                browser.evaluate(f"window.lastResult=null;document.getElementById('scenario').value={json.dumps(scenario)};document.getElementById('scenario').dispatchEvent(new Event('change'))")
                browser.until(lambda:browser.evaluate('window.lastResult'))
            def send(user):
                browser.evaluate(f"document.getElementById('user').value={json.dumps(user)}")
                return click()
            def capture(name):
                if os.environ.get('LAB_SCREENSHOTS'):
                    browser.screenshot(str(Path(os.environ['LAB_SCREENSHOTS'])/(name+'.png')),1080,1400)
            for index,(first,second) in enumerate([('ALICE-LAB','BOB-LAB'),('BOB-LAB','ALICE-LAB')]):
                for scenario in ['broken','context','public','no-store']:
                    select(scenario)
                    data=None
                    for user in (first,second,first,second):
                        data=send(user)
                        event=data['event']
                        if scenario=='broken':
                            self.assertEqual(event['returned_marker'],first)
                            self.assertEqual(event['violation'],user!=first)
                        else:
                            self.assertFalse(event['violation'])
                            self.assertEqual(event['returned_marker'],'PUBLIC-CATALOG' if scenario=='public' else user)
                        if scenario=='no-store':
                            self.assertEqual(event['status'],'MISS')
                            self.assertEqual(data['cache_entries'],0)
                        observations.append({k:event[k] for k in ['scenario','user','key','status','origin_marker','returned_marker','violation']})
                    self.assertEqual([e['sequence'] for e in data['events']],[1,2,3,4])
                    self.assertEqual(data['event']['status'],'MISS' if scenario=='no-store' else 'HIT')
                    self.assertEqual(data['cache_entries'],2 if scenario=='context' else (0 if scenario=='no-store' else 1))
                    self.assertEqual(browser.evaluate("document.querySelectorAll('#events tr').length"),4)
                    if index==0:capture(scenario)
                    elif scenario=='broken':capture('broken-reverse')
                    reset=click('reset')
                    self.assertEqual(reset,{'scenario':None,'events':[],'cache_entries':0,'sequence':0,'origin_calls':0})
                    self.assertEqual(self.model.snapshot(),reset)
                    self.assertEqual(browser.evaluate("document.querySelectorAll('#events tr').length"),0)
                    if index==0 and scenario=='no-store':capture('reset')
            browser.call('Emulation.setDeviceMetricsOverride',{'width':390,'height':844,'deviceScaleFactor':1,'mobile':True})
            self.assertFalse(browser.evaluate('document.documentElement.scrollWidth > innerWidth'))
            print('\nBROWSER_EVIDENCE='+json.dumps({'browser':browser.version,'python':platform.python_version(),'os':'CachyOS Linux','observations':observations,'full_resets':8,'mobile_width_390_no_overflow':True},ensure_ascii=False))


if __name__=='__main__':
    unittest.main(verbosity=2)
