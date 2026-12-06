import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from obelisco import financial_validation as f
from obelisco.analysis_cli import main


class FinancialValidationTests(unittest.TestCase):
    def test_synthetic_unit_costs_and_bounds(self):
        r=f.load()
        e=r["experiment_electricity"]
        self.assertEqual(e["arms"]["baseline"]["electricity_cop_per_million_hashes"]["nominal"],"13.19")
        self.assertEqual(e["arms"]["candidate"]["electricity_cop_per_million_hashes"]["nominal"],"10.56")
        self.assertEqual(e["cost_reduction_pct"]["nominal"],"20.00")
        self.assertLess(float(e["cost_reduction_pct"]["low"]),20)
        self.assertGreater(float(e["cost_reduction_pct"]["high"]),20)
        self.assertFalse(r["production_attribution_verified"])
        self.assertFalse(r["cross_study_profit_calculated"])
        self.assertIsNone(r["verified_profit_cop"])

    def test_break_even_and_classification(self):
        r=f.load()["payout_cohort_accounting"]
        self.assertEqual(r["break_even_price_cop_per_xmr"]["nominal"],"20000.00")
        self.assertEqual(r["break_even_payout_xmr_at_declared_quote"]["nominal"],"0.000010000000")
        self.assertEqual(r["marked_status"],"positive_declared_range")
        self.assertEqual(r["conversion_status"],"not_available")

    def test_conversion_distinct_from_mark(self):
        d=f.example()
        d["payout_cohort"]["conversions"]=[{"txid":"a"*64,"converted_atomic":"500000000",
            "converted_at_utc":"2026-01-01T00:05:00Z","net_proceeds_cop":"480"}]
        r=f.analyze(d)
        c=r["payout_cohort_accounting"]
        self.assertEqual(c["declared_conversion_cash_surplus_cop"]["nominal"],"472.00")
        self.assertEqual(c["declared_conversion_accounting_surplus_cop"]["nominal"],"470.00")
        self.assertFalse(r["realized_profit_verified"])

    def test_blocked_comparison_no_cost_claim(self):
        d=f.example()
        d["comparison"]["pairs"][0]["observations"][0]=f.comparison_review.blank("baseline")
        r=f.analyze(d)["experiment_electricity"]
        self.assertIsNone(r["arms"])
        self.assertIsNone(r["cost_reduction_pct"])

    def test_adverse_result_not_hidden(self):
        d=f.example()
        for pair in d["comparison"]["pairs"]:
            for row in pair["observations"]:
                if row["arm"]=="candidate":
                    row["wall_joules"]=7200
        r=f.analyze(d)["experiment_electricity"]
        self.assertTrue(r["target_failures"])
        self.assertEqual(r["evidence_blockers"],[])
        self.assertEqual(r["cost_reduction_pct"]["nominal"],"-20.00")
        self.assertNotEqual(r["review_status"],"declared_criteria_met")

    def test_unknown_cost_or_coverage_blocks_break_even(self):
        d=f.example()
        d["payout_cohort"]["expenses"]["taxes_cop"]=None
        r=f.analyze(d)["payout_cohort_accounting"]
        self.assertIsNone(r["break_even_price_cop_per_xmr"])
        self.assertIsNone(r["break_even_payout_xmr_at_declared_quote"])
        self.assertIn("unknown_expenses",r["break_even_blockers"])

    def test_missing_quote_only_blocks_quantity_threshold(self):
        d=f.example()
        d["payout_cohort"]["valuation"]=None
        r=f.analyze(d)["payout_cohort_accounting"]
        self.assertEqual(r["break_even_price_cop_per_xmr"]["nominal"],"20000.00")
        self.assertIsNone(r["break_even_payout_xmr_at_declared_quote"])
        self.assertEqual(r["marked_status"],"not_available")

    def test_zero_tariff_percentage_undefined(self):
        d=f.example()
        p=d["comparison"]["protocol"]
        p["tariff_cop_kwh"]=0
        d["comparison"]["protocol_sha256"]=f.comparison_review.protocol_digest(p)
        r=f.analyze(d)["experiment_electricity"]
        self.assertEqual(r["arms"]["baseline"]["electricity_cost_cop"]["nominal"],"0.00")
        self.assertIsNone(r["cost_reduction_pct"])

    def test_negative_and_uncertain_classifications(self):
        d=f.example()
        d["payout_cohort"]["valuation"]["cop_per_xmr"]={"low":"1000","nominal":"1000","high":"1000"}
        self.assertEqual(f.analyze(d)["payout_cohort_accounting"]["marked_status"],"negative_declared_range")
        self.assertEqual(f.classification({"low":"-1.00","nominal":"0.00","high":"1.00"}),"range_includes_zero")

    def test_empty_and_mixed_source(self):
        r=f.analyze(f.template())
        self.assertIsNone(r["experiment_electricity"])
        self.assertIsNone(r["payout_cohort_accounting"])
        d=f.example()
        d["source"]="operator_imported"
        with self.assertRaises(ValueError):
            f.analyze(d)

    def test_no_raw_identifiers_or_authorization(self):
        r=f.load()
        for key in ("operational_authorization","funds_moved","mining_performed","physical_energy_measured"):
            self.assertFalse(r[key])
        self.assertNotIn("a"*64,json.dumps(r))
        self.assertNotIn("wallet_fingerprint",json.dumps(r))
        with self.assertRaises(ValueError):
            f.analyze(r)

    def test_cli_template_and_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/"financial.local.json"
            path.write_text(json.dumps(f.example()),encoding="utf-8")
            out=io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["--workspace",str(root/"absent"),"financial-validation","--input",str(path)]),0)
            self.assertEqual(len(json.loads(out.getvalue())["input_sha256"]),64)
            self.assertFalse((root/"absent").exists())
            out=io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["financial-template"]),0)
            self.assertEqual(json.loads(out.getvalue()),f.template())
            with self.assertRaises(SystemExit):
                main(["financial-validation"])
