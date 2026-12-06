import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from obelisco.engine import load_config, miner_config, run


class PoolCredentialBoundaryTests(unittest.TestCase):
    def test_legacy_public_placeholder_and_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"config.json"
            for config in ({},{"password":"x"}):
                path.write_text(json.dumps(config),encoding="utf-8")
                self.assertEqual(load_config(path),config)
                self.assertEqual(miner_config(config,1,False)["pools"],[])

    def test_only_literal_public_placeholder_reaches_pool_settings(self):
        config={"pool":"example.invalid:443","wallet":"4"+"A"*94,"tls_fingerprint":"a"*64}
        for extra in ({},{"password":"x"}):
            settings=miner_config(dict(config,**extra),1,True)
            self.assertEqual(settings["pools"][0]["pass"],"x")
            self.assertTrue(settings["pools"][0]["tls"])
            self.assertFalse(settings["autosave"])

    def test_reject_other_values_before_binary_checks_or_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"config.json"
            for value in ("synthetic-secret-example","X","",None,True,123,["x"],{"x":1}):
                config={"password":value}
                path.write_text(json.dumps(config),encoding="utf-8")
                with self.subTest(value=value):
                    with self.assertRaises(ValueError):
                        load_config(path)
                    for mining in (False,True):
                        with patch("obelisco.engine.checked_binary") as binary, patch("obelisco.engine.subprocess.Popen") as popen:
                            with self.assertRaises(ValueError) as exc:
                                run(config,1,10,mining=mining,confirm=True)
                            self.assertNotIn("synthetic-secret-example",str(exc.exception))
                            binary.assert_not_called()
                            popen.assert_not_called()
