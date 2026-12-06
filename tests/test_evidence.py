import copy
import json
import unittest
from pathlib import Path
from obelisco.evidence import evaluate, median_interval
from obelisco.workbench import execute

FIXTURE=Path("experiments/evidence_synthetic.json")

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_complete_synthetic(self):
        r=execute("evidence",FIXTURE)["result"]
        self.assertTrue(r["complete_declared_dataset"])
        self.assertEqual(r["comparable_pairs"],12)
        self.assertFalse(r["physical_hardware_validated"])
        self.assertFalse(r["operational_authorization"])
        self.assertIsNone(r["realized_profit_cop"])
        self.assertIsNone(r["hardware_recommendation"])
        self.assertAlmostEqual(r["electricity_costs"]["baseline"]["declared_electricity_cop"],18)
        self.assertGreater(r["statistics"]["median_gain_pct"],0)

    def test_order_statistic_coverage(self):
        r=median_interval(list(range(12)))
        self.assertGreaterEqual(r["nominal_coverage"],.95)
        self.assertEqual((r["lower"],r["upper"]),(2,9))

    def test_missing_suppresses_aggregate(self):
        self.data["pairs"].pop()
        r=evaluate(self.data)
        self.assertFalse(r["complete_declared_dataset"])
        self.assertIsNone(r["statistics"])
        self.assertIsNone(r["electricity_costs"])
        self.assertEqual(r["blockers"],[{"block":12,"reason":"missing_pair"}])

    def test_failed_suppresses_aggregate(self):
        self.data["pairs"][0]["candidate"]={"status":"safety_stop","seconds":None,"hashes":None,"wall_joules":None,"peak_temp_c":None}
        r=evaluate(self.data)
        self.assertIsNone(r["statistics"])
        self.assertEqual(r["blockers"][0]["reason"],"interrupted_or_failed")

    def test_mismatch_suppresses_aggregate(self):
        self.data["pairs"][0]["candidate"]["seconds"]=70
        r=evaluate(self.data)
        self.assertIsNone(r["statistics"])
        self.assertEqual(r["blockers"][0]["reason"],"unmatched_windows")

    def test_uncertainty_monotone(self):
        a=evaluate(self.data)["statistics"]
        self.data["protocol"]["relative_energy_error"]=.2
        b=evaluate(self.data)["statistics"]
        self.assertLess(b["measurement_error_envelope_pct"][0],a["measurement_error_envelope_pct"][0])
        self.assertGreater(b["measurement_error_envelope_pct"][1],a["measurement_error_envelope_pct"][1])
        self.assertGreaterEqual(b["one_sided_sign_p"],a["one_sided_sign_p"])

    def test_reject_duplicate_and_invalid(self):
        for key,value in (("hashes",True),("wall_joules",0),("seconds",float("inf"))):
            d=copy.deepcopy(self.data)
            d["pairs"][0]["baseline"][key]=value
            with self.assertRaises(ValueError):
                evaluate(d)
        self.data["pairs"][1]["block"]=1
        with self.assertRaises(ValueError):
            evaluate(self.data)

    def test_imported_is_not_verified(self):
        self.data["source"]="operator_imported"
        r=evaluate(self.data)
        self.assertFalse(r["protocol_verified"])
        self.assertFalse(r["physical_hardware_validated"])
        self.assertFalse(r["independent_review_completed"])
