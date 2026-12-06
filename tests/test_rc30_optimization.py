import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from obelisco import bayes, predictive, unified
from obelisco.history import History, RECENT_INDEX
from obelisco.workspace_backup import read_history
from obelisco.workbench import execute
from quality.optimization_benchmark import reference_fit, reference_surrogates, baseline, fixture


class OptimizationTests(unittest.TestCase):
    def test_predictive_fit_exact_and_fewer_exp_calls(self):
        train=predictive.parse(fixture("predictive_synthetic.json"))["train"]
        with patch.object(predictive.math,"expm1",wraps=predictive.math.expm1) as old:
            expected=reference_fit(train)
        with patch.object(predictive.math,"expm1",wraps=predictive.math.expm1) as new:
            actual=predictive.fit(train)
        self.assertEqual(expected,actual)
        self.assertEqual(old.call_count,13*new.call_count)
        self.assertEqual(actual["objective_evaluations"],676)

    def test_surrogates_exact_and_factor_reused(self):
        args=([0,.3,.7,1],[1,2,3,4],[-1,1,-1,1],[.1,.2,.9])
        expected=reference_surrogates(*args)
        with patch.object(bayes,"cholesky",wraps=bayes.cholesky) as calls:
            actual=bayes._surrogate_predictions(*args)
        self.assertEqual(actual,expected)
        self.assertEqual(calls.call_count,1)

    def test_complete_reports_identical(self):
        for fn,name in ((predictive.evaluate,"predictive_synthetic.json"),
                        (bayes.optimize,"bayes_synthetic.json"),
                        (unified.evaluate,"unified_synthetic.json")):
            data=fixture(name)
            self.assertEqual(fn(data),baseline(fn,data))

    def test_indexed_workspace_and_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            h=History(root/"results"/"history.sqlite3")
            ids=[h.add(execute("plan")) for _ in range(3)]
            with h.connection() as db:
                plan=db.execute("EXPLAIN QUERY PLAN SELECT id,created,task,source,digest FROM reports ORDER BY created DESC,id DESC LIMIT 10").fetchall()
                self.assertTrue(any(RECENT_INDEX in row[3] for row in plan))
                db.execute("UPDATE reports SET created='2026-01-01T00:00:00+00:00'")
            self.assertEqual([r["id"] for r in h.list()],sorted(ids,reverse=True))
            self.assertEqual(len(read_history(root)),3)
            with h.connection() as db:
                db.execute("DROP INDEX reports_recent_idx")
                db.execute("CREATE INDEX reports_recent_idx ON reports(task)")
            with self.assertRaises(ValueError):
                read_history(root)

    def test_legacy_workspace_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/"results"/"history.sqlite3"
            path.parent.mkdir()
            with sqlite3.connect(path) as db:
                db.execute("CREATE TABLE reports (id TEXT PRIMARY KEY, created TEXT NOT NULL, task TEXT NOT NULL, source TEXT NOT NULL, digest TEXT NOT NULL, payload TEXT NOT NULL)")
                db.execute("PRAGMA user_version=1")
            db.close()
            h=History(path)
            key=h.add(execute("plan"))
            with h.connection() as db:
                self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE name=?",(RECENT_INDEX,)).fetchone())
            self.assertEqual(h.get(key)["task"],"plan")
            self.assertEqual(len(read_history(root)),1)
