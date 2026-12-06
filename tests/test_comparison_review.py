import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from obelisco import comparison_review as c
from obelisco.analysis_cli import main


class ComparisonReviewTests(unittest.TestCase):
    def test_synthetic_balanced_complete(self):
        r=c.load()
        self.assertEqual(r["complete_pairs"],12)
        self.assertEqual(r["review_status"],"declared_criteria_met")
        self.assertAlmostEqual(r["statistics"]["paired_statistics"]["median_gain_pct"],25)
        self.assertEqual(r["pairs"][1]["planned_order"],["candidate","baseline"])
        self.assertFalse(r["operational_authorization"])
        self.assertFalse(r["physical_hardware_validated"])
        self.assertIsNone(r["hardware_recommendation"])

    def test_blank_is_not_run(self):
        r=c.analyze(c.template())
        self.assertEqual(r["complete_pairs"],0)
        self.assertIsNone(r["statistics"])
        self.assertIn("protocol_incomplete",r["blockers"])

    def test_protocol_digest_and_early_registration(self):
        data=c.example()
        data["protocol"]["min_gain_pct"]=1
        with self.assertRaises(ValueError):
            c.analyze(data)
        data=c.example()
        data["protocol"]["registered_utc"]="2026-01-03T00:00:00Z"
        data["protocol_sha256"]=c.protocol_digest(data["protocol"])
        self.assertIn("P01:baseline:protocol_not_prior_to_observation",c.analyze(data)["blockers"])

    def test_order_missing_and_overlap(self):
        data=c.example()
        data["pairs"].pop()
        with self.assertRaises(ValueError):
            c.analyze(data)
        data=c.example()
        data["pairs"][0]["observations"].reverse()
        with self.assertRaises(ValueError):
            c.analyze(data)
        data=c.example()
        data["pairs"][0]["observations"][1]["started_at_utc"]="2026-01-02T00:01:00Z"
        with self.assertRaises(ValueError):
            c.analyze(data)

    def test_safety_stop_retained_and_blocks_later_trials(self):
        data=c.example()
        row=c.blank("baseline")
        row["status"]="safety_stop"
        data["pairs"][0]["observations"][0]=row
        r=c.analyze(data)
        self.assertIn("P01:baseline:safety_stop",r["blockers"])
        self.assertIn("P01:candidate:observation_after_safety_stop",r["blockers"])
        self.assertIsNone(r["statistics"])

    def test_limits_and_conditions_fail_closed(self):
        data=c.example()
        row=data["pairs"][0]["observations"][0]
        row["peak_temp_c"]=69
        row["wall_joules"]=12000
        row["conditions"]["same_hardware"]=None
        r=c.analyze(data)
        for key in ("declared_peak_limit","declared_mean_power_limit","condition_not_confirmed_same_hardware"):
            self.assertIn("P01:baseline:"+key,r["blockers"])
        self.assertIsNone(r["statistics"])

    def test_gain_and_throughput_floor(self):
        data=c.example()
        data["pairs"][0]["observations"][1]["hashes"]=90000
        r=c.analyze(data)
        self.assertIn("P01:throughput_floor_not_met",r["blockers"])
        self.assertIn("P01:conservative_gain_target_not_met",r["blockers"])
        self.assertEqual(r["evidence_blockers"],[])
        self.assertIsNotNone(r["statistics"])
        self.assertNotEqual(r["review_status"],"declared_criteria_met")
        self.assertFalse(r["operational_authorization"])

    def test_repeated_evidence_reference(self):
        data=c.example()
        rows=data["pairs"][0]["observations"]
        rows[1]["evidence_sha256"]=rows[0]["evidence_sha256"]
        self.assertIn("P01:candidate:evidence_reference_reused",c.analyze(data)["blockers"])

    def test_cli_blank_and_import_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/"comparison.local.json"
            path.write_text(json.dumps(c.template()),encoding="utf-8")
            out=io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["--workspace",str(root/"absent"),"comparison-review","--input",str(path)]),0)
            self.assertEqual(len(json.loads(out.getvalue())["input_sha256"]),64)
            self.assertFalse((root/"absent").exists())
            out=io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["comparison-template"]),0)
            self.assertEqual(json.loads(out.getvalue()),c.template())
            with self.assertRaises(SystemExit):
                main(["comparison-review"])
