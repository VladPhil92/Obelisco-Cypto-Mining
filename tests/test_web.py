import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from obelisco.web import LocalServer, MAX_BODY

class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.server = LocalServer(cls.temp.name, 0)
        cls.worker = threading.Thread(target=cls.server.serve_forever)
        cls.worker.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.worker.join()
        cls.server.server_close()
        cls.temp.cleanup()
    def request(self, method, path, data=None, headers=None, auth=True):
        h = {"Host": self.server.host}
        if auth:
            h["X-Obelisco-Token"] = self.server.token
        if method == "POST":
            h.update({"Origin": self.server.origin, "Content-Type": "application/json"})
        h.update(headers or {})
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=15)
        try:
            conn.request(method, path, json.dumps(data).encode() if data is not None else None, h)
            response = conn.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            conn.close()
    def test_assets(self):
        for path in ("/", "/style.css", "/app.js"):
            code, headers, body = self.request("GET", path, auth=False)
            self.assertEqual(code, 200)
            self.assertIn("Content-Security-Policy", headers)
            self.assertTrue(body)
        self.assertIn(self.server.token.encode(), self.request("GET", "/", auth=False)[2])
    def test_status(self):
        code, _, body = self.request("GET", "/api/status")
        self.assertEqual(code, 200)
        self.assertEqual(len(json.loads(body)["tasks"]), 11)
    def test_rewards_upload_history(self):
        payload=Path("experiments/reward_batches_synthetic.json").read_text(encoding="utf-8")
        code, _, body=self.request("POST","/api/run",{"task":"rewards","mode":"upload","content":payload})
        self.assertEqual(code,200)
        report=json.loads(body)
        self.assertIsNone(report["report"]["result"]["wallet_balance_xmr"])
        self.assertEqual(report["report"]["result"]["duplicate_payment_observations"],1)
        self.assertEqual(self.request("GET","/api/history/"+report["id"])[0],200)
    @patch("obelisco.engine.subprocess.Popen")
    def test_unified_http_integration(self, popen):
        payload=Path("experiments/unified_synthetic.json").read_text(encoding="utf-8")
        code, _, body=self.request("POST","/api/run",{"task":"unified","mode":"upload","content":payload})
        self.assertEqual(code,200)
        result=json.loads(body)
        self.assertFalse(result["report"]["operational_authorization"])
        self.assertIsNone(result["report"]["result"]["hardware_recommendation"])
        self.assertEqual(self.request("GET","/api/history/"+result["id"])[0],200)
        popen.assert_not_called()
    def test_no_token(self):
        self.assertEqual(self.request("GET", "/api/status", auth=False)[0], 403)
    def test_wrong_host(self):
        self.assertEqual(self.request("GET", "/", headers={"Host":"attacker.invalid"})[0], 403)
    def test_wrong_origin(self):
        self.assertEqual(self.request("POST", "/api/run", {}, {"Origin":"https://attacker.invalid"})[0], 403)
    @patch("obelisco.engine.subprocess.Popen")
    def test_analysis_roundtrip(self, popen):
        code, _, body = self.request("POST", "/api/run", {"task":"algorithms","mode":"none","content":None})
        self.assertEqual(code, 200)
        report = json.loads(body)
        self.assertFalse(report["report"]["operational_authorization"])
        self.assertEqual(self.request("GET", "/api/history/"+report["id"])[0], 200)
        self.assertEqual(self.request("GET", "/api/history")[0], 200)
        popen.assert_not_called()
    def test_upload(self):
        payload = Path("experiments/twin_synthetic.json").read_text(encoding="utf-8")
        code, _, body = self.request("POST", "/api/run", {"task":"twin","mode":"upload","content":payload})
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(body)["report"]["source"], "synthetic")
    @patch("obelisco.engine.subprocess.Popen")
    def test_no_execution_or_arbitrary_paths(self, popen):
        for data in ({"task":"mine","mode":"none","content":None},
                     {"task":"twin","mode":"upload","content":None,"path":"../secret"},
                     {"task":"benchmark","mode":"none","content":None}):
            self.assertEqual(self.request("POST", "/api/run", data)[0], 400)
        self.assertEqual(self.request("GET", "/../../config.local.json")[0], 404)
        popen.assert_not_called()
    def test_body_limit(self):
        self.assertEqual(self.request("POST", "/api/run", headers={"Content-Length":str(MAX_BODY+1)})[0], 413)
    def test_busy(self):
        with self.server.analysis_lock:
            self.assertEqual(self.request("POST", "/api/run", {"task":"plan","mode":"none","content":None})[0], 409)
