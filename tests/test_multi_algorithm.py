import copy
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from obelisco.algorithms import catalog, compatibility, lookup
from obelisco.backends import select_backend, dispatch
from obelisco.portfolio import evaluate, load_portfolio
from obelisco.engine import run

FIXTURE = Path("experiments/multi_algorithm_synthetic.json")

class MultiAlgorithmTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_catalog(self):
        self.assertEqual(len(catalog()["algorithms"]), 4)
        self.assertEqual(lookup("randomx").coin, "XMR")

    def test_cpu_screening(self):
        self.assertEqual(compatibility("randomx", "cpu", 16, "Windows", "AMD64")["status"], "candidate")
        self.assertEqual(compatibility("randomx", "cpu", 2, "Linux", "x86_64")["status"], "incompatible")
        self.assertEqual(compatibility("randomx", "cpu", None, "Linux", "x86_64")["status"], "unknown")

    def test_gpu_uncertainty(self):
        self.assertEqual(compatibility("kawpow", "gpu", 8, "Windows", "AMD64", 6)["status"], "unknown")
        self.assertEqual(compatibility("kawpow", "gpu", 4, "Windows", "AMD64", 6)["status"], "incompatible")

    def test_device_mismatch(self):
        self.assertEqual(compatibility("sha256d", "cpu", 16, "Linux", "x86_64")["status"], "incompatible")

    def test_backend_default(self):
        self.assertEqual(select_backend({}).id, "xmrig")

    @patch("obelisco.engine.run")
    def test_dispatch_authorized(self, mock_run):
        mock_run.return_value = 0
        self.assertEqual(dispatch({}, 1, 30, confirm=True), 0)
        mock_run.assert_called_once_with({}, 1, 30, mining=False, confirm=True)

    @patch("obelisco.engine.run")
    def test_dispatch_refuses_unsupported(self, mock_run):
        for config in ({"algorithm": "kawpow"}, {"algorithm": "unknown"}, {"backend": "anything"}, {"device": "gpu"}):
            with self.assertRaises(ValueError):
                dispatch(config, 1, 30, confirm=True)
        with self.assertRaises(ValueError):
            dispatch({}, 1, 30, confirm=1)
        mock_run.assert_not_called()

    @patch("obelisco.engine.subprocess.Popen")
    def test_direct_engine_guard(self, popen):
        with self.assertRaises(ValueError):
            run({"algorithm": "sha256d"}, 1, 30, confirm=True)
        popen.assert_not_called()

    def test_economic_formula(self):
        r = evaluate(self.data)["reports"][0]
        c = self.data["candidates"][0]
        active = 12*30*.95
        self.assertAlmostEqual(r["wall_kwh"], 65*active/1000)
        coins = 5000/5e9 * active*3600/120*.6*.99*.98
        self.assertAlmostEqual(r["base"]["expected_coin_after_fees"], coins)
        self.assertAlmostEqual(r["base"]["revenue_cop"], coins*c["price_cop"])
        self.assertAlmostEqual(r["base"]["electricity_cop"], r["wall_kwh"]*900)

    def test_adverse_scenario(self):
        r = evaluate(self.data)["reports"][0]
        adverse = next(s for s in r["scenarios"] if s["id"] == "adverse")
        self.assertLess(adverse["net_after_declared_costs_cop"], r["base"]["net_after_declared_costs_cop"])
        self.assertIsNone(evaluate(self.data)["hardware_recommendation"])

    def test_no_positive_choice(self):
        self.assertIsNone(evaluate(self.data)["scenario_preference_id"])

    def test_positive_screening_only(self):
        self.data["candidates"][0]["price_cop"] *= 1000
        r = evaluate(self.data)
        self.assertEqual(r["scenario_preference_id"], "cpu-rx")
        self.assertFalse(r["operational_authorization"])

    def test_zero_availability(self):
        self.data["candidates"][0]["availability_fraction"] = 0
        r = evaluate(self.data)["reports"][0]
        self.assertEqual(r["wall_kwh"], 0)
        self.assertIsNone(r["base"]["net_cop_per_kwh"])

    def test_mismatched_coin(self):
        self.data["candidates"][0]["coin"] = "BTC"
        with self.assertRaises(ValueError):
            evaluate(self.data)

    def test_duplicate_and_nonfinite(self):
        data = copy.deepcopy(self.data)
        data["candidates"].append(data["candidates"][0])
        with self.assertRaises(ValueError):
            evaluate(data)
        self.data["candidates"][0]["wall_watts"] = float("nan")
        with self.assertRaises(ValueError):
            evaluate(self.data)

    def test_network_share_validation(self):
        self.data["candidates"][0]["network_hashrate_hs"] = 5000
        with self.assertRaises(ValueError):
            evaluate(self.data)

    def test_base_validation(self):
        self.data["scenarios"][0]["price_factor"] = 2
        with self.assertRaises(ValueError):
            evaluate(self.data)

    def test_loader(self):
        self.assertEqual(load_portfolio(FIXTURE), evaluate(self.data))
