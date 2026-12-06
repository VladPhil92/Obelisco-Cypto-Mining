import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from tools.delivery import tree_inventory
from tools.delivery_gui import perform
from obelisco import __version__

class DeliveryGuiTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root=Path(temp.name)
        self.source=root/"source"
        self.source.mkdir()
        (self.source/("Obelisco.exe" if os.name=="nt" else "Obelisco")).write_bytes(b"inert")
        (self.source/"START_HERE.txt").write_bytes(b"guide")
        self.parent=root/"programs"
        self.parent.mkdir()
        self.inv=root/"native-inventory.json"
        self.inv.write_text(json.dumps({"schema":1,"scope":"generated_file_inventory_not_sbom",
                                       "entries":tree_inventory(self.source)}),encoding="utf-8")
        self.sha=hashlib.sha256(self.inv.read_bytes()).hexdigest()
        self.target=self.parent/("Obelisco-"+__version__)

    def call(self,action,confirmed=False,digest=None):
        return perform(action,str(self.source),str(self.parent),str(self.inv),
                       self.sha if digest is None else digest,confirmed)

    def test_verify_does_not_install(self):
        self.assertTrue(self.call("verify").startswith("Integridad comprobada:"))
        self.assertFalse(self.target.exists())

    def test_install_remove_confirmation(self):
        with self.assertRaises(ValueError):
            self.call("install")
        self.assertFalse(self.target.exists())
        self.assertTrue(self.call("install",True).startswith("Instalación verificada:"))
        with self.assertRaises(ValueError):
            self.call("remove")
        self.assertTrue(self.target.is_dir())
        self.assertTrue(self.call("remove",True).startswith("Archivos verificados eliminados."))
        self.assertFalse(self.target.exists())

    def test_bad_digest_blocks_install(self):
        with self.assertRaises(ValueError):
            self.call("install",True,"0"*64)
        self.assertFalse(self.target.exists())

    def test_blank_paths_rejected(self):
        with self.assertRaises(ValueError):
            perform("verify","",str(self.parent),str(self.inv),self.sha)
        with self.assertRaises(ValueError):
            perform("install",str(self.source),"",str(self.inv),self.sha,True)

    def test_unknown_operation_rejected(self):
        with self.assertRaises(ValueError):
            self.call("launch",True)

    def test_personal_file_blocks_removal(self):
        self.call("install",True)
        (self.target/"personal.txt").write_bytes(b"user")
        with self.assertRaises(ValueError):
            self.call("remove",True)
        self.assertEqual((self.target/"personal.txt").read_bytes(),b"user")
