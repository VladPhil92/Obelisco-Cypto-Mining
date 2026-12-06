import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from obelisco import treasury, cost_study
from obelisco.analysis_cli import main

# Public documentation test vector ONLY. Never used as a default or payout destination.
VECTOR = "4AdUndXHHZ6cfufTMvppY6JwXNouMBzSkbLYfpAV5Usx3skxNgYeYTRj5UzqtReoS44qo9mtmXCqY45DJ852K5Jv2684Rge"


class TreasuryTests(unittest.TestCase):
    def test_keccak_known_answers(self):
        self.assertEqual(treasury._keccak256_short(b"").hex(),
                         "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")
        self.assertEqual(treasury._keccak256_short(b"abc").hex(),
                         "4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45")

    def test_documented_address(self):
        self.assertEqual(len(treasury.validate_address(VECTOR)), 64)

    def test_invalid_address(self):
        for value in (None, "", "4"+"z"*94, VECTOR[:-1]+"f", VECTOR[:-1]+"0",
                      "8"+VECTOR[1:], VECTOR+"1", " "+VECTOR):
            with self.subTest(value=value), self.assertRaises(ValueError):
                treasury.validate_address(value)

    def test_example_has_no_address_or_balance(self):
        r = treasury.load()
        self.assertIsNone(r["payout_address_sha256"])
        self.assertIsNone(r["wallet_balance_xmr"])
        self.assertIsNone(r["verified_profit_cop"])
        self.assertTrue(r["destination_intent"]["conversion_required"])
        self.assertFalse(r["funds_moved"])
        self.assertFalse(r["operational_authorization"])

    def test_public_address_not_echoed(self):
        d = dict(treasury.example(), source="operator_declared", payout_address=VECTOR)
        r = treasury.analyze(d)
        self.assertTrue(r["payout_address_checksum_valid"])
        self.assertNotIn(VECTOR, json.dumps(r))
        self.assertFalse(r["wallet_ownership_verified"])

    def test_reject_secret_fields_and_incompatible_destination(self):
        for d in (dict(treasury.example(), seed="not permitted"),
                  dict(treasury.example(), schema=True),
                  dict(treasury.example(), payout_address=VECTOR),
                  dict(treasury.example(), destination={"provider":"binance","asset":"XMR"}),
                  dict(treasury.example(), destination={"provider":"self_custody","asset":"BTC"})):
            with self.assertRaises(ValueError):
                treasury.analyze(d)

    def test_reuse_reward_and_cost_reports_without_join(self):
        rewards = {"schema":2, "source":"synthetic", "coin":"XMR", "scope_label":"demo",
                   "batches":[{"id":"test","data":{"schema":1,"source":"synthetic","coin":"XMR",
                   "pool_snapshots":[],"payments":[]}}], "valuation":None}
        d = dict(treasury.example(), reward_batches=rewards, cost_study=cost_study.example())
        r = treasury.analyze(d)
        self.assertEqual(r["reward_report"]["unique_payment_count"], 0)
        self.assertIsNotNone(r["cost_report"]["net_declared_balance_cop"])
        self.assertIsNone(r["verified_profit_cop"])
        rewards["scope_label"] = "another"
        with self.assertRaises(ValueError):
            treasury.analyze(d)
        rewards["scope_label"] = "demo"
        d["cost_study"]["measurement"]["source"] = "operator_declared_external_meter"
        with self.assertRaises(ValueError):
            treasury.analyze(d)

    def test_cli_read_only_and_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)/"absent"
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["--workspace", str(workspace), "treasury", "--example"]), 0)
            self.assertFalse(workspace.exists())
            self.assertFalse(json.loads(out.getvalue())["funds_moved"])
            with self.assertRaises(SystemExit):
                main(["treasury"])
            p = Path(tmp)/"treasury.local.json"
            p.write_text(json.dumps(dict(treasury.example(), source="operator_declared",
                                         payout_address=VECTOR)), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["treasury", "--input", str(p)]), 0)
            p.write_text('{"schema":1,"schema":1}', encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(["treasury", "--input", str(p)]), 2)
