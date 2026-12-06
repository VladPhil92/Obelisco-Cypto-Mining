import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from tools.verify_release import verify

VERSION="1.0.0rc5"
COMMIT="a"*40

class ReleaseVerifierTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.names=["obelisco-analysis-"+VERSION+".pyz",
                    "obelisco_analysis-"+VERSION+"-py3-none-any.whl",
                    "sbom.cdx.json","START_HERE.txt"]
        items=[]
        for name in self.names:
            data=("inert fixture "+name).encode()
            (self.root/name).write_bytes(data)
            items.append({"file":name,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()})
        self.manifest={"schema":2,"version":VERSION,"mode":"local_analysis_only","signed":False,
                       "source_commit":COMMIT,"artifacts":items}
        self.rewrite()

    def rewrite(self):
        raw=json.dumps(self.manifest).encode()
        (self.root/"manifest.json").write_bytes(raw)
        self.digest=hashlib.sha256(raw).hexdigest()
        lines=[x["sha256"]+"  "+x["file"] for x in self.manifest["artifacts"]]
        (self.root/"SHA256SUMS").write_text("\n".join(lines+[self.digest+"  manifest.json"])+"\n",encoding="ascii")

    def test_valid_and_external_digest(self):
        result=verify(self.root,VERSION,self.digest,COMMIT)
        self.assertEqual(result["files_verified"],4)
        self.assertTrue(result["external_digest_matched"])
        self.assertFalse(result["publisher_authenticated"])
        self.assertFalse(result["operational_authorization"])

    def test_no_external_digest(self):
        self.assertFalse(verify(self.root,VERSION)["external_digest_matched"])

    def test_tampered_file(self):
        (self.root/self.names[0]).write_bytes(b"changed")
        with self.assertRaises(ValueError):
            verify(self.root,VERSION)

    def test_manifest_mismatch(self):
        with self.assertRaises(ValueError):
            verify(self.root,VERSION,"0"*64)
        with self.assertRaises(ValueError):
            verify(self.root,VERSION,expected_source_commit="b"*40)

    def test_extra_file(self):
        (self.root/"extra.exe").write_bytes(b"inert")
        with self.assertRaises(ValueError):
            verify(self.root,VERSION)

    def test_path_traversal_manifest(self):
        self.manifest["artifacts"][0]["file"]="../outside"
        self.rewrite()
        with self.assertRaises(ValueError):
            verify(self.root,VERSION)

    def test_duplicate_entry(self):
        self.manifest["artifacts"][1]=self.manifest["artifacts"][0].copy()
        self.rewrite()
        with self.assertRaises(ValueError):
            verify(self.root,VERSION)

    def test_checksum_index_mismatch(self):
        (self.root/"SHA256SUMS").write_text("0"*64+"  manifest.json\n",encoding="ascii")
        with self.assertRaises(ValueError):
            verify(self.root,VERSION)
