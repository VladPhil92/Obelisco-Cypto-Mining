import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from obelisco import instrumentation as ins
from obelisco import hardware

def meter():
    return {"schema":1,"source":"operator_declared_external_meter","scope":"whole_system_wall",
            "started_at_utc":"2026-12-06T12:00:00Z","ended_at_utc":"2026-12-06T12:10:00Z",
            "energy_wh":5,"temperature_c":23,"temperature_location":"ambient"}

class InstrumentationTests(unittest.TestCase):
    def test_declared_energy_calculation(self):
        result=ins.meter_record(meter())
        self.assertEqual(result["calculated_mean_wall_watts"],30)
        self.assertFalse(result["independently_verified"])

    def test_invalid_meter_fields(self):
        for change in ({"schema":True},{"energy_wh":True},{"energy_wh":float("nan")},
                       {"energy_wh":-1},{"ended_at_utc":"2026-12-06T11:00:00Z"},
                       {"temperature_location":"unknown"},{"temperature_c":None},
                       {"extra":"invalid"}):
            with self.subTest(change=change),self.assertRaises(ValueError):
                ins.meter_record(dict(meter(),**change))

    def test_missing_temperature_is_unknown(self):
        result=ins.meter_record(dict(meter(),temperature_c=None,temperature_location=None))
        self.assertIsNone(result["declared_temperature_c"])

    def test_hwmon_known_driver_only(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for i,driver in enumerate(("coretemp","unknown")):
                p=root/("hwmon"+str(i))
                p.mkdir()
                (p/"name").write_text(driver)
                (p/"temp1_input").write_text("42000")
                (p/"temp1_label").write_text("Package id 0")
                (p/"temp2_input").write_text("999999")
            readings=ins.linux_temperatures(root)
            self.assertEqual(len(readings),1)
            self.assertEqual(readings[0]["value_c"],42)

    def test_drm_pci_ids(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            p=root/"card0"/"device"
            p.mkdir(parents=True)
            (p/"vendor").write_text("0x8086")
            (p/"device").write_text("0x1234")
            self.assertEqual(ins.linux_displays(root)[0]["label"],"0x8086:0x1234")

    def test_windows_missing_sensor_not_zero(self):
        with patch.object(ins.platform,"system",return_value="Windows"),patch.object(ins,"windows_displays",return_value=[]):
            result=ins.snapshot()
        self.assertEqual(result["temperature_status"],"unavailable")
        self.assertIsNone(result["wall_power_watts"])
        self.assertEqual(result["cpu_temperature_channels"],[])

    def test_report_external_provenance(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"meter.json"
            path.write_text(json.dumps(meter()),encoding="utf-8")
            result=ins.report(path)
            self.assertEqual(len(result["external_meter"]["input_sha256"]),64)
            self.assertFalse(result["physical_energy_measured"])
            self.assertFalse(result["operational_authorization"])
            self.assertFalse(result["mining_performed"])

    def test_windows_cpu_name_fallback(self):
        with patch.object(hardware.platform,"system",return_value="Windows"),patch.object(ins,"windows_cpu_name",return_value="Test CPU"):
            # sysconf path is mocked so the Windows registry-name behavior is testable on Linux.
            with patch.object(hardware.os,"sysconf",return_value=1,create=True),patch.object(hardware.Path,"read_text",side_effect=OSError):
                self.assertEqual(hardware.scan()["cpu"],"Test CPU")

    def test_duplicate_json_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"meter.json"
            path.write_text('{"schema":1,"schema":1}',encoding="utf-8")
            with self.assertRaises(ValueError):
                ins.report(path)
