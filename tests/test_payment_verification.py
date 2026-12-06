import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from obelisco import payment_verification as verify
from obelisco import pool_import
from obelisco.analysis_cli import main


class PaymentVerificationTests(unittest.TestCase):
    def test_example_is_observation_not_chain_verification(self):
        r = verify.load()
        self.assertEqual(r["eligible_observed_xmr"], "0.000500000000")
        self.assertEqual(r["counts_by_status"]["wallet_observed_eligible"], 1)
        self.assertEqual(r["reward_report"]["payment_totals_xmr_by_status"]["wallet_observed_by_operator"],
                         "0.000500000000")
        for field in ("verified_on_chain", "wallet_ownership_verified", "wallet_sync_verified",
                      "history_complete_verified", "realized_profit_verified", "funds_moved",
                      "operational_authorization"):
            self.assertFalse(r[field])
        self.assertIsNone(r["wallet_balance_xmr"])

    def test_missing_wallet_record_does_not_prove_nonpayment(self):
        d = verify.example()
        d["wallet_observation"]["transfers"] = []
        r = verify.analyze(d)
        self.assertEqual(r["counts_by_status"]["wallet_not_observed"], 1)
        self.assertEqual(r["eligible_observed_xmr"], "0.000000000000")
        self.assertEqual(r["reward_report"]["payment_totals_xmr_by_status"]["pool_reported"],
                         "0.000500000000")

    def test_blocking_classifications(self):
        for patch, expected in (({"amount":"1"}, "amount_conflict"),
                                ({"double_spend_seen":True}, "double_spend_reported"),
                                ({"confirmations":9}, "insufficient_confirmations"),
                                ({"locked":True}, "locked_reported")):
            with self.subTest(expected=expected):
                d = verify.example()
                d["wallet_observation"]["transfers"][0].update(patch)
                r = verify.analyze(d)
                self.assertEqual(r["counts_by_status"][expected], 1)
                self.assertEqual(r["eligible_observed_xmr"], "0.000000000000")
                self.assertFalse(r["verified_on_chain"])

    def test_unrelated_wallet_transaction_excluded(self):
        d = verify.example()
        d["wallet_observation"]["transfers"].append(dict(d["wallet_observation"]["transfers"][0], txid="b"*64))
        r = verify.analyze(d)
        self.assertEqual(r["wallet_only_count"], 1)
        self.assertEqual(r["eligible_observed_xmr"], "0.000500000000")
        self.assertNotIn("b"*64, json.dumps(r))

    def test_mismatched_scope_fingerprint_and_time_rejected(self):
        for change in ({"wallet_scope":"other"}, {"wallet_fingerprint":"a"*64},
                       {"observed_utc":"2026-01-01T00:00:00Z"}):
            d = verify.example()
            d["wallet_observation"].update(change)
            with self.assertRaises(ValueError):
                verify.analyze(d)

    def test_imported_evidence_remains_unverified(self):
        d = verify.example()
        d["source"] = d["pool_capture"]["source"] = "operator_imported"
        d["pool_capture"]["wallet_fingerprint"] = d["wallet_observation"]["wallet_fingerprint"] = "b"*64
        r = verify.analyze(d)
        self.assertEqual(r["source"], "operator_imported")
        self.assertFalse(r["verified_on_chain"])
        d["pool_capture"]["source"] = "synthetic"
        with self.assertRaises(ValueError):
            verify.analyze(d)

    def test_inconsistent_pool_blocks_eligible_total_and_reconciliation(self):
        d = verify.example()
        d["pool_capture"]["stats"]["amtPaid"] = "1"
        r = verify.analyze(d)
        self.assertFalse(r["pool_snapshot_consistency_check"])
        self.assertIsNone(r["eligible_observed_xmr"])
        self.assertIsNone(r["reward_report"])

    def test_reject_duplicates_bad_types_and_secret_fields(self):
        d = verify.example()
        d["wallet_observation"]["transfers"] *= 2
        with self.assertRaises(ValueError):
            verify.analyze(d)
        for change in ({"type":"out"}, {"amount":True}, {"confirmations":True},
                       {"locked":0}, {"double_spend_seen":None}, {"tx_key":"secret"}):
            d = verify.example()
            d["wallet_observation"]["transfers"][0].update(change)
            with self.assertRaises(ValueError):
                verify.analyze(d)
        for threshold in (False, 0, 1001):
            with self.assertRaises(ValueError):
                verify.analyze(dict(verify.example(), minimum_confirmations=threshold))

    def test_provider_capture_projection_roundtrip(self):
        d = pool_import.example()
        d["stats"]["unrelated"] = "not included"
        d["payments"][0]["extra"] = "not included"
        report = pool_import.analyze(d)
        capture = report["evidence_capture"]
        self.assertNotIn("not included", json.dumps(capture))
        self.assertEqual(pool_import.analyze(capture)["first_page_paid_xmr"], report["first_page_paid_xmr"])
        d["source"], d["wallet_fingerprint"] = "provider_response", "a"*64
        self.assertEqual(pool_import.analyze(d)["evidence_capture"]["source"], "operator_imported")

    def test_cli_and_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)/"absent"
            path = Path(tmp)/"payment.local.json"
            path.write_text(json.dumps(verify.example()), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["--workspace", str(workspace), "payment-review", "--input", str(path)]), 0)
            result = json.loads(out.getvalue())
            self.assertEqual(len(result["input_sha256"]), 64)
            self.assertFalse(workspace.exists())
            with self.assertRaises(SystemExit):
                main(["payment-review"])
