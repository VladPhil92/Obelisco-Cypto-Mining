import csv
import tempfile
import unittest
from pathlib import Path
from obelisco.research import plan, analyze

FIXTURE = Path("experiments/paired_synthetic.csv")

class ResearchTests(unittest.TestCase):
    def variant(self, modify):
        with FIXTURE.open(newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream)
            rows = list(reader)
            fields = reader.fieldnames
        result = modify(rows)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trial.csv"
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                writer.writerows(result)
            return analyze(path)

    def test_plan_reproducible_and_balanced(self):
        a = plan(8)
        self.assertEqual(a, plan(8))
        self.assertEqual(a["profiles"], [1, 2, 4, 8])
        self.assertEqual(len(a["trials"]), 24)
        for block in range(1, 7):
            self.assertEqual(sorted(t["threads"] for t in a["trials"] if t["block"] == block), a["profiles"])

    def test_synthetic_selects_two_but_no_hardware_recommendation(self):
        result = analyze(FIXTURE)
        self.assertEqual(result["selected_threads"], 2)
        self.assertIsNone(result["hardware_recommendation"])
        self.assertTrue(result["baseline_valid"])

    def test_energy_cost_formula(self):
        result = analyze(FIXTURE)
        row = next(r for r in result["profiles"] if r["threads"] == 2)
        self.assertAlmostEqual(row["electricity_cop_per_million_hashes"],
                               900 * 1e6 / (3.6e6 * row["median_hashes_per_joule"]))

    def test_missing_pair(self):
        result = self.variant(lambda rows: [r for r in rows if not (r["block"] == "1" and r["threads"] == "2")])
        row = next(r for r in result["profiles"] if r["threads"] == 2)
        self.assertFalse(row["eligible"])
        self.assertIn("incomplete_blocks", row["reasons"])

    def test_failure_disqualifies_profile(self):
        def change(rows):
            rows[1]["status"] = "safety_stop"
            return rows
        result = self.variant(change)
        self.assertNotEqual(result["selected_threads"], 2)

    def test_failed_baseline_no_selection(self):
        def change(rows):
            rows[0]["status"] = "failed"
            return rows
        self.assertIsNone(self.variant(change)["selected_threads"])

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            self.variant(lambda rows: rows + [rows[0]])

    def test_mixed_provenance_rejected(self):
        def change(rows):
            rows[0]["source"] = "measured"
            return rows
        with self.assertRaises(ValueError):
            self.variant(change)

    def test_nan_rejected(self):
        def change(rows):
            rows[0]["wall_joules"] = "nan"
            return rows
        with self.assertRaises(ValueError):
            self.variant(change)

    def test_mismatched_windows(self):
        def change(rows):
            rows[1]["seconds"] = "200"
            return rows
        result = self.variant(change)
        self.assertFalse(next(r for r in result["profiles"] if r["threads"] == 2)["eligible"])

    def test_temperature_rejected(self):
        def change(rows):
            rows[1]["peak_temp_c"] = "75"
            return rows
        self.assertFalse(next(r for r in self.variant(change)["profiles"] if r["threads"] == 2)["eligible"])

    def test_power_rejected(self):
        def change(rows):
            rows[1]["wall_joules"] = "18000"
            return rows
        self.assertFalse(next(r for r in self.variant(change)["profiles"] if r["threads"] == 2)["eligible"])
