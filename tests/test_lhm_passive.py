import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tools.lhm_passive import evaluate, offset, snapshot


class PassiveLHMTests(unittest.TestCase):
    def setUp(self):
        self.ids = ["", "/intelcpu/0/temperature/0", "/intelcpu/0/temperature/8", "/intelcpu/0/power/0"]
        self.names = ["Time", "Core Max", "CPU Package", "CPU Package"]
        self.lines = ["12/06/2026 11:37:00,57,58,7",
                      "12/06/2026 11:37:01,76,79,8",
                      "12/06/2026 11:37:02,58,57,6"]
        self.tz = offset("-05:00")
        self.now = datetime(2026, 12, 6, 16, 37, 3, tzinfo=timezone.utc)

    def review(self, lines=None):
        return evaluate(self.ids, self.names, self.lines if lines is None else lines, self.tz, self.now)

    def test_peak_and_power_scope(self):
        r = self.review()
        self.assertEqual(r["observed_peak_c"], 79)
        self.assertTrue(r["provisional_75c_threshold_reached"])
        self.assertIsNone(r["wall_watts"])
        self.assertFalse(r["operational_authorization"])

    def test_invalid_rows(self):
        for last in ("12/06/2026 11:37:01,58,57,6", "12/06/2026 11:37:04,58,57,6",
                     "12/06/2026 11:37:02,58,nan,6", "12/06/2026 11:37:02,58,57",
                     "12/06/2026 11:37:02,58,57,-1"):
            with self.subTest(last=last), self.assertRaises(ValueError):
                self.review(self.lines[:2] + [last])

    def test_stale_and_wrong_offset(self):
        with self.assertRaises(ValueError):
            evaluate(self.ids, self.names, self.lines, offset("+00:00"), self.now)
        with self.assertRaises(ValueError):
            evaluate(self.ids, self.names, self.lines, self.tz, self.now.replace(minute=38))

    def test_mapped_sensor_identity(self):
        self.names[2] = "Core Average"
        with self.assertRaises(ValueError):
            self.review()

    def test_snapshot_requires_complete_final_row(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "sample.csv"
            body = "\n".join([",".join(self.ids), ",".join(self.names)] + self.lines)
            p.write_text(body + "\n", encoding="utf-8")
            self.assertEqual(snapshot(p), (self.ids, self.names, self.lines))
            p.write_text(body, encoding="utf-8")
            with self.assertRaises(ValueError):
                snapshot(p)
