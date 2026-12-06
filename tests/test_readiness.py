import unittest
from obelisco.readiness import assess

class ReadinessTests(unittest.TestCase):
    def test_assets_budget(self):
        r=assess()
        self.assertTrue(r["static_asset_budget_pass"])
        self.assertLess(r["total_web_assets_bytes"],100*1024)
        self.assertFalse(r["operational_authorization"])
        self.assertFalse(r["physical_hardware_validated"])
        self.assertFalse(r["wallet_custody"])
