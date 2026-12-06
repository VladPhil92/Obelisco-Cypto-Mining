import copy
import json
import math
import unittest
from pathlib import Path
from obelisco.predictive import parse, rollout, fit, session_band, energy_summary, evaluate, load_evaluation

FIXTURE = Path("experiments/predictive_synthetic.json")

class PredictiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.report = evaluate(cls.data)

    def test_fit_known_synthetic_parameters(self):
        f = self.report["fit"]
        self.assertAlmostEqual(f["resistance_k_per_w"], .72, delta=.03)
        self.assertAlmostEqual(f["tau_s"], 145, delta=10)
        self.assertFalse(f["at_search_boundary"])

    def test_split_and_provenance(self):
        self.assertEqual(self.report["split_counts"], {"train": 3, "calibration": 5, "test": 3})
        self.assertEqual(self.report["source"], "synthetic")
        self.assertIsNone(self.report["hardware_recommendation"])
        self.assertFalse(self.report["operational_authorization"])

    def test_beats_persistence_on_fixture(self):
        self.assertLess(self.report["test_metrics"]["rmse_c"], .5)
        self.assertLess(self.report["test_metrics"]["rmse_c"], self.report["persistence_metrics"]["rmse_c"])

    def test_test_labels_do_not_change_fit_or_band(self):
        changed = copy.deepcopy(self.data)
        changed["sessions"][-1]["points"][-1]["temperature_c"] += 10
        report = evaluate(changed)
        self.assertEqual(report["fit"], self.report["fit"])
        self.assertEqual(report["calibration"], self.report["calibration"])
        self.assertIn(480, report["test_sessions"][-1]["anomaly_times_s"])

    def test_rollout_not_teacher_forced(self):
        points = copy.deepcopy(self.data["sessions"][0]["points"])
        reference = rollout(points, .72, 145)
        points[4]["temperature_c"] = 110
        self.assertEqual(rollout(points, .72, 145), reference)

    def test_conformal_rank_and_insufficient_calibration(self):
        groups = parse(self.data)
        band, scores, rank = session_band(groups["calibration"], .72, 145, .2)
        self.assertEqual(rank, 5)
        self.assertEqual(band, max(scores))
        self.assertIsNone(session_band(groups["calibration"], .72, 145, .05)[0])

    def test_no_band_no_authorization(self):
        r = evaluate(self.data, alpha=.05)
        self.assertIsNone(r["empirical_test_session_coverage"])
        self.assertFalse(r["passes_exploratory_checks"])
        self.assertIn("insufficient_calibration_for_requested_coverage", r["rejection_reasons"])

    def test_energy_integration(self):
        points = [{"elapsed_s": 0, "wall_w": 50, "hashrate_hs": 1000},
                  {"elapsed_s": 10, "wall_w": 60, "hashrate_hs": 2000},
                  {"elapsed_s": 20, "wall_w": 999, "hashrate_hs": 999}]
        result = energy_summary(points, 900)
        self.assertEqual(result["integrated_wall_joules"], 1100)
        self.assertEqual(result["integrated_hashrate_estimate"], 30000)

    def test_duplicate_sessions_rejected(self):
        data = copy.deepcopy(self.data)
        data["sessions"][-1]["points"] = data["sessions"][0]["points"]
        with self.assertRaises(ValueError):
            parse(data)

    def test_timestamp_gap_rejected(self):
        data = copy.deepcopy(self.data)
        data["sessions"][0]["points"][1]["elapsed_s"] = 0
        with self.assertRaises(ValueError):
            parse(data)

    def test_unphysical_heat_rejected(self):
        data = copy.deepcopy(self.data)
        data["sessions"][0]["points"][0]["cpu_heat_w"] = 999
        with self.assertRaises(ValueError):
            parse(data)

    def test_no_excitation_rejected(self):
        data = copy.deepcopy(self.data)
        for session in data["sessions"][:3]:
            for p in session["points"]:
                p["cpu_heat_w"] = 8
        with self.assertRaises(ValueError):
            parse(data)

    def test_nonfinite_rejected(self):
        data = copy.deepcopy(self.data)
        data["sessions"][0]["points"][0]["temperature_c"] = float("nan")
        with self.assertRaises(ValueError):
            parse(data)

    def test_loader_reproducible(self):
        self.assertEqual(load_evaluation(FIXTURE), self.report)
