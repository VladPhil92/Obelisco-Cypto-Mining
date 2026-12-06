import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from obelisco.analysis_cli import doctor, initialize
from obelisco.workbench import TASKS

class FirstRunTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.resources=self.root/"resources"
        fixtures=self.resources/"fixtures"
        fixtures.mkdir(parents=True)
        for _,name in TASKS.values():
            if name:
                (fixtures/name).write_bytes(("example "+name).encode())
        self.workspace=self.root/"workspace"

    def test_readonly_missing_workspace(self):
        with patch("obelisco.analysis_cli.files",return_value=self.resources):
            result=doctor(self.workspace)
        self.assertFalse(self.workspace.exists())
        self.assertFalse(result["example_set_verified"])
        self.assertFalse(result["operational_authorization"])
        self.assertFalse(result["physical_hardware_validated"])
        self.assertTrue(all(c["status"]=="missing" for c in result["examples"]))

    def test_preserve_modified_data(self):
        with patch("obelisco.analysis_cli.files",return_value=self.resources):
            created=initialize(self.workspace)
            self.assertEqual(len(created["created"]),8)
            self.assertTrue(doctor(self.workspace)["example_set_verified"])
            target=self.workspace/"experiments"/created["created"][0]
            target.write_bytes(b"user data")
            self.assertFalse(doctor(self.workspace)["example_set_verified"])
            self.assertEqual(initialize(self.workspace)["created"],[])
            self.assertEqual(target.read_bytes(),b"user data")

    def test_missing_packaged_fixture(self):
        path=next((self.resources/"fixtures").iterdir())
        path.unlink()
        with patch("obelisco.analysis_cli.files",return_value=self.resources):
            report=doctor(self.workspace)
        self.assertIn("bundle_resource_missing",[c["status"] for c in report["examples"]])
