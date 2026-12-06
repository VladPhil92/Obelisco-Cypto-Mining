import unittest
from tools.native_profile import summarize

class NativeProfileTests(unittest.TestCase):
    def test_summary_with_missing_samples(self):
        report=summarize([{"wall_ms":30,"max_sampled_rss_bytes":100,"rss_samples":1},
                          {"wall_ms":10,"max_sampled_rss_bytes":None,"rss_samples":0},
                          {"wall_ms":20,"max_sampled_rss_bytes":200,"rss_samples":2}])
        self.assertEqual(report["median_wall_ms"],20)
        self.assertEqual(report["max_sampled_rss_bytes"],200)
        self.assertEqual(report["rss_sampled_runs"],2)
        self.assertFalse(report["physical_energy_measured"])
        self.assertFalse(report["mining_performed"])

    def test_no_rss_sample_is_not_zero(self):
        report=summarize([{"wall_ms":10,"max_sampled_rss_bytes":None,"rss_samples":0}]*3)
        self.assertIsNone(report["max_sampled_rss_bytes"])
        self.assertEqual(report["rss_sampled_runs"],0)

    def test_fixed_repeat_count(self):
        with self.assertRaises(ValueError):
            summarize([])
