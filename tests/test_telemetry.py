import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from obelisco.telemetry import LinuxSensor, JsonSensor, Sample, SensorError, SessionLog
from obelisco.safety import check, limits, supervise
from obelisco.engine import run

class TelemetryTests(unittest.TestCase):
    def test_linux_max_and_failure(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d)/"a", Path(d)/"b"
            a.write_text("45000")
            b.write_text("60000")
            sensor = LinuxSensor([a, b])
            self.assertEqual(sensor.read(), Sample(60))
            b.unlink()
            with self.assertRaises(SensorError):
                sensor.read()

    def test_json_fresh_stale_and_power(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"sensor.json"
            p.write_text(json.dumps({"timestamp": 100, "temperature_c": 55, "wall_watts": 80}))
            self.assertEqual(JsonSensor(p, clock=lambda: 102).read(), Sample(55, 80))
            with self.assertRaises(SensorError):
                JsonSensor(p, clock=lambda: 120).read()

    def test_invalid_reading(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"sensor.json"
            p.write_text('{"timestamp":100,"temperature_c":true}')
            with self.assertRaises(SensorError):
                JsonSensor(p, clock=lambda: 100).read()

    def test_thresholds(self):
        for sample, power in [(Sample(75), None), (Sample(50), 100), (Sample(50, 100), 100)]:
            with self.assertRaises(SensorError):
                check(sample, 75, power)
        check(Sample(74, 99), 75, 100)

    def test_invalid_limits(self):
        with self.assertRaises(SensorError):
            limits({"safety": {"max_temperature_c": 100}})

    def test_csv_unknown(self):
        with tempfile.TemporaryDirectory() as d:
            log = SessionLog(d, 2, "benchmark", 30)
            log.record(0, Sample(50))
            log.record(2, Sample(55, 65))
            log.close()
            with log.path.open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(rows[0]["wall_watts"], "")
            self.assertEqual(float(rows[1]["incremental_watts"]), 35)

    def test_supervisor_hot(self):
        process, sensor, log = Mock(), Mock(), Mock()
        process.poll.return_value = None
        sensor.read.return_value = Sample(80)
        self.assertEqual(supervise(process, sensor, log, 10, 75, 2), 3)
        process.terminate.assert_called_once()

    def test_supervisor_sensor_failure(self):
        process, sensor, log = Mock(), Mock(), Mock()
        process.poll.return_value = None
        sensor.read.side_effect = SensorError("missing")
        self.assertEqual(supervise(process, sensor, log, 10, 75, 2), 3)
        process.terminate.assert_called_once()

    def test_supervisor_log_failure(self):
        process, sensor, log = Mock(), Mock(), Mock()
        process.poll.return_value = None
        sensor.read.return_value = Sample(50)
        log.record.side_effect = OSError("disk full")
        with self.assertRaises(OSError):
            supervise(process, sensor, log, 10, 75, 2)
        process.terminate.assert_called_once()

    @patch("obelisco.engine.subprocess.Popen")
    @patch("obelisco.engine.sensor_from_config")
    @patch("obelisco.engine.checked_binary", return_value="unused")
    def test_preflight_blocks_launch(self, binary, sensor, popen):
        sensor.side_effect = SensorError("missing")
        with self.assertRaises(SensorError):
            run({}, 1, 30, confirm=True)
        popen.assert_not_called()
