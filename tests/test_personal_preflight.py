import json
import unittest
from unittest.mock import patch
from tools import personal_preflight as p
from obelisco.telemetry import Sample, SensorError


class PersonalPreflightTests(unittest.TestCase):
    def setUp(self):
        fixtures={
            "scan":{"os":"Windows","architecture":"AMD64","cpu":"Synthetic CPU","logical_cpus":8,
                    "ram_gib":16,"suggested_initial_threads":2},
            "snapshot":{"display_adapters":[],"temperature_status":"unavailable"},
            "session_status":{"marker_present":False}
        }
        for name,value in fixtures.items():
            m=patch.object(p,name,return_value=value)
            m.start()
            self.addCleanup(m.stop)

    @patch("obelisco.engine.subprocess.Popen")
    @patch.object(p,"load_config")
    def test_no_config_no_execution(self,load,popen):
        r=p.inspect()
        self.assertEqual(r["checks"]["config"],"not_checked")
        self.assertFalse(r["operational_authorization"])
        load.assert_not_called()
        popen.assert_not_called()

    @patch.object(p,"load_config",side_effect=ValueError("private synthetic value"))
    def test_invalid_config_redacted(self,load):
        r=p.inspect("unused")
        self.assertEqual(r["checks"]["config"],"blocked")
        self.assertNotIn("private synthetic value",json.dumps(r))

    @patch("obelisco.engine.subprocess.Popen")
    @patch.object(p,"miner_config")
    @patch.object(p,"select_backend")
    @patch.object(p,"checked_binary")
    @patch.object(p,"sensor_from_config")
    @patch.object(p,"load_config",return_value={"wallet":"private synthetic value"})
    def test_configured_checks_no_execution(self,load,sensor,binary,backend,settings,popen):
        sensor.return_value.read.return_value=Sample(45,None)
        r=p.inspect("unused")
        self.assertEqual(r["checks"]["thermal_sample"],"pass")
        self.assertEqual(r["checks"]["binary_digest"],"pass")
        self.assertIsNone(r["configured_sensor_sample"]["wall_watts"])
        self.assertFalse(r["operational_authorization"])
        self.assertNotIn("private synthetic value",json.dumps(r))
        popen.assert_not_called()

    @patch.object(p,"miner_config")
    @patch.object(p,"select_backend")
    @patch.object(p,"checked_binary",side_effect=ValueError("bad hash"))
    @patch.object(p,"sensor_from_config")
    @patch.object(p,"load_config",return_value={})
    def test_fail_closed_diagnostic(self,load,sensor,binary,backend,settings):
        sensor.return_value.read.side_effect=SensorError("stale")
        p.session_status.return_value={"marker_present":True}
        r=p.inspect("unused")
        self.assertEqual(r["checks"]["binary_digest"],"blocked")
        self.assertEqual(r["checks"]["thermal_sample"],"blocked")
        self.assertEqual(r["checks"]["session_marker"],"blocked")
        self.assertIsNone(r["configured_sensor_sample"])
        self.assertFalse(r["operational_authorization"])
