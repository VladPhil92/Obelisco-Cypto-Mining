import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
from obelisco.analysis_cli import main
from tools.build_native import ENTRY, digest, inventory, roundtrip
import zipfile
from tools.build_analysis import MODULES

class NativeDistributionTests(unittest.TestCase):
    def test_entry_is_analysis_only(self):
        compile(ENTRY,"native_entry.py","exec")
        self.assertIn('["launcher"]',ENTRY)
        for name in ("engine","backends","session","safety","telemetry","cli"):
            self.assertNotIn(name,MODULES)

    def test_digest(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"example"
            path.write_bytes(b"abc")
            self.assertEqual(digest(path),"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")

    @patch("obelisco.launcher.create_window")
    def test_gui_check_destroys_window(self,create):
        root=Mock()
        create.return_value=(root,{})
        with tempfile.TemporaryDirectory() as d:
            workspace=Path(d)/"absent"
            self.assertEqual(main(["--workspace",str(workspace),"gui-check"]),0)
            self.assertFalse(workspace.exists())
        root.update_idletasks.assert_called_once()
        root.destroy.assert_called_once()


    def test_archive_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            bundle=root/"bundle"
            bundle.mkdir()
            (bundle/"example.txt").write_bytes(b"fixture")
            archive=root/"fixture.zip"
            with zipfile.ZipFile(archive,"w") as z:
                z.write(bundle/"example.txt","Obelisco/example.txt")
            restored=roundtrip(archive,bundle,root/"extracted")
            self.assertEqual(inventory(restored),inventory(bundle))

    def test_archive_changed_payload_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            bundle=root/"bundle"
            bundle.mkdir()
            (bundle/"example.txt").write_bytes(b"fixture")
            archive=root/"fixture.zip"
            with zipfile.ZipFile(archive,"w") as z:
                z.writestr("Obelisco/example.txt",b"changed")
            with self.assertRaises(ValueError):
                roundtrip(archive,bundle,root/"extracted")

    def test_unexpected_member_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            bundle=root/"bundle"
            bundle.mkdir()
            (bundle/"example.txt").write_bytes(b"fixture")
            archive=root/"fixture.zip"
            with zipfile.ZipFile(archive,"w") as z:
                z.writestr("Obelisco/example.txt",b"fixture")
                z.writestr("unexpected.txt",b"fixture")
            with self.assertRaises(ValueError):
                roundtrip(archive,bundle,root/"extracted")
            self.assertFalse((root/"extracted"/"unexpected.txt").exists())
