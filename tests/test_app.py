import json
import os
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
import app

class WorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        app.DB = Path(cls.tmp.name) / 'test.db'
        app.init_db()
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), app.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join(); cls.tmp.cleanup()

    def request(self, path, data=None):
        conn = HTTPConnection('127.0.0.1', self.server.server_port)
        conn.request('POST' if data is not None else 'GET', path, json.dumps(data) if data is not None else None, {'Content-Type':'application/json'})
        response = conn.getresponse(); result = json.loads(response.read()); conn.close()
        return response.status, result

    def test_workflow(self):
        self.assertEqual(self.request('/api/bins', {'name':'Park','location':'Main road','fill':85})[0], 200)
        self.assertEqual(self.request('/api/bins', {'name':'Bad','location':'Road','fill':101})[0], 400)
        bins = self.request('/api/data')[1]['bins']; bin_id = bins[0]['id']
        self.assertEqual(self.request('/api/routes', {'driver':'Asha','bin_ids':[bin_id]})[0], 200)
        route_id = self.request('/api/data')[1]['routes'][0]['id']
        self.assertEqual(self.request('/api/collect', {'route_id':route_id,'bin_id':bin_id})[0], 200)
        data = self.request('/api/data')[1]
        self.assertEqual(data['bins'][0]['fill'], 0)
        self.assertEqual(data['routes'][0]['status'], 'completed')
        self.assertEqual(self.request('/api/collect', {'route_id':route_id,'bin_id':bin_id})[0], 400)

if __name__ == '__main__': unittest.main()
