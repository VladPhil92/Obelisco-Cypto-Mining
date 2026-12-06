import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from tools.release_governance import collect, verify, GATES

VERSION="1.0.0rc10"
COMMIT="a"*40

class GovernanceTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.name="obelisco-analysis-"+VERSION+"-windows-amd64.zip"
        (self.root/self.name).write_bytes(b"inert archive")
        self.entries=[{"path":"Obelisco.exe","type":"file","bytes":5,"sha256":"a"*64}]
        self.write("native-inventory.json",{"schema":1,"scope":"generated_file_inventory_not_sbom","entries":self.entries})
        with patch.dict("os.environ",{"GITHUB_SHA":COMMIT}):
            self.report=collect(self.entries,VERSION)
        self.write("release-governance.json",self.report)
        self.manifest={"schema":1,"version":VERSION,"source_commit":COMMIT,"platform":"Windows",
            "architecture":"AMD64","archive":self.name,"bytes":13,"sha256":self.hash(self.name),
            "mode":"local_analysis_only","signed":False,"operational_authorization":False,
            "gui_smoke_passed":True,"archive_roundtrip_passed":True,"delivery_install_remove_passed":True,
            "inventory_sha256":self.hash("native-inventory.json"),"governance_sha256":self.hash("release-governance.json"),
            "file_count":1,"uncompressed_file_bytes":5}
        self.rewrite()

    def write(self,name,data):
        (self.root/name).write_text(json.dumps(data),encoding="utf-8")

    def hash(self,name):
        return hashlib.sha256((self.root/name).read_bytes()).hexdigest()

    def rewrite(self):
        self.write("native-manifest.json",self.manifest)
        (self.root/"SHA256SUMS").write_text("".join(self.hash(n)+"  "+n+"\n" for n in
            (self.name,"native-manifest.json","native-inventory.json","release-governance.json")),encoding="ascii")

    def test_integrity_never_authorizes_release(self):
        result=verify(self.root,VERSION,COMMIT,self.hash("native-manifest.json"))
        self.assertTrue(result["integrity_verified"])
        self.assertEqual(result["review_gates"],{k:"pending" for k in GATES})
        self.assertFalse(result["public_release_authorized"])
        self.assertFalse(result["publisher_authenticated"])

    def test_archive_changed(self):
        (self.root/self.name).write_bytes(b"other archive")
        with self.assertRaises(ValueError):
            verify(self.root,VERSION)

    def test_wrong_commit(self):
        with self.assertRaises(ValueError):
            verify(self.root,VERSION,"b"*40)

    def test_wrong_manifest_digest(self):
        with self.assertRaises(ValueError):
            verify(self.root,VERSION,manifest_sha256="0"*64)

    def test_missing_gate(self):
        self.manifest["gui_smoke_passed"]=False
        self.rewrite()
        with self.assertRaises(ValueError):
            verify(self.root,VERSION)

    def test_self_approved_report_rejected(self):
        self.report["public_release_authorized"]=True
        self.write("release-governance.json",self.report)
        self.manifest["governance_sha256"]=self.hash("release-governance.json")
        self.rewrite()
        with self.assertRaises(ValueError):
            verify(self.root,VERSION)

    def test_unexpected_file(self):
        (self.root/"unexpected").write_bytes(b"x")
        with self.assertRaises(ValueError):
            verify(self.root,VERSION)
