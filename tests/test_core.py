import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from obelisco.economics import estimate
from obelisco.engine import miner_config, run, checked_binary
from obelisco.optimizer import rank
from obelisco.hardware import scan


class CoreTests(unittest.TestCase):
    def test_energy(self):
        result = estimate(5000, 65, 12, 900, 5e9, 800000)
        self.assertAlmostEqual(result["monthly_kwh"], 23.4)
        self.assertAlmostEqual(result["monthly_electricity_cop"], 21060)
        self.assertAlmostEqual(result["expected_xmr_before_fees"], 0.00648)

    def test_invalid(self):
        for hours in (-1, 25, float("nan")):
            with self.assertRaises(ValueError):
                estimate(100, 50, hours, 900, 1e9, 800000)

    def test_scan(self):
        self.assertGreaterEqual(scan()["logical_cpus"], 1)

    def test_rank(self):
        rows = rank("experiments/example.csv")
        self.assertEqual(rows[0]["threads"], 2)

    @patch("obelisco.engine.subprocess.Popen")
    def test_consent(self, popen):
        with self.assertRaises(ValueError):
            run({}, 1, 30)
        popen.assert_not_called()

    def test_offline_config(self):
        cfg = miner_config({}, 1, False)
        self.assertEqual(cfg["pools"], [])
        self.assertFalse(cfg["http"]["enabled"])
        self.assertFalse(cfg["randomx"]["wrmsr"])

    def test_mining_requires_settings(self):
        with self.assertRaises(ValueError):
            miner_config({}, 1, True)

    def test_checksum_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test"
            path.write_bytes(b"not a miner")
            with self.assertRaises(ValueError):
                checked_binary({"binary": str(path), "sha256": "0" * 64})

    def test_duration(self):
        with self.assertRaises(ValueError):
            run({}, 1, 1801, confirm=True)


if __name__ == "__main__":
    unittest.main()
