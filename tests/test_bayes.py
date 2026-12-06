import copy
import json
import math
import unittest
from pathlib import Path
from obelisco.bayes import (GaussianProcess, cholesky, expected_improvement,
                            probability_positive, optimize, _search, load_optimization)

FIXTURE = Path("experiments/bayes_synthetic.json")

class BayesianTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_cholesky(self):
        l = cholesky([[4, 2], [2, 3]])
        self.assertAlmostEqual(l[0][0], 2)
        self.assertAlmostEqual(l[1][0], 1)
        self.assertAlmostEqual(l[1][1], math.sqrt(2))

    def test_gp_interpolation_and_uncertainty(self):
        gp = GaussianProcess([0, 1], [1, -1], noise=.0001)
        mu, sd = gp.predict(0)
        self.assertAlmostEqual(mu, 1, places=5)
        self.assertLess(sd, .001)
        self.assertGreater(gp.predict(.5)[1], sd)

    def test_gp_validation(self):
        for x, y in [([0, 0], [1, 2]), ([0], [float("nan")]), ([], []), ([2], [1])]:
            with self.assertRaises(ValueError):
                GaussianProcess(x, y)

    def test_acquisition(self):
        self.assertAlmostEqual(expected_improvement(0, 1, 0, 0), 1/math.sqrt(2*math.pi))
        self.assertEqual(expected_improvement(0, 0, 1), 0)
        self.assertAlmostEqual(probability_positive(0, 1), .5)
        self.assertGreater(probability_positive(1, .2), .99)

    def test_budget_no_duplicate_oracle_calls(self):
        calls = []
        def oracle(t):
            calls.append(t)
            return {"threads": t, "objective_hj": 10-t, "eligible": t < 4}
        report = _search(range(1, 9), oracle, 5, 7, "bayes")
        self.assertEqual(len(calls), 5)
        self.assertEqual(len(set(calls)), 5)
        self.assertEqual(report["evaluations"], 5)
        self.assertEqual(report["best"]["threads"], 1)

    def test_no_feasible_incumbent(self):
        def oracle(t):
            return {"threads": t, "objective_hj": 10, "eligible": False}
        report = _search(range(1, 9), oracle, 5, 7, "bayes")
        self.assertIsNone(report["best"])
        self.assertEqual(report["history"][3]["reason"], "optimistic_feasibility")

    def test_reproducible_comparison(self):
        a = optimize(self.data, 6, 16, 5, 3)
        self.assertEqual(a, optimize(self.data, 6, 16, 5, 3))
        self.assertEqual(a["bayesian"]["evaluations"], 6)
        self.assertEqual(a["exhaustive"]["evaluations"], 16)
        self.assertEqual(a["unique_simulator_calls_in_comparison"], 16)
        self.assertIsNone(a["hardware_recommendation"])
        self.assertTrue(all(r["evaluations"] == 6 for r in a["random_runs"]))
        self.assertEqual(a["bayesian"]["history"][:3], a["random_runs"][0]["history"][:3])

    def test_regret_and_feasible_selection(self):
        a = optimize(self.data, 6, 16, 5, 2)
        optimum = a["exhaustive"]["best"]
        self.assertTrue(optimum["eligible"])
        for run in [a["bayesian"]] + a["random_runs"]:
            if run["best"]:
                self.assertTrue(run["best"]["eligible"])
                self.assertGreaterEqual(run["simple_regret_hj"], 0)

    def test_full_budget_matches_exhaustive(self):
        a = optimize(self.data, 16, 8, 2, 1)
        self.assertTrue(a["bayesian"]["found_optimum"])
        self.assertEqual(a["bayesian"]["simple_regret_hj"], 0)

    def test_all_infeasible(self):
        self.data["limits"]["max_wall_watts"] = 1
        a = optimize(self.data, 5, 8, 1, 2)
        self.assertIsNone(a["exhaustive"]["best"])
        self.assertIsNone(a["bayesian"]["best"])
        self.assertIsNone(a["bayesian"]["simple_regret_hj"])

    def test_validation(self):
        for budget, scenarios, repeats in [(2, 10, 1), (17, 10, 1), (6, 513, 1), (6, 10, 31)]:
            with self.assertRaises(ValueError):
                optimize(self.data, budget, scenarios, 1, repeats)
        bad = copy.deepcopy(self.data)
        bad["source"] = "measured"
        with self.assertRaises(ValueError):
            optimize(bad)

    def test_loader(self):
        self.assertEqual(load_optimization(FIXTURE, 5, 8, 1, 1), optimize(self.data, 5, 8, 1, 1))
