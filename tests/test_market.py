import copy
import json
import unittest
from pathlib import Path
from obelisco.market import evaluate
from obelisco.workbench import execute

class MarketTests(unittest.TestCase):
    def setUp(self):
        self.path=Path("experiments/market_synthetic.json")
        self.data=json.loads(self.path.read_text())

    def test_descriptive_and_nonoperational(self):
        r=execute("market",self.path)
        self.assertEqual(r["source"],"synthetic")
        self.assertAlmostEqual(r["result"]["period_change_pct"],2.5)
        self.assertAlmostEqual(r["result"]["max_drawdown_pct"],0.625)
        self.assertIsNone(r["result"]["trading_signal"])
        self.assertFalse(r["result"]["verified_on_chain"])
        self.assertFalse(r["operational_authorization"])

    def test_reject_gaps_and_reversal(self):
        for rows in (self.data["daily"][::2],list(reversed(self.data["daily"]))):
            d=copy.deepcopy(self.data)
            d["daily"]=rows
            with self.assertRaises(ValueError):
                evaluate(d)

    def test_reject_invalid_amount(self):
        for v in (0,True,float("inf"),"800000"):
            d=copy.deepcopy(self.data)
            d["daily"][0]["close"]=v
            with self.assertRaises(ValueError):
                evaluate(d)

    def test_optional_network_and_short_series(self):
        self.data["daily"]=self.data["daily"][:2]
        self.data["network"]=None
        r=evaluate(self.data)
        self.assertIsNone(r["network"])
        self.assertIsNone(r["daily_log_volatility_pct"])

    def test_network_date_mismatch(self):
        self.data["network"]["date_utc"]="2025-01-01"
        with self.assertRaises(ValueError):
            evaluate(self.data)
