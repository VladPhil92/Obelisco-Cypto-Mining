import unittest
from unittest.mock import patch
import psutil
from quality.performance import distribution, profile_task, profile_backend, run_suite

class PerformanceTests(unittest.TestCase):
    def test_distribution(self):
        self.assertEqual(distribution([3,1,2])["median"],2)
        self.assertEqual(distribution([3,1,2])["samples"],[3,1,2])
        with self.assertRaises(ValueError):
            distribution([])

    @patch("obelisco.engine.subprocess.Popen")
    def test_task_metrics(self,popen):
        result=profile_task("algorithms",2,psutil.Process())
        self.assertTrue(result["deterministic"])
        self.assertEqual(len(result["wall_ms"]["samples"]),2)
        self.assertGreater(result["report_bytes"],0)
        self.assertGreaterEqual(result["python_traced_peak_bytes"],0)
        popen.assert_not_called()

    def test_backend_metrics(self):
        result=profile_backend(psutil.Process(),idle_seconds=1,requests=2)
        self.assertGreaterEqual(result["idle_cpu_percent_one_core"],0)
        self.assertEqual(len(result["status_latency_ms"]["samples"]),2)
        self.assertGreater(result["status_response_bytes"],0)

    def test_bounds(self):
        for task in ("mine","benchmark","arbitrary"):
            with self.assertRaises(ValueError):
                profile_task(task,1,psutil.Process())
        for repeats in (0,6,True):
            with self.assertRaises(ValueError):
                run_suite(repeats)
        with self.assertRaises(ValueError):
            run_suite(tasks=["plan","plan"])

    @patch("obelisco.engine.subprocess.Popen")
    def test_suite_no_mining(self,popen):
        report=run_suite(1,["plan","rewards"])
        self.assertFalse(report["operational_authorization"])
        self.assertFalse(report["mining_executed"])
        self.assertFalse(report["wall_energy_measured"])
        self.assertTrue(report["static_asset_budget_pass"])
        popen.assert_not_called()
