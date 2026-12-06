import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from obelisco import profitability as p
from obelisco.analysis_cli import main


class ProfitabilityTests(unittest.TestCase):
    def test_marked_example(self):
        r = p.load()
        self.assertEqual(r["eligible_cohort_xmr"], "0.000500000000")
        self.assertEqual(r["electricity_cost_cop"], {"low":"4.32","nominal":"5.00","high":"5.72"})
        self.assertEqual(r["declared_total_cost_cop"], {"low":"7.32","nominal":"10.00","high":"12.72"})
        self.assertEqual(r["declared_marked_cohort_surplus_cop"], {"low":"437.28","nominal":"490.00","high":"542.68"})
        self.assertIsNone(r["declared_conversion_accounting_surplus_cop"])
        self.assertIsNone(r["verified_profit_cop"])
        self.assertFalse(r["production_attribution_verified"])

    def test_declared_conversion_separate_from_mark(self):
        d = p.example()
        d["conversions"] = [{"txid":"a"*64, "converted_atomic":"500000000",
                              "converted_at_utc":"2026-01-01T00:05:00Z", "net_proceeds_cop":"480"}]
        r = p.analyze(d)
        self.assertEqual(r["declared_conversion_cash_surplus_cop"]["nominal"], "472.00")
        self.assertEqual(r["declared_conversion_accounting_surplus_cop"]["nominal"], "470.00")
        self.assertEqual(r["declared_period_return_on_capital_pct"]["nominal"], "0.47")
        self.assertFalse(r["realized_profit_verified"])
        self.assertFalse(r["conversion_verified"])

    def test_incomplete_conversion_is_unknown(self):
        d = p.example()
        d["conversions"] = []
        self.assertIsNone(p.analyze(d)["declared_conversion_accounting_surplus_cop"])

    def test_bad_conversion_scope_amount_time_or_duplicates(self):
        valid = {"txid":"a"*64, "converted_atomic":"500000000",
                 "converted_at_utc":"2026-01-01T00:05:00Z", "net_proceeds_cop":"480"}
        for bad in ({"txid":"b"*64}, {"converted_atomic":"1"}, {"converted_at_utc":"2026-01-01T00:10:00Z"},
                    {"converted_at_utc":"2025-12-31T23:59:59Z"}, {"net_proceeds_cop":480}):
            d = p.example()
            d["conversions"] = [dict(valid, **bad)]
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                p.analyze(d)
        d = p.example()
        d["conversions"] = [valid, valid]
        with self.assertRaises(ValueError):
            p.analyze(d)

    def test_energy_gap_or_incomplete_boundary_blocks_comparison(self):
        d = p.example()
        d["measurement"]["intervals"][0]["ended_at_utc"] = "2026-01-01T00:09:00Z"
        r = p.analyze(d)
        self.assertIn("energy_period_not_fully_covered", r["comparison_blockers"])
        self.assertIsNone(r["declared_marked_cohort_surplus_cop"])
        self.assertIsNone(r["declared_total_cost_cop"])

    def test_unknown_expense_and_declaration_block(self):
        d = p.example()
        d["expenses"]["taxes_cop"] = None
        self.assertIn("unknown_expenses", p.analyze(d)["comparison_blockers"])
        self.assertIsNone(p.analyze(d)["declared_marked_cohort_surplus_cop"])
        d = p.example()
        d["coverage_declarations"]["dedicated_hardware"] = False
        self.assertIsNone(p.analyze(d)["declared_marked_cohort_surplus_cop"])

    def test_partial_history_and_unresolved_payment_block(self):
        d = p.example()
        d["payment_evidence"]["pool_capture"]["stats"]["txnCount"] = 40
        self.assertIn("pool_page_coverage_not_supported", p.analyze(d)["comparison_blockers"])
        d = p.example()
        d["payment_evidence"]["wallet_observation"]["transfers"] = []
        r = p.analyze(d)
        self.assertIn("unresolved_cohort_payments", r["comparison_blockers"])
        self.assertIsNone(r["declared_marked_cohort_surplus_cop"])

    def test_pending_never_added(self):
        d = p.example()
        d["payment_evidence"]["pool_capture"]["stats"]["amtDue"] = "999999999999"
        self.assertEqual(p.analyze(d)["eligible_cohort_marked_value_cop"]["nominal"], "500.00")

    def test_half_open_period_excludes_end_payout(self):
        d = p.example()
        d["payment_evidence"]["pool_capture"]["payments"][0]["ts"] += 600
        r = p.analyze(d)
        self.assertEqual(r["pool_payout_cohort_count"], 0)
        self.assertEqual(r["eligible_cohort_marked_value_cop"]["nominal"], "0.00")

    def test_quote_requires_period_end_and_known_price(self):
        d = p.example()
        d["valuation"]["as_of_utc"] = "2026-01-01T00:09:00Z"
        with self.assertRaises(ValueError):
            p.analyze(d)
        d = p.example()
        d["valuation"] = None
        self.assertIsNone(p.analyze(d)["declared_marked_cohort_surplus_cop"])

    def test_provenance_and_bounds(self):
        d = p.example()
        d["source"] = "operator_imported"
        with self.assertRaises(ValueError):
            p.analyze(d)
        d = p.example()
        d["measurement"]["intervals"][0]["started_at_utc"] = "2025-12-31T23:59:59Z"
        with self.assertRaises(ValueError):
            p.analyze(d)
        for value in ("0", "-1", True):
            with self.assertRaises(ValueError):
                p.analyze(dict(p.example(), capital_basis_cop=value))

    def test_cli_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)/"absent"
            path = Path(tmp)/"profitability.local.json"
            path.write_text(json.dumps(p.example()), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["--workspace",str(workspace),"profitability","--input",str(path)]), 0)
            self.assertFalse(workspace.exists())
            self.assertEqual(len(json.loads(out.getvalue())["input_sha256"]), 64)
            with self.assertRaises(SystemExit):
                main(["profitability"])
