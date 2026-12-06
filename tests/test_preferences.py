import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from obelisco.preferences import load,save,path_for
from obelisco.analysis_cli import main

class PreferenceTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace=Path(temp.name)/"workspace"

    def test_readonly_defaults(self):
        self.assertEqual(load(self.workspace),{"schema":1,"initial_module":"hardware"})
        self.assertFalse(self.workspace.exists())

    def test_roundtrip(self):
        save(self.workspace,{"schema":1,"initial_module":"evidence"})
        self.assertEqual(load(self.workspace)["initial_module"],"evidence")
        save(self.workspace,{"schema":1,"initial_module":"market"})
        self.assertEqual(load(self.workspace)["initial_module"],"market")
        self.assertEqual(list(self.workspace.iterdir()),[path_for(self.workspace)])

    def test_invalid_preferences(self):
        for data in ({"schema":True,"initial_module":"hardware"},
                     {"schema":1,"initial_module":"mine"},
                     {"schema":1,"initial_module":"hardware","autostart":True}):
            with self.assertRaises(ValueError):
                save(self.workspace,data)
        self.assertFalse(self.workspace.exists())

    def test_corrupt_file_preserved_on_read(self):
        self.workspace.mkdir()
        path_for(self.workspace).write_bytes(b'{"schema":1,"schema":1}')
        with self.assertRaises(ValueError):
            load(self.workspace)
        self.assertEqual(path_for(self.workspace).read_bytes(),b'{"schema":1,"schema":1}')

    @patch("obelisco.launcher.launch",return_value=0)
    def test_explicit_launcher(self,launch):
        self.assertEqual(main(["--workspace",str(self.workspace),"launcher"]),0)
        launch.assert_called_once_with(self.workspace)
        self.assertFalse(self.workspace.exists())
