import json
import tempfile
import unittest
from pathlib import Path
from obelisco import cost_study as cost
from obelisco.analysis_cli import main

class CostStudyTests(unittest.TestCase):
    def test_example(self):
        r=cost.load()
        self.assertEqual(r["electricity_cost_cop"],{"low":"9.54","nominal":"11.00","high":"12.54"})
        self.assertEqual(r["net_declared_balance_cop"],{"low":"1.46","nominal":"6.00","high":"10.46"})
        self.assertEqual(r["unobserved_gap_seconds"],300)
        self.assertFalse(r["realized_profit_verified"])
        self.assertFalse(r["operational_authorization"])

    def test_missing_costs_suppresses_balance(self):
        d=cost.example()
        d["other_costs_cop"]=None
        r=cost.analyze(d)
        self.assertIsNone(r["total_declared_cost_cop"])
        self.assertIsNone(r["net_declared_balance_cop"])

    def test_missing_receipts_suppresses_balance(self):
        d=cost.example()
        d["gross_receipts_cop"]=None
        r=cost.analyze(d)
        self.assertIsNotNone(r["total_declared_cost_cop"])
        self.assertIsNone(r["net_declared_balance_cop"])

    def test_zero_explicit_is_not_unknown(self):
        d=cost.example()
        d["other_costs_cop"]=d["gross_receipts_cop"]={"low":"0","nominal":"0","high":"0"}
        r=cost.analyze(d)
        self.assertEqual(r["net_declared_balance_cop"],{"low":"-12.54","nominal":"-11.00","high":"-9.54"})

    def test_outward_rounding(self):
        d=cost.example()
        d["tariff_cop_per_kwh"]={"low":"1","nominal":"1","high":"1"}
        self.assertEqual(cost.analyze(d)["electricity_cost_cop"],{"low":"0.01","nominal":"0.01","high":"0.02"})

    def test_bad_amounts(self):
        for v in (True,1,None,"-1","1e2","NaN"," 1","01","1.001","1000000000000"):
            with self.subTest(v=v),self.assertRaises(ValueError):
                cost.money(v)

    def test_unordered_tariff(self):
        d=cost.example()
        d["tariff_cop_per_kwh"]["low"]="2000"
        with self.assertRaises(ValueError):
            cost.analyze(d)

    def test_nested_measurement_validation(self):
        d=cost.example()
        d["measurement"]["intervals"][1]["started_at_utc"]="2026-01-01T12:09:00Z"
        with self.assertRaises(ValueError):
            cost.analyze(d)

    def test_file_digest_and_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=cost.example()
            d["measurement"]["source"]="operator_declared_external_meter"
            p=Path(tmp)/"study.json"
            p.write_text(json.dumps(d),encoding="utf-8")
            r=cost.load(p)
            self.assertEqual(r["source"],"operator_declared_external_meter")
            self.assertEqual(len(r["input_sha256"]),64)
            self.assertFalse(r["tariff_verified"])

    def test_invalid_schema(self):
        for change in ({"schema":True},{"currency":"USD"},{"unexpected":1}):
            with self.assertRaises(ValueError):
                cost.analyze(dict(cost.example(),**change))

    def test_cli_requires_explicit_input(self):
        with self.assertRaises(SystemExit) as error:
            main(["cost-study"])
        self.assertEqual(error.exception.code,2)

    def test_tiny_error_preserves_outward_rounding(self):
        d=cost.example()
        d["measurement"]["intervals"]=d["measurement"]["intervals"][:1]
        d["measurement"]["intervals"][0]["energy_error_wh"]=5e-324
        d["tariff_cop_per_kwh"]={"low":"1000","nominal":"1000","high":"1000"}
        self.assertEqual(cost.analyze(d)["electricity_cost_cop"],{"low":"4.99","nominal":"5.00","high":"5.01"})

    def test_documented_example_valid(self):
        text=(Path(__file__).resolve().parents[1]/"docs"/"COST_STUDY.md").read_text(encoding="utf-8")
        example=next(line.strip() for line in text.splitlines() if line.startswith('    {"schema":1'))
        self.assertEqual(cost.analyze(json.loads(example))["electricity_cost_cop"]["nominal"],"5.00")
