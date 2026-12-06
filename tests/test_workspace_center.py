import tempfile
import unittest
from pathlib import Path
from obelisco.workspace_center import perform
from obelisco.history import History
from obelisco.workbench import execute

class WorkspaceCenterTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.workspace=self.root/"work"
        self.history=History(self.workspace/"results"/"history.sqlite3")
        self.key=self.history.add(execute("plan"))

    def test_history(self):
        self.assertEqual(perform("history",self.workspace)["reports"][0]["id"],self.key)

    def test_export(self):
        dest=self.root/"report.json"
        result=perform("export",self.workspace,target=str(dest),key=self.key,confirmed=True)
        self.assertEqual(result["report_id"],self.key)
        self.assertTrue(dest.is_file())
        with self.assertRaises(FileExistsError):
            perform("export",self.workspace,target=str(dest),key=self.key,confirmed=True)

    def test_confirmation(self):
        with self.assertRaises(ValueError):
            perform("backup",self.workspace,target=str(self.root/"backup.json"))
        self.assertFalse((self.root/"backup.json").exists())

    def test_export_inside_workspace(self):
        with self.assertRaises(ValueError):
            perform("export",self.workspace,target=str(self.workspace/"report.json"),key=self.key,confirmed=True)

    def test_backup_restore(self):
        file=str(self.root/"backup.json")
        target=str(self.root/"restore")
        perform("backup",self.workspace,target=file,confirmed=True)
        self.assertEqual(perform("inspect",self.workspace,source=file)["reports"],1)
        perform("restore",self.workspace,source=file,target=target,confirmed=True)
        self.assertEqual(History(Path(target)/"results"/"history.sqlite3").get(self.key),self.history.get(self.key))
