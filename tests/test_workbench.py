import copy
import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from obelisco.workbench import execute, summary, report_json, TASKS
from obelisco.history import History

class WorkbenchTests(unittest.TestCase):
    def test_catalog(self):
        r = execute("algorithms")
        self.assertEqual(len(r["result"]["algorithms"]), 4)
        self.assertFalse(r["operational_authorization"])
        self.assertIn("XMR", summary(r))

    def test_plan(self):
        r = execute("plan")
        self.assertEqual(r["source"], "experimental_plan")
        self.assertEqual(r["result"]["blocks"], 6)

    @patch("obelisco.engine.subprocess.Popen")
    def test_all_offline_modules(self, popen):
        for task, (_, fixture) in TASKS.items():
            if fixture is not None:
                r = execute(task, Path("experiments")/fixture)
                self.assertEqual(r["source"], "synthetic")
                self.assertFalse(r["operational_authorization"])
                self.assertTrue(summary(r))
                self.assertEqual(json.loads(report_json(r)), r)
        popen.assert_not_called()

    def test_input_digest(self):
        path = Path("experiments/twin_synthetic.json")
        self.assertEqual(execute("twin",path)["input_file_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())

    def test_refuse_execution_tasks(self):
        for name in ("mine","benchmark","shell","unknown"):
            with self.assertRaises(ValueError):
                execute(name)

    def test_missing_file(self):
        with self.assertRaises(ValueError):
            execute("twin")
        with self.assertRaises(ValueError):
            execute("algorithms","a.json")

    def test_file_bound(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"big.json"
            p.write_bytes(b"x"*2000001)
            with self.assertRaises(ValueError):
                execute("twin",p)

    def test_history_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"history.db"
            h = History(path)
            report = execute("algorithms")
            key = h.add(report)
            self.assertEqual(History(path).get(key), report)
            self.assertEqual(h.list()[0]["id"], key)

    def test_history_refuses_authorization(self):
        with tempfile.TemporaryDirectory() as d:
            h = History(Path(d)/"history.db")
            r = execute("plan")
            r["operational_authorization"] = True
            with self.assertRaises(ValueError):
                h.add(r)

    def test_history_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"history.db"
            h = History(path)
            key = h.add(execute("plan"))
            with sqlite3.connect(path) as db:
                db.execute("UPDATE reports SET payload='{}'")
            with self.assertRaises(ValueError):
                h.get(key)

    def test_history_version(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"history.db"
            with sqlite3.connect(p) as db:
                db.execute("PRAGMA user_version=99")
            with self.assertRaises(ValueError):
                History(p)

    def test_history_query_bounds(self):
        with tempfile.TemporaryDirectory() as d:
            h = History(Path(d)/"history.db")
            with self.assertRaises(ValueError):
                h.list(501)
            with self.assertRaises(ValueError):
                h.get("not-found")
