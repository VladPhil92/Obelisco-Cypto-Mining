import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from obelisco import exchange_gateway as g
from obelisco.analysis_cli import main


class ExchangeGatewayTests(unittest.TestCase):
    def test_example_conditional_not_operational(self):
        r = g.load()
        self.assertEqual(r["estimated_converter_credit_xmr"], "0.099900000000")
        self.assertEqual(r["conditional_destination_credit"],
                         {"low":"13.900000", "nominal":"14.000000", "high":"14.100000"})
        self.assertEqual(r["review_status"], "declared_checks_satisfied")
        for key in ("provider_verified", "quote_verified", "conversion_executed",
                    "deposit_verified", "funds_moved", "operational_authorization"):
            self.assertFalse(r[key])
        self.assertIsNone(r["wallet_balance_xmr"])

    def test_network_mismatch_blocks(self):
        d = g.example()
        d["destination_leg"]["deposit_network"] = "ethereum_erc20"
        r = g.analyze(d)
        self.assertIn("network_mismatch", r["blockers"])
        self.assertIsNone(r["conditional_destination_credit"])

    def test_btc_precision(self):
        d = g.example()
        d["treasury_plan"]["destination"]["asset"] = d["quote"]["output_asset"] = "BTC"
        d["destination_leg"].update(asset="BTC", withdrawal_network="bitcoin_mainnet", deposit_network="bitcoin_mainnet")
        self.assertEqual(g.analyze(d)["conditional_destination_credit"]["nominal"], "0.14000000")

    def test_unknown_and_false_flags_block(self):
        for value in (False, None):
            d = g.example()
            d["declarations"]["destination_account_eligible"] = value
            self.assertEqual(g.analyze(d)["review_status"], "blocked")
        d = g.example()
        d["declarations"]["withdrawal_enabled"] = 1
        with self.assertRaises(ValueError):
            g.analyze(d)

    def test_direct_xmr_or_incompatible_network_rejected(self):
        d = g.example()
        d["destination_leg"]["asset"] = "XMR"
        with self.assertRaises(ValueError):
            g.analyze(d)
        d = g.example()
        d["destination_leg"]["deposit_network"] = "bitcoin_mainnet"
        with self.assertRaises(ValueError):
            g.analyze(d)

    def test_quote_expires_and_policy_age(self):
        d = g.example()
        d["reviewed_at_utc"] = d["quote"]["expires_at_utc"]
        self.assertIn("quote_outside_declared_review_window", g.analyze(d)["blockers"])
        d = g.example()
        d["destination_leg"]["policy_observed_at_utc"] = "2025-12-30T12:00:00Z"
        self.assertIn("destination_policy_stale_or_future", g.analyze(d)["blockers"])

    def test_source_fee_and_minimum_checks(self):
        d = g.example()
        d["source_leg"]["wallet_fee_atomic"] = None
        self.assertIn("unknown_source_fees", g.analyze(d)["blockers"])
        d = g.example()
        d["source_leg"]["converter_minimum_trade_atomic"] = "100000000000"
        self.assertIn("below_converter_trade_minimum", g.analyze(d)["blockers"])
        d = g.example()
        d["source_leg"]["wallet_fee_atomic"] = "100000000000"
        self.assertIn("source_fees_exhaust_budget", g.analyze(d)["blockers"])

    def test_minimum_credit_uses_lower_bound(self):
        d = g.example()
        d["destination_leg"]["minimum_deposit_atomic"] = "14000000"
        r = g.analyze(d)
        self.assertIn("below_deposit_minimum_lower_bound", r["blockers"])
        self.assertIsNone(r["conditional_destination_credit"])

    def test_unknown_and_exhausting_destination_fees(self):
        d = g.example()
        d["destination_leg"]["deposit_fee_atomic"] = None
        self.assertIn("unknown_destination_fees", g.analyze(d)["blockers"])
        d = g.example()
        d["destination_leg"]["withdrawal_fee_atomic"] = "14900000"
        self.assertIn("destination_fees_exhaust_lower_output", g.analyze(d)["blockers"])

    def test_quote_input_mismatch_and_noncanonical_amount(self):
        d = g.example()
        d["quote"]["input_atomic"] = "1"
        self.assertIn("quote_input_mismatch", g.analyze(d)["blockers"])
        d = g.example()
        d["quote"]["input_atomic"] = 1
        with self.assertRaises(ValueError):
            g.analyze(d)

    def test_real_declared_requires_wallet_no_fake_provider(self):
        d = g.example()
        d["source"] = d["treasury_plan"]["source"] = "operator_declared"
        with self.assertRaises(ValueError):
            g.analyze(d)
        d["converter"] = "operator-selected"
        self.assertIn("source_wallet_not_configured", g.analyze(d)["blockers"])
        d["converter"] = "binance-spot"
        with self.assertRaises(ValueError):
            g.analyze(d)

    def test_reject_credentials_addresses_and_nested_records(self):
        for key in ("api_key", "destination_address", "seed"):
            d = g.example()
            d[key] = "never-store"
            with self.assertRaises(ValueError):
                g.analyze(d)
        d = g.example()
        d["treasury_plan"]["reward_batches"] = {}
        with self.assertRaises(ValueError):
            g.analyze(d)

    def test_cli_is_read_only_and_input_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)/"absent"
            path = Path(tmp)/"exchange.local.json"
            path.write_text(json.dumps(g.example()), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["--workspace",str(workspace),"exchange-review","--input",str(path)]), 0)
            r = json.loads(out.getvalue())
            self.assertEqual(len(r["input_sha256"]), 64)
            self.assertFalse(workspace.exists())
            with self.assertRaises(SystemExit):
                main(["exchange-review"])
