import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from tools.delivery import tree_inventory
from tools.verify_signed_candidate import inventory_screen, signature_screen, query_signature


class SigningReadinessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "Obelisco.exe").write_bytes(b"unsigned fixture, not executable")
        (self.root / "START_HERE.txt").write_text("fixture", encoding="utf-8")
        self.reference = tree_inventory(self.root)
        self.signed = b"changed fixture, not executable"
        self.digest = hashlib.sha256(self.signed).hexdigest()
        self.cert = "a" * 64

    def test_only_launcher_may_change(self):
        (self.root / "Obelisco.exe").write_bytes(self.signed)
        self.assertEqual(len(inventory_screen(self.root, self.reference, self.digest)), 2)
        (self.root / "START_HERE.txt").write_text("altered", encoding="utf-8")
        with self.assertRaises(ValueError):
            inventory_screen(self.root, self.reference, self.digest)

    def test_unchanged_and_wrong_digest_rejected(self):
        unchanged = next(e["sha256"] for e in self.reference if e["path"] == "Obelisco.exe")
        with self.assertRaises(ValueError):
            inventory_screen(self.root, self.reference, unchanged)
        with self.assertRaises(ValueError):
            inventory_screen(self.root, self.reference, self.digest)

    def test_extra_file_rejected(self):
        (self.root / "Obelisco.exe").write_bytes(self.signed)
        (self.root / "extra.dll").write_bytes(b"fixture")
        with self.assertRaises(ValueError):
            inventory_screen(self.root, self.reference, self.digest)

    def test_certificate_and_timestamp_must_match(self):
        valid = {"status": "Valid", "certificate_sha256": self.cert,
                 "timestamp_certificate_present": True}
        signature_screen(valid, self.cert)
        for change in ({"status": "NotSigned"}, {"status": "HashMismatch"},
                       {"certificate_sha256": "b" * 64},
                       {"timestamp_certificate_present": False},
                       {"timestamp_certificate_present": 1}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                signature_screen(dict(valid, **change), self.cert)

    @patch("tools.verify_signed_candidate.subprocess.run")
    def test_warning_from_signtool_blocks(self, run):
        run.side_effect = [Mock(returncode=0, stdout=b'{}'), Mock(returncode=2)]
        with self.assertRaises(ValueError):
            query_signature("powershell.exe", "signtool.exe", self.root / "Obelisco.exe", self.root)
        self.assertEqual(run.call_count, 2)
        self.assertEqual(run.call_args_list[1].args[0][1:5], ["verify", "/pa", "/all", "/tw"])
        self.assertNotEqual(run.call_args_list[0].args[0][0], str(self.root / "Obelisco.exe"))
