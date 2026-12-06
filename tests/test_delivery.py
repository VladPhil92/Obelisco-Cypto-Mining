import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from tools.delivery import tree_inventory,read_inventory,install,remove,verify

VERSION="1.0.0rc9"

class DeliveryTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.source=self.root/"source"
        self.source.mkdir()
        (self.source/("Obelisco.exe" if os.name=="nt" else "Obelisco")).write_bytes(b"inert")
        (self.source/"START_HERE.txt").write_bytes(b"guide")
        (self.source/"_internal").mkdir()
        (self.source/"_internal"/"data").write_bytes(b"fixture")
        self.parent=self.root/"programs"
        self.parent.mkdir()
        self.entries=tree_inventory(self.source)

    def test_install_remove_preserves_workspace(self):
        workspace=self.root/"workspace"
        workspace.mkdir()
        (workspace/"user.json").write_bytes(b"user")
        target=Path(install(self.source,self.parent,VERSION,self.entries)["installed"])
        self.assertEqual(verify(target,self.entries),self.entries)
        result=remove(self.parent,VERSION,self.entries)
        self.assertTrue(result["program_files_removed"])
        self.assertFalse(target.exists())
        self.assertEqual((workspace/"user.json").read_bytes(),b"user")

    def test_existing_destination_preserved(self):
        target=self.parent/("Obelisco-"+VERSION)
        target.mkdir()
        (target/"user.txt").write_bytes(b"user")
        with self.assertRaises(FileExistsError):
            install(self.source,self.parent,VERSION,self.entries)
        self.assertEqual((target/"user.txt").read_bytes(),b"user")

    def test_modified_file_blocks_removal(self):
        target=Path(install(self.source,self.parent,VERSION,self.entries)["installed"])
        (target/"START_HERE.txt").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            remove(self.parent,VERSION,self.entries)
        self.assertTrue((target/"_internal"/"data").exists())

    def test_unexpected_file_blocks_removal(self):
        target=Path(install(self.source,self.parent,VERSION,self.entries)["installed"])
        (target/"personal.txt").write_bytes(b"user")
        with self.assertRaises(ValueError):
            remove(self.parent,VERSION,self.entries)
        self.assertEqual((target/"personal.txt").read_bytes(),b"user")

    def test_invalid_version_and_source_overlap(self):
        with self.assertRaises(ValueError):
            install(self.source,self.parent,"../bad",self.entries)
        with self.assertRaises(ValueError):
            install(self.source,self.source,VERSION,self.entries)

    def test_inventory_digest(self):
        path=self.root/"inventory.json"
        raw=json.dumps({"schema":1,"scope":"generated_file_inventory_not_sbom",
                        "entries":self.entries}).encode()
        path.write_bytes(raw)
        self.assertEqual(read_inventory(path,hashlib.sha256(raw).hexdigest()),self.entries)
        with self.assertRaises(ValueError):
            read_inventory(path,"0"*64)
