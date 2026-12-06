import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from obelisco import pool_import, pool_live, treasury
from obelisco.analysis_cli import main
VECTOR = "4AdUndXHHZ6cfufTMvppY6JwXNouMBzSkbLYfpAV5Usx3skxNgYeYTRj5UzqtReoS44qo9mtmXCqY45DJ852K5Jv2684Rge"


class PoolImportTests(unittest.TestCase):
    def test_example(self):
        r = pool_import.load()
        self.assertEqual(r["pool_pending_xmr"], "0.000250000000")
        self.assertEqual(r["first_page_paid_xmr"], "0.000500000000")
        self.assertEqual(r["pool_cumulative_paid_reported_xmr"], "0.000500000000")
        self.assertTrue(r["snapshot_consistency_check"])
        self.assertIsNone(r["wallet_balance_xmr"])
        self.assertFalse(r["history_complete_verified"])
        self.assertFalse(r["verified_on_chain"])
        self.assertFalse(r["operational_authorization"])

    def test_false_is_unknown_not_zero(self):
        d = pool_import.example()
        d["stats"]["hash"] = False
        d["stats"]["validShares"] = False
        self.assertIsNone(pool_import.analyze(d)["hashrate_reported_hs"])
        self.assertIsNone(pool_import.analyze(d)["valid_shares_reported"])
        d["stats"]["amtDue"] = False
        with self.assertRaises(ValueError):
            pool_import.analyze(d)

    def test_exact_atomic_reject_imprecise_number(self):
        self.assertEqual(pool_import.atomic("9007199254740992"), 9007199254740992)
        for value in (9007199254740992, True, 1.0, "-1", "1e4"):
            with self.assertRaises(ValueError):
                pool_import.atomic(value)

    def test_duplicates_and_future_payment_rejected(self):
        d = pool_import.example()
        d["payments"] *= 2
        with self.assertRaises(ValueError):
            pool_import.analyze(d)
        d = pool_import.example()
        d["payments"][0]["ts"] += 999999
        with self.assertRaises(ValueError):
            pool_import.analyze(d)

    def test_partial_page_does_not_claim_full_history(self):
        d = pool_import.example()
        d["stats"]["txnCount"] = 40
        r = pool_import.analyze(d)
        self.assertFalse(r["history_complete_verified"])
        self.assertEqual(r["reported_payment_count"], 40)
        d["stats"]["amtPaid"] = "1"
        self.assertFalse(pool_import.analyze(d)["snapshot_consistency_check"])

    def test_policy_no_account_threshold(self):
        r = pool_import.load()
        self.assertEqual(r["policy_report"]["pool_minimum_wallet_payout_xmr"], "0.003000000000")
        self.assertIsNone(r["policy_report"]["account_threshold_xmr"])

    def test_import_cannot_impersonate_live_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"pool.local.json"
            d = dict(pool_import.example(), source="provider_response", wallet_fingerprint="a"*64)
            path.write_text(json.dumps(d), encoding="utf-8")
            with self.assertRaises(ValueError):
                pool_import.load(path)

    def test_cli_example_is_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)/"absent"
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["--workspace", str(workspace), "pool-report", "--example"]), 0)
            self.assertFalse(workspace.exists())
            self.assertFalse(json.loads(out.getvalue())["funds_moved"])

    def test_live_requires_consent_before_file_or_network(self):
        with patch("obelisco.pool_live._get") as get:
            with self.assertRaises(ValueError):
                pool_live.fetch("missing.json")
            get.assert_not_called()

    def test_live_fixed_routes_and_no_address_in_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"treasury.local.json"
            path.write_text(json.dumps(dict(treasury.example(), source="operator_declared",
                                            payout_address=VECTOR)), encoding="utf-8")
            d = pool_import.example()
            with patch("obelisco.pool_live._get", side_effect=[d["stats"], d["payments"], d["policy"]]) as get:
                result = pool_live.fetch(path, confirm=True)
            self.assertEqual([c.args[0] for c in get.call_args_list],
                             ["/miner/"+VECTOR+"/stats", "/miner/"+VECTOR+"/payments?limit=15&page=0", "/config"])
            self.assertNotIn(VECTOR, json.dumps(result))
            self.assertEqual(result["source"], "provider_response")
            self.assertFalse(result["verified_on_chain"])

    def test_http_redirect_is_not_followed(self):
        with patch("obelisco.pool_live.http.client.HTTPSConnection") as conn:
            response = conn.return_value.getresponse.return_value
            response.status = 302
            with self.assertRaises(ValueError):
                pool_live._get("/config")
            conn.return_value.request.assert_called_once()
            conn.return_value.close.assert_called_once()
