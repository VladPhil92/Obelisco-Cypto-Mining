import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from obelisco import integrated_acceptance as acceptance, local_acceptance
from obelisco.analysis_cli import main


class IntegratedAcceptanceTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.target=self.root/"new acceptance"
        self.addCleanup(patch.stopall)
        patch.object(local_acceptance,"assess",return_value={"static_asset_budget_pass":True}).start()
        patch.object(local_acceptance,"fixture_root",return_value=Path(__file__).resolve().parents[1]/"experiments").start()

    def test_financial_cases(self):
        result=acceptance.financial_check()
        self.assertEqual(result["cases_passed"],16)
        self.assertEqual(result["cases_total"],16)
        self.assertEqual(result["status"],"PASS")
        self.assertEqual(len({row["id"] for row in result["cases"]}),16)
        self.assertFalse(result["operational_authorization"])

    def test_financial_failure_is_retained(self):
        with patch.object(acceptance,"CASES",(("broken",lambda: acceptance.require(False)),)):
            result=acceptance.financial_check()
        self.assertEqual(result["status"],"FAIL")
        self.assertEqual(result["cases"][0]["status"],"FAIL")

    def test_integrated_receipt(self):
        result=acceptance.run(self.target,True)
        self.assertEqual(result["status"],"PASS")
        self.assertEqual(result["analytical_modules_passed"],12)
        self.assertEqual(result["fixtures_verified"],9)
        self.assertEqual(result["financial"]["cases_passed"],16)
        raw=(self.target/"analytical"/"acceptance.json").read_bytes()
        self.assertEqual(result["analytical_receipt_sha256"],hashlib.sha256(raw).hexdigest())
        self.assertEqual(json.loads((self.target/"integrated-acceptance.json").read_text(encoding="utf-8")),result)
        for flag in ("artifact_provenance_verified","independent_review_completed","physical_energy_measured",
                     "real_wallet_receipt_verified","realized_profit_verified","operational_authorization"):
            self.assertFalse(result[flag])
        self.assertEqual(result["manual_gui_acceptance"],"NOT_RUN")

    def test_failed_analytical_receipt_retained(self):
        with patch.object(local_acceptance,"run",side_effect=ValueError("private message")):
            result=acceptance.run(self.target,True)
        self.assertEqual(result["status"],"FAIL")
        self.assertEqual(result["analytical_status"],"FAIL")
        self.assertIsNone(result["analytical_receipt_sha256"])
        self.assertNotIn("private message",json.dumps(result))
        self.assertTrue((self.target/"integrated-acceptance.json").is_file())

    def test_no_overwrite_or_implicit_confirmation(self):
        with self.assertRaises(ValueError):
            acceptance.run(self.target)
        self.assertFalse(self.target.exists())
        self.target.mkdir()
        sentinel=self.target/"keep"
        sentinel.write_bytes(b"original")
        with self.assertRaises(ValueError):
            acceptance.run(self.target,True)
        self.assertEqual(sentinel.read_bytes(),b"original")

    def test_cli_financial_no_workspace(self):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(["--workspace",str(self.target),"financial-check"]),0)
        self.assertFalse(self.target.exists())
        self.assertEqual(json.loads(out.getvalue())["cases_passed"],16)

    def test_cli_failure_exit(self):
        out=io.StringIO()
        with patch.object(acceptance,"CASES",(("broken",lambda: acceptance.require(False)),)):
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["financial-check"]),2)
        self.assertEqual(json.loads(out.getvalue())["status"],"FAIL")

    def test_cli_requires_confirmation(self):
        with self.assertRaises(SystemExit):
            main(["integrated-acceptance",str(self.target)])
        self.assertFalse(self.target.exists())
