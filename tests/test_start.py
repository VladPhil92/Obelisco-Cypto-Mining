import unittest
from unittest.mock import patch
from obelisco.analysis_cli import main

class StartTests(unittest.TestCase):
    @patch("obelisco.web.serve",return_value=0)
    @patch("obelisco.analysis_cli.initialize")
    @patch("obelisco.analysis_cli.assess",return_value={"static_asset_budget_pass":True})
    def test_explicit_start(self,assess,initialize,serve):
        self.assertEqual(main(["--workspace","example","start","--port","0"]),0)
        initialize.assert_called_once()
        serve.assert_called_once_with(initialize.call_args.args[0],0)

    @patch("obelisco.web.serve")
    @patch("obelisco.analysis_cli.initialize")
    def test_invalid_port(self,initialize,serve):
        self.assertEqual(main(["start","--port","1"]),2)
        initialize.assert_not_called()
        serve.assert_not_called()

    @patch("obelisco.web.serve")
    @patch("obelisco.analysis_cli.initialize")
    @patch("obelisco.analysis_cli.assess",return_value={"static_asset_budget_pass":False})
    def test_missing_assets(self,assess,initialize,serve):
        self.assertEqual(main(["start"]),2)
        initialize.assert_not_called()
        serve.assert_not_called()
