import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from obelisco import treasury_dashboard as d, treasury_gui
from obelisco.analysis_cli import main


class TreasuryDashboardTests(unittest.TestCase):
    def test_synthetic_dossier_recomputes_all_sections(self):
        r=d.load()
        self.assertEqual(r["source"],"synthetic")
        self.assertEqual(r["pool"]["pool_pending_xmr"],"0.000250000000")
        self.assertEqual(r["payments"]["eligible_observed_xmr"],"0.000500000000")
        self.assertEqual(r["profitability"]["declared_marked_cohort_surplus_cop"]["nominal"],"490.00")
        self.assertEqual(r["exchange"]["conditional_destination_credit"]["nominal"],"14.000000")
        self.assertIsNone(r["wallet_balance_xmr"])
        self.assertIsNone(r["verified_profit_cop"])
        self.assertFalse(r["operational_authorization"])
        self.assertFalse(r["funds_moved"])
        self.assertNotIn("a"*64,json.dumps(r))

    def test_empty_sections_remain_unknown(self):
        data=d.example()
        data["profitability"]=data["exchange"]=None
        r=d.analyze(data)
        for k in ("pool","payments","profitability","exchange"):
            self.assertIsNone(r[k])
        self.assertEqual(treasury_gui.view(r)["Pool"][0][1],"No disponible")

    def test_repeated_snapshot_conflict_rejected(self):
        data=d.example()
        data["pool_capture"]=d.pool_import.example()
        data["pool_capture"]["stats"]["amtDue"]="1"
        with self.assertRaises(ValueError):
            d.analyze(data)
        data=d.example()
        data["payment_evidence"]=d.payment_verification.example()
        data["payment_evidence"]["minimum_confirmations"]=9
        with self.assertRaises(ValueError):
            d.analyze(data)

    def test_identical_redundancy_accepted_without_double_count(self):
        data=d.example()
        data["payment_evidence"]=d.payment_verification.example()
        data["pool_capture"]=d.pool_import.example()
        r=d.analyze(data)
        self.assertEqual(r["payments"]["eligible_observed_xmr"],"0.000500000000")
        self.assertEqual(r["profitability"]["eligible_cohort_xmr"],"0.000500000000")

    def test_mixed_scope_source_or_intent_rejected(self):
        data=d.example()
        data["treasury_plan"]["wallet_scope"]="other"
        with self.assertRaises(ValueError):
            d.analyze(data)
        data=d.example()
        data["profitability"]["source"]="operator_imported"
        with self.assertRaises(ValueError):
            d.analyze(data)
        data=d.example()
        data["exchange"]["treasury_plan"]["destination"]["asset"]="BTC"
        with self.assertRaises(ValueError):
            d.analyze(data)

    def test_real_import_requires_address_before_evidence(self):
        data=d.example()
        data["source"]="operator_imported"
        data["treasury_plan"]["source"]="operator_declared"
        with self.assertRaises(ValueError):
            d.analyze(data)
        data["profitability"]=data["exchange"]=None
        self.assertEqual(d.analyze(data)["source"],"operator_imported")

    def test_unknowns_and_blockers_are_visible(self):
        data=d.example()
        data["profitability"]["expenses"]["taxes_cop"]=None
        data["exchange"]["destination_leg"]["deposit_network"]="ethereum_erc20"
        r=d.analyze(data)
        self.assertIsNone(r["profitability"]["declared_marked_cohort_surplus_cop"])
        self.assertIsNone(r["exchange"]["conditional_destination_credit"])
        v=treasury_gui.view(r)
        self.assertTrue(any(row[0]=="Comparación bloqueada" for row in v["Economía"]))
        self.assertTrue(any(row[0]=="Ruta bloqueada" for row in v["Conversión"]))

    def test_privacy_and_reject_derived_report_as_input(self):
        r=d.load()
        with self.assertRaises(ValueError):
            d.analyze(r)
        data=d.example()
        data["profitability"]["valuation"]["source_label"]="private label"
        self.assertNotIn("private label",json.dumps(d.analyze(data)))
        data["secret"]="never-store"
        with self.assertRaises(ValueError):
            d.analyze(data)

    def test_file_digest_and_error_redaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"treasury-dashboard.local.json"
            path.write_text(json.dumps(d.example()),encoding="utf-8")
            r=d.load(path)
            self.assertEqual(len(r["input_sha256"]),64)
            self.assertNotIn(str(path),json.dumps(r))
            path.write_text('{"secret":"secretvalue"}',encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"Expediente inválido") as ctx:
                d.load(path)
            self.assertNotIn("secretvalue",str(ctx.exception))

    def test_cli_read_only_and_explicit_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace=Path(tmp)/"absent"
            out=io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["--workspace",str(workspace),"treasury-summary","--example"]),0)
            self.assertFalse(workspace.exists())
            self.assertEqual(json.loads(out.getvalue())["source"],"synthetic")
            with self.assertRaises(SystemExit):
                main(["treasury-summary"])
