import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from obelisco.validation import strict_json, read_json
from obelisco.engine import load_config, run
from obelisco.safety import check, limits, stop
from obelisco.telemetry import JsonSensor, Sample, SensorError, sensor_from_config
from obelisco.history import History
from obelisco.workbench import execute
from obelisco.session import SessionLease

class HardeningTests(unittest.TestCase):
    def test_strict_json(self):
        for body in ('{"a":1,"a":2}', '{"a":{"b":1,"b":2}}', 'NaN', 'Infinity', '-Infinity', '1e999', '9'*65, '['*1500+']'*1500):
            with self.subTest(body=body[:30]), self.assertRaises(ValueError):
                strict_json(body)
        self.assertEqual(strict_json('{"a":1,"b":1.25}'), {"a":1,"b":1.25})

    def test_depth_limit_independent_of_interpreter(self):
        self.assertEqual(strict_json('"' + "["*100 + '"'), "["*100)
        self.assertEqual(strict_json(json.dumps({"quoted": '\"[{}]' })), {"quoted": '\"[{}]'})
        strict_json("["*64 + "0" + "]"*64)
        with self.assertRaisesRegex(ValueError, "Profundidad"):
            strict_json("["*65 + "0" + "]"*65)

    def test_file_bound(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.json"
            p.write_bytes(b" " * 100 + b"{}")
            with self.assertRaises(ValueError):
                read_json(p, 100)
            with self.assertRaises(ValueError):
                read_json(d, 100)

    def test_config_rejects_extra_keys(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"config.json"
            for body in ('{"seed":"not accepted"}','{"binary":"a","binary":"b"}'):
                p.write_text(body)
                with self.assertRaises(ValueError):
                    load_config(p)

    def test_sample_nonfinite_and_type(self):
        for sample in (Sample(float("nan")),Sample(float("inf")),Sample(True),Sample(40,float("nan")),Sample(40,-1)):
            with self.subTest(sample=sample), self.assertRaises(SensorError):
                check(sample,75)

    def test_sensor_bounds_and_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"sensor.json"
            for body in ('{"timestamp":100,"temperature_c":50,"temperature_c":40}',
                         '{"timestamp":100,"temperature_c":50,"extra":1}',
                         '{"timestamp":100,"temperature_c":50}'+" "*8192):
                p.write_text(body)
                with self.assertRaises(SensorError):
                    JsonSensor(p,clock=lambda:100).read()

    def test_sensor_clock_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"sensor.json"
            p.write_text('{"timestamp":100,"temperature_c":50}')
            with self.assertRaises(SensorError):
                JsonSensor(p,clock=lambda:float("nan")).read()

    def test_unknown_safety_fields(self):
        with self.assertRaises(SensorError):
            limits({"safety":{"max_temperature":75}})
        with self.assertRaises(SensorError):
            sensor_from_config({"sensor":{"type":"linux","typo":1}})

    @patch("obelisco.engine.subprocess.Popen")
    def test_direct_call_strict_types(self,popen):
        for threads,seconds,mining in ((True,30,False),(1.0,30,False),(1,30.5,False),(1,30,1)):
            with self.subTest(threads=threads,seconds=seconds,mining=mining), self.assertRaises(ValueError):
                run({},threads,seconds,mining=mining,confirm=True)
        popen.assert_not_called()

    @patch("obelisco.engine.SessionLog")
    @patch("obelisco.engine.checked_binary",return_value="unused")
    @patch("obelisco.engine.sensor_from_config")
    @patch("obelisco.engine.subprocess.Popen")
    def test_second_preflight_blocks_launch(self,popen,sensor,binary,log):
        sensor.return_value.read.side_effect=[Sample(50),Sample(80)]
        with tempfile.TemporaryDirectory() as d:
            with patch("obelisco.session.SessionLease", return_value=SessionLease(Path(d)/"session.lock")):
                with self.assertRaises(SensorError):
                    run({},1,30,confirm=True)
        popen.assert_not_called()
        log.return_value.close.assert_called_once()

    def test_stop_exit_race(self):
        process=Mock()
        process.poll.return_value=None
        process.terminate.side_effect=ProcessLookupError()
        stop(process)
        process.wait.assert_called_once_with(timeout=3)

    def test_history_schema_even_with_matching_digest(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"db.sqlite3"
            history=History(path)
            key=history.add(execute("plan"))
            payload=json.dumps({"task":"mine","operational_authorization":True})
            with sqlite3.connect(path) as db:
                db.execute("UPDATE reports SET payload=?,digest=? WHERE id=?",
                           (payload,hashlib.sha256(payload.encode()).hexdigest(),key))
            with self.assertRaises(ValueError):
                history.get(key)
