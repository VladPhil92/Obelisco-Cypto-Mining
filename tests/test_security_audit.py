import hashlib
import http.client
import json
import sqlite3
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from obelisco.history import History, MAX_REPORT
from obelisco.workbench import execute, TASKS
from obelisco.web import LocalServer
from tools.build_analysis import MODULES, ASSETS, verify_archive

class SecurityAuditTests(unittest.TestCase):
    def test_history_rejects_invalid_before_insert(self):
        with tempfile.TemporaryDirectory() as d:
            h=History(Path(d)/"history.db")
            for change in ({"result":[]},{"schema":True},{"task":[]},
                           {"input_file_sha256":"a"*64},{"source":"x"*129}):
                report=execute("plan")
                report.update(change)
                with self.subTest(change=change), self.assertRaises(ValueError):
                    h.add(report)
            self.assertEqual(h.list(),[])

    def test_history_metadata_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"history.db"
            h=History(p)
            key=h.add(execute("plan"))
            with sqlite3.connect(p) as db:
                db.execute("UPDATE reports SET source='other' WHERE id=?", (key,))
            with self.assertRaises(ValueError):
                h.get(key)

    def test_history_oversize_and_blob(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"history.db"
            h=History(p)
            key=h.add(execute("plan"))
            for value in (b"{}", "x"*(MAX_REPORT+1)):
                with sqlite3.connect(p) as db:
                    db.execute("UPDATE reports SET payload=? WHERE id=?", (value,key))
                with self.assertRaises(ValueError):
                    h.get(key)

    def test_archive_exact_members(self):
        names={"__main__.py","obelisco/__main__.py"}
        names.update("obelisco/"+m+".py" for m in MODULES)
        names.update("obelisco/web_assets/"+m for m in ASSETS)
        names.update("obelisco/fixtures/"+v[1] for v in TASKS.values() if v[1])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"example.pyz"
            for extra in (None,"unexpected.txt","../escape.txt","obelisco/ENGINE.py"):
                with zipfile.ZipFile(p,"w") as z:
                    for name in names:
                        z.writestr(name,b"fixture")
                    if extra:
                        z.writestr(extra,b"unexpected")
                if extra:
                    with self.assertRaises(ValueError):
                        verify_archive(p)
                else:
                    verify_archive(p)

    def test_archive_duplicate_and_oversize(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"example.pyz"
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("a",b"x")
                with self.assertWarns(UserWarning):
                    z.writestr("a",b"y")
            with self.assertRaises(ValueError):
                verify_archive(p)

    @patch("obelisco.web.execute")
    def test_http_ambiguous_headers_and_cross_origin(self,execute_mock):
        with tempfile.TemporaryDirectory() as d, LocalServer(d,0) as server:
            thread=threading.Thread(target=server.serve_forever)
            thread.start()
            try:
                cases=[([("Sec-Fetch-Site","cross-site")],403),
                       ([("Sec-Fetch-Site","same-site")],403),
                       ([("Content-Type","application/json")],415),
                       ([("Content-Length","2")],400)]
                for extra,expected in cases:
                    conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
                    try:
                        conn.putrequest("POST","/api/run")
                        for k,v in [("Origin",server.origin),("X-Obelisco-Token",server.token),
                                    ("Content-Type","application/json"),("Content-Length","2"),*extra]:
                            conn.putheader(k,v)
                        conn.endheaders(b"{}")
                        response=conn.getresponse()
                        self.assertEqual(response.status,expected)
                        response.read()
                    finally:
                        conn.close()
                execute_mock.assert_not_called()
            finally:
                server.shutdown()
                thread.join()
