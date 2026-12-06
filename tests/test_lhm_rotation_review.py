import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tools.lhm_rotation_review import parse_csv, review, scan_directory
from tools.lhm_passive import offset


class RotationReviewTests(unittest.TestCase):
    def setUp(self):
        self.tz = offset("-05:00")
        self.t = datetime(2026, 12, 6, 11, 50, tzinfo=self.tz)
        self.now = self.t.astimezone(timezone.utc) + timedelta(seconds=4)
        self.header = (",/intelcpu/0/temperature/0,/intelcpu/0/temperature/8,/intelcpu/0/power/0,/ram/data/1\n"
                       "Time,Core Max,CPU Package,CPU Package,Memory Available\n")

    def body(self, rows):
        return (self.header + "\n".join(rows) + "\n").encode()

    def test_duplicate_keeps_adverse_values(self):
        r = review([(self.t, 97, 20, .55), (self.t, 51, 5, 4),
                    (self.t + timedelta(seconds=2), 52, 6, 4)], self.now)
        self.assertEqual(r["peak_temperature_c"], 97)
        self.assertEqual(r["minimum_reported_available_memory_gib"], .55)
        self.assertEqual(r["duplicate_rows"], 1)
        self.assertEqual(r["missing_seconds"], 1)
        self.assertFalse(r["operational_authorization"])

    def test_reject_wrong_sensor_and_nonfinite(self):
        row = "12/06/2026 11:50:00,60,61,8,1"
        for data in (self.body([row]).replace(b"/ram/data/1", b"/vram/data/3"),
                     self.body([row.replace(",1", ",nan")]), self.body([row])[:-1]):
            with self.subTest(data=data), self.assertRaises(ValueError):
                parse_csv(data, self.tz)

    def test_rotation_no_single_file_minimum(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for i in range(3):
                (root / f"LibreHardwareMonitorLog-2026-12-06-{i}.csv").write_bytes(
                    self.body([f"12/06/2026 11:50:0{i},60,61,8,1"]))
            r = scan_directory(root, self.tz, self.now)
            self.assertEqual(r["files_reviewed"], 3)
            self.assertEqual(r["unique_seconds"], 3)
            self.assertIn("provisional_memory_margin_not_met", r["diagnostic_flags"])
            self.assertIsNone(r["wall_watts"])

    def test_even_clean_history_does_not_authorize(self):
        points = [(self.t + timedelta(seconds=i), 50, 5, 4) for i in range(60)]
        r = review(points, self.t + timedelta(seconds=60))
        self.assertEqual(r["diagnostic_flags"], [])
        self.assertFalse(r["operational_authorization"])
