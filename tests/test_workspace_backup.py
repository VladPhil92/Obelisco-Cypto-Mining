import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from obelisco import workspace_backup
from obelisco.history import History
from obelisco.preferences import save,load
from obelisco.workbench import execute
from obelisco.workspace_backup import export,restore,inspect,check,collect,validate

class BackupTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.workspace=self.root/"workspace"
        self.workspace.mkdir()
        (self.workspace/"experiments").mkdir()
        (self.workspace/"experiments"/"sample.csv").write_bytes(b"a,b\n1,2\n")
        (self.workspace/"private.txt").write_bytes(b"not included")
        self.history=History(self.workspace/"results"/"history.sqlite3")
        self.key=self.history.add(execute("plan"))
        save(self.workspace,{"schema":1,"initial_module":"evidence"})
        self.backup=self.root/"backup.json"
        self.target=self.root/"recovered"

    def test_roundtrip(self):
        report=export(self.workspace,self.backup)
        self.assertEqual(report["reports"],1)
        self.assertEqual(inspect(self.backup)["backup_sha256"],report["sha256"])
        restore(self.backup,self.target)
        self.assertEqual(History(self.target/"results"/"history.sqlite3").get(self.key),self.history.get(self.key))
        self.assertEqual(load(self.target),load(self.workspace))
        self.assertEqual((self.target/"experiments"/"sample.csv").read_bytes(),b"a,b\n1,2\n")
        self.assertFalse((self.target/"private.txt").exists())
        self.assertEqual(check(self.target)["reports_checked"],1)

    def test_no_overwrite(self):
        export(self.workspace,self.backup)
        with self.assertRaises(FileExistsError):
            export(self.workspace,self.backup)
        self.target.mkdir()
        with self.assertRaises(FileExistsError):
            restore(self.backup,self.target)
        self.assertEqual(list(self.target.iterdir()),[])

    def test_tampered_envelope(self):
        export(self.workspace,self.backup)
        obj=json.loads(self.backup.read_text(encoding="utf-8"))
        obj["sha256"]="0"*64
        self.backup.write_text(json.dumps(obj),encoding="utf-8")
        with self.assertRaises(ValueError):
            restore(self.backup,self.target)
        self.assertFalse(self.target.exists())

    def test_path_and_case_collision(self):
        data=collect(self.workspace)
        for name in ("../escape.json","CON.json","SAMPLE.csv"):
            entry=dict(data["experiments"][0],name=name)
            with self.assertRaises(ValueError):
                validate(dict(data,experiments=[*data["experiments"],entry]))

    def test_corrupted_history_blocks_export(self):
        with sqlite3.connect(self.history.path) as db:
            db.execute("UPDATE reports SET digest=?",("0"*64,))
        with self.assertRaises(ValueError):
            export(self.workspace,self.backup)
        self.assertFalse(self.backup.exists())

    def test_unknown_schema_rejected(self):
        with sqlite3.connect(self.history.path) as db:
            db.execute("PRAGMA user_version=2")
        with self.assertRaises(ValueError):
            check(self.workspace)

    def test_empty_history_readonly(self):
        empty=self.root/"empty"
        empty.mkdir()
        self.assertEqual(check(empty)["integrity"],"not_present")
        self.assertEqual(list(empty.iterdir()),[])

    def test_inside_workspace_rejected(self):
        with self.assertRaises(ValueError):
            export(self.workspace,self.workspace/"backup.json")

    def test_duplicate_history_rejected(self):
        data=collect(self.workspace)
        data["history"].append(data["history"][0])
        with self.assertRaises(ValueError):
            validate(data)


    def test_history_rejects_missing_primary_key(self):
        with sqlite3.connect(self.history.path) as db:
            db.execute("ALTER TABLE reports RENAME TO original")
            db.execute("CREATE TABLE reports AS SELECT * FROM original")
            db.execute("DROP TABLE original")
        with self.assertRaisesRegex(ValueError,"Columnas"):
            check(self.workspace)

    def test_combined_budget_before_history_load(self):
        with self.assertRaisesRegex(ValueError,"Historial fuera de límites"):
            workspace_backup.read_history(self.workspace,0)

    def test_incremental_decoded_limit(self):
        data=collect(self.workspace)
        first=data["experiments"][0]
        data["experiments"].append(dict(first,name="second.csv"))
        data["history"]=None
        with patch.object(workspace_backup,"MAX_TOTAL",len(b"a,b\n1,2\n")):
            with self.assertRaisesRegex(ValueError,"Copia fuera de límites"):
                validate(data)
