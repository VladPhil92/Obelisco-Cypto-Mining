import copy
import json
import math
import unittest
from pathlib import Path
from obelisco.twin import Environment, Limits, Profile, temperature, thermal_crossing, simulate, study, load_study

FIXTURE = Path("experiments/twin_synthetic.json")

class TwinTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(FIXTURE.read_text())

    def test_rc_initial_and_equilibrium(self):
        self.assertEqual(temperature(30, 25, 1, 100, 50, 0), 30)
        self.assertAlmostEqual(temperature(30, 25, 1, 100, 50, 10000), 75)
        self.assertAlmostEqual(temperature(30, 25, 1, 100, 50, 100), 75-45/math.e)

    def test_crossing_exact(self):
        e = Environment(25, 30, 1, 100)
        t = thermal_crossing(e, 70, 75)
        self.assertAlmostEqual(temperature(30, 25, 1, 100, 70, t), 75)
        self.assertIsNone(thermal_crossing(e, 50, 75))

    def test_energy_conservation(self):
        result = simulate(Profile(1, 1000, 50, 20), Environment(25, 30, 1, 100),
                          Limits(75, 100, 600), 900, 60)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["wall_joules"], 30000)
        self.assertEqual(result["modeled_hashes"], 600000)
        self.assertEqual(result["hashes_per_joule"], 20)
        self.assertAlmostEqual(result["cop_per_million_hashes"], 12.5)
        self.assertEqual(result["trace"][-1]["elapsed_s"], 600)

    def test_thermal_stop_exact_trace(self):
        result = simulate(Profile(2, 1000, 100, 70), Environment(25, 30, 1, 100),
                          Limits(75, 150, 600), 900, 60)
        self.assertEqual(result["status"], "thermal_limit")
        self.assertAlmostEqual(result["peak_temp_c"], 75)
        self.assertLess(result["duration_s"], 600)
        self.assertAlmostEqual(result["trace"][-1]["elapsed_s"], result["duration_s"])

    def test_power_stop_zero(self):
        r = simulate(Profile(1, 100, 100, 20), Environment(25, 30, 1, 100), Limits(75, 100, 60), 900)
        self.assertEqual(r["status"], "power_limit")
        self.assertEqual(r["wall_joules"], 0)
        self.assertIsNone(r["hashes_per_joule"])

    def test_hot_initial(self):
        r = simulate(Profile(1, 100, 50, 20), Environment(25, 80, 1, 100), Limits(75, 100, 60), 900)
        self.assertEqual(r["status"], "initial_temperature")

    def test_cooling_peak_is_initial(self):
        r = simulate(Profile(1, 100, 50, 10), Environment(25, 65, 1, 100), Limits(75, 100, 600), 900)
        self.assertEqual(r["peak_temp_c"], 65)
        self.assertLess(r["end_temp_c"], 65)

    def test_reproducibility_and_no_hardware_recommendation(self):
        a = study(self.data, 64, 5)
        self.assertEqual(a, study(self.data, 64, 5))
        self.assertIsNone(a["hardware_recommendation"])
        self.assertEqual(a["modeled_best_efficiency_threads"], 2)
        self.assertEqual(a["pareto_threads"], [2])
        self.assertFalse(a["profiles"][2]["scenario_eligible"])

    def test_zero_uncertainty(self):
        self.data["sensitivity"] = dict.fromkeys(self.data["sensitivity"], 0)
        a = study(self.data, 10)
        self.assertTrue(all(r["modeled_stop_fraction"] == 0 for r in a["profiles"]))

    def test_invalid_parameters(self):
        for key, value in [("resistance_k_per_w", 0), ("capacitance_j_per_k", float("nan")), ("initial_c", True)]:
            bad = copy.deepcopy(self.data)
            bad["environment"][key] = value
            with self.assertRaises(ValueError):
                study(bad)

    def test_impossible_heat(self):
        self.data["profiles"][0]["cpu_heat_watts"] = 41
        with self.assertRaises(ValueError):
            study(self.data)

    def test_duplicate_profiles(self):
        self.data["profiles"].append(self.data["profiles"][0])
        with self.assertRaises(ValueError):
            study(self.data)

    def test_reject_real_label(self):
        self.data["source"] = "measured"
        with self.assertRaises(ValueError):
            study(self.data)

    def test_bounds(self):
        with self.assertRaises(ValueError):
            study(self.data, 2001)
        with self.assertRaises(ValueError):
            study(self.data, trace_step=0)
        self.data["limits"]["seconds"] = 86400
        with self.assertRaises(ValueError):
            study(self.data, trace_step=1)

    def test_file_loader(self):
        self.assertEqual(load_study(FIXTURE, 10), study(self.data, 10))
