import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from obelisco import local_acceptance
from obelisco.analysis_cli import main

class LocalAcceptanceTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name)
        self.target=self.root/"acceptance"
        self.addCleanup(patch.stopall)
        patch.object(local_acceptance,"assess",return_value={"static_asset_budget_pass":True}).start()
        patch.object(local_acceptance,"fixture_root",return_value=Path(__file__).resolve().parents[1]/"experiments").start()

    def test_real_synthetic_roundtrip(self):
        report=local_acceptance.run(self.target,True)
        self.assertEqual(report["modules_passed"],12)
        self.assertEqual(report["fixtures_verified"],9)
        self.assertTrue(report["backup_restore_passed"])
        self.assertFalse(report["physical_hardware_validated"])
        self.assertFalse(report["mining_performed"])
        self.assertFalse(report["operational_authorization"])
        self.assertEqual(json.loads((self.target/"acceptance.json").read_text(encoding="utf-8")),report)

    def test_explicit_confirmation(self):
        with self.assertRaises(ValueError):
            local_acceptance.run(self.target)
        self.assertFalse(self.target.exists())

    def test_existing_directory_preserved(self):
        self.target.mkdir()
        sentinel=self.target/"personal.txt"
        sentinel.write_bytes(b"preserve")
        with self.assertRaises(ValueError):
            local_acceptance.run(self.target,True)
        self.assertEqual(sentinel.read_bytes(),b"preserve")

    def test_missing_resources_no_write(self):
        with patch.object(local_acceptance,"fixture_root",return_value=self.root):
            with self.assertRaisesRegex(ValueError,"ausente"):
                local_acceptance.run(self.target,True)
        self.assertFalse(self.target.exists())

    def test_cli_requires_confirmation(self):
        with self.assertRaises(SystemExit) as error:
            main(["local-acceptance",str(self.target)])
        self.assertEqual(error.exception.code,2)
        self.assertFalse(self.target.exists())
