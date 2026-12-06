import copy
import json
import unittest
from pathlib import Path
from obelisco.rewards import load_rewards
from obelisco.reward_batches import reconcile_batches
from obelisco.workbench import execute, summary

FIXTURE = Path("experiments/reward_batches_synthetic.json")

class RewardBatchTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_deduplicate_and_upgrade(self):
        r = reconcile_batches(self.data)
        self.assertEqual(r["duplicate_payment_observations"], 1)
        self.assertEqual(r["duplicate_snapshot_observations"], 1)
        self.assertEqual(r["unique_payment_count"], 2)
        self.assertEqual(r["latest_pending_by_pool"][0]["pending_xmr"], "0.002000000000")
        self.assertEqual(r["payment_totals_xmr_by_status"]["wallet_observed_by_operator"], "0.005000000000")
        self.assertEqual(r["payment_totals_xmr_by_status"]["pool_reported"], "0.004000000000")
        self.assertIsNone(r["wallet_balance_xmr"])
        self.assertFalse(r["verified_on_chain"])

    def test_order_independent_amounts(self):
        r = reconcile_batches(self.data)
        self.data["batches"].reverse()
        other = reconcile_batches(self.data)
        for key in ("payments", "latest_pending_by_pool", "payment_totals_xmr_by_status"):
            self.assertEqual(r[key], other[key])

    def test_no_downgrade(self):
        p = self.data["batches"][0]["data"]["payments"][0]
        p["observed_utc"] = "2026-01-03T00:00:00Z"
        r = reconcile_batches(self.data)
        self.assertEqual(r["payment_totals_xmr_by_status"]["wallet_observed_by_operator"], "0.005000000000")

    def test_conflicting_tx_amount(self):
        self.data["batches"][0]["data"]["payments"][0]["amount_atomic"] = "1"
        with self.assertRaisesRegex(ValueError, "Conflicto"):
            reconcile_batches(self.data)

    def test_conflicting_snapshot(self):
        self.data["batches"][0]["data"]["pool_snapshots"][0]["pending_atomic"] = "1"
        with self.assertRaisesRegex(ValueError, "Conflicto"):
            reconcile_batches(self.data)

    def test_mixed_source(self):
        self.data["batches"][0]["data"]["source"] = "operator_imported"
        with self.assertRaises(ValueError):
            reconcile_batches(self.data)

    def test_duplicate_batch(self):
        self.data["batches"].append(copy.deepcopy(self.data["batches"][0]))
        with self.assertRaises(ValueError):
            reconcile_batches(self.data)

    def test_exact_valuation(self):
        v = reconcile_batches(self.data)["valuation"]
        self.assertEqual(v["historical_payments_marked_to_declared_price_cop"]["wallet_observed_by_operator"],"4000.00")
        self.assertEqual(v["historical_payments_marked_to_declared_price_cop"]["pool_reported"],"3200.00")
        self.assertIsNone(v["realized_profit_cop"])
        self.assertFalse(v["live_quote_verified"])

    def test_invalid_valuation(self):
        for value in (0, 1.5, "-1", "1e8", "0"):
            self.data["valuation"]["cop_per_xmr"] = value
            with self.assertRaises(ValueError):
                reconcile_batches(self.data)

    def test_optional_valuation(self):
        self.data["valuation"] = None
        self.assertIsNone(reconcile_batches(self.data)["valuation"])

    def test_no_private_fields(self):
        self.data["wallet_seed"] = "never accepted"
        with self.assertRaises(ValueError):
            reconcile_batches(self.data)

    def test_legacy_compatible(self):
        self.assertEqual(load_rewards("experiments/rewards_synthetic.json")["schema"],1)

    def test_shared_workbench(self):
        report=execute("rewards", FIXTURE)
        self.assertEqual(report["source"],"synthetic")
        self.assertFalse(report["operational_authorization"])
        self.assertIn("desconocido",summary(report))
        self.assertIn("0.005000000000 XMR",summary(report))
        self.assertEqual(report["result"],load_rewards(FIXTURE))
