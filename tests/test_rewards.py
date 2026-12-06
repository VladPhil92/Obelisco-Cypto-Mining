import copy
import json
import unittest
from pathlib import Path
from obelisco.rewards import reconcile, load_rewards, amount, xmr

class RewardTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(Path("experiments/rewards_synthetic.json").read_text())
    def test_exact_atomic(self):
        self.assertEqual(xmr(amount("1")),"0.000000000001")
    def test_latest_snapshot_not_sum(self):
        r=reconcile(self.data)
        self.assertEqual(r["latest_pending_by_pool"][0]["pending_xmr"],"0.002000000000")
    def test_status_totals_and_no_balance(self):
        r=reconcile(self.data)
        self.assertEqual(r["payment_totals_xmr_by_status"]["pool_reported"],"0.004000000000")
        self.assertEqual(r["payment_totals_xmr_by_status"]["wallet_observed_by_operator"],"0.005000000000")
        self.assertIsNone(r["wallet_balance_xmr"])
        self.assertFalse(r["verified_on_chain"])
        self.assertFalse(r["operational_authorization"])
    def test_duplicate_txid(self):
        self.data["payments"].append(copy.deepcopy(self.data["payments"][0]))
        with self.assertRaises(ValueError):
            reconcile(self.data)
    def test_invalid_amounts(self):
        for v in (1,1.2,"-1","1.5","01",True,"1e6"):
            with self.assertRaises(ValueError):
                amount(v)
    def test_reject_secrets_or_extra_fields(self):
        self.data["seed"]="not accepted"
        with self.assertRaises(ValueError):
            reconcile(self.data)
    def test_bad_timestamp(self):
        self.data["payments"][0]["observed_utc"]="2026-02-30T00:00:00Z"
        with self.assertRaises(ValueError):
            reconcile(self.data)
    def test_loader(self):
        self.assertEqual(load_rewards("experiments/rewards_synthetic.json"),reconcile(self.data))
