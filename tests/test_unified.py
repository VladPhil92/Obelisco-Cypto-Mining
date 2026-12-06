import copy
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from obelisco.unified import evaluate, load_unified
from obelisco.economics import estimate
from obelisco.workbench import execute, summary

FIXTURE=Path("experiments/unified_synthetic.json")

class UnifiedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.report=evaluate(cls.data)

    def test_repeatable(self):
        self.assertEqual(load_unified(FIXTURE),self.report)
        self.assertIsNone(self.report["hardware_recommendation"])
        self.assertFalse(self.report["operational_authorization"])

    def test_thread_policy(self):
        self.assertEqual(self.report["max_threads"],8)
        for row in self.report["profiles"]:
            if row["threads"]>8:
                self.assertFalse(row["eligible"])
                self.assertIn("thread_policy_exceeded",row["reasons"])

    def test_no_margin(self):
        data=copy.deepcopy(self.data)
        data["economics"]["price_cop"]=0
        self.assertIsNone(evaluate(data)["modeled_preference_threads"])

    def test_hardware_gate(self):
        data=copy.deepcopy(self.data)
        data["hardware"]["memory_gib"]=2
        r=evaluate(data)
        self.assertIn("hardware_screening_failed",r["blockers"])
        self.assertIsNone(r["modeled_preference_threads"])

    def test_predictive_gate(self):
        data=copy.deepcopy(self.data)
        data["predictive"]["sessions"][-1]["points"][-1]["temperature_c"]+=20
        r=evaluate(data)
        self.assertIn("predictive_validation_failed",r["blockers"])
        self.assertIsNone(r["modeled_preference_threads"])

    def test_positive_synthetic_case(self):
        data=copy.deepcopy(self.data)
        data["economics"]["price_cop"]=800000000
        with patch("obelisco.unified.predict",return_value={
            "fit":{"resistance_k_per_w":.72,"capacitance_j_per_k":200},
            "calibration":{"band_halfwidth_c":.5},"passes_exploratory_checks":True,
            "test_metrics":{"rmse_c":.1},"input_sha256":"fixture"}):
            r=evaluate(data)
        self.assertEqual(r["decision"],"synthetic_candidate")
        self.assertEqual(r["effective_temp_limit_c"],74.5)
        self.assertIsNotNone(r["bayesian_efficiency_comparison"])
        selected=next(p for p in r["profiles"] if p["threads"]==r["modeled_preference_threads"])
        self.assertTrue(selected["eligible"])
        self.assertTrue(0<=selected["score"]<=1.000000001)

    def test_invalid_weights(self):
        data=copy.deepcopy(self.data)
        data["policy"]["weights"]["margin"]=.9
        with self.assertRaises(ValueError):
            evaluate(data)

    def test_mixed_source(self):
        data=copy.deepcopy(self.data)
        data["predictive"]["source"]="measured"
        with self.assertRaises(ValueError):
            evaluate(data)

    def test_workbench(self):
        r=execute("unified",FIXTURE)
        self.assertEqual(r["result"],self.report)
        self.assertIn("Decisión sintética",summary(r))

    def test_numeric_overflow(self):
        with self.assertRaises(ValueError):
            estimate(1e300,1e300,24,1e300,1e301,1e300)

    def test_portfolio_ratio_overflow(self):
        from obelisco.portfolio import evaluate as portfolio
        data=json.loads(Path("experiments/multi_algorithm_synthetic.json").read_text())
        data["candidates"][0]["availability_fraction"]=1e-320
        data["candidates"][0]["other_cost_cop"]=1e15
        with self.assertRaises(ValueError):
            portfolio(data)
