import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from obelisco import physical_review as p
from obelisco.analysis_cli import main


class PhysicalReviewTests(unittest.TestCase):
    def test_example_conservative_bounds(self):
        r=p.load()
        self.assertEqual(r["review_status"],"declared_protocol_complete")
        self.assertEqual(r["completed_intervals"],3)
        study=r["completed_interval_study"]
        self.assertEqual(study["energy_wh"],15)
        self.assertEqual(study["covered_seconds"],1800)
        self.assertEqual(study["unobserved_gap_seconds"],600)
        self.assertEqual(study["mean_wall_watts"],30)
        self.assertAlmostEqual(study["energy_bounds_wh"][0],14.4)
        self.assertAlmostEqual(study["energy_bounds_wh"][1],15.6)
        self.assertLess(study["mean_wall_watts_bounds"][0],30)
        self.assertGreater(study["mean_wall_watts_bounds"][1],30)
        for key in ("calibration_verified","evidence_files_verified","physical_hardware_validated",
                    "physical_energy_measured","mining_performed","operational_authorization"):
            self.assertFalse(r[key])

    def test_empty_template_never_fabricates(self):
        data=p.template()
        r=p.analyze(data)
        self.assertEqual(r["review_status"],"incomplete")
        self.assertEqual(r["completed_intervals"],0)
        self.assertIsNone(r["measurement_study_input"])
        self.assertIsNone(r["completed_interval_study"])
        self.assertEqual(len(r["observations"]),3)

    def test_aborted_retained(self):
        data=p.example()
        row=data["observations"][1]
        row.update(status="aborted",reason="interrupted",measurement=None)
        r=p.analyze(data)
        self.assertEqual(r["review_status"],"incomplete")
        self.assertEqual(r["completed_intervals"],2)
        self.assertIn("B02:observation_not_completed",r["blockers"])

    def test_safety_concern_blocks_later_observations(self):
        data=p.example()
        data["observations"][0].update(status="aborted",reason="safety_concern",measurement=None)
        r=p.analyze(data)
        self.assertIn("B02:observation_after_safety_concern",r["blockers"])
        self.assertIn("B03:observation_after_safety_concern",r["blockers"])
        self.assertFalse(r["operational_authorization"])

    def test_no_missing_slot_or_reordering(self):
        data=p.example()
        data["observations"].pop()
        with self.assertRaises(ValueError):
            p.analyze(data)
        data=p.example()
        data["observations"].reverse()
        with self.assertRaises(ValueError):
            p.analyze(data)

    def test_expired_calibration_and_unknown_conditions(self):
        data=p.example()
        data["meter"]["calibration"]["valid_until_utc"]="2025-12-31T00:00:00Z"
        data["observations"][0]["conditions"]["battery_absent_or_stable"]=None
        r=p.analyze(data)
        self.assertIn("B01:outside_declared_calibration_period",r["blockers"])
        self.assertIn("B01:condition_not_confirmed_battery_absent_or_stable",r["blockers"])

    def test_missing_reference_blocks_not_certifies(self):
        data=p.example()
        data["meter"]["error_basis_sha256"]=None
        data["meter"]["calibration"]=None
        data["observations"][0]["measurement"]["evidence_sha256"]=None
        r=p.analyze(data)
        self.assertIn("meter_error_basis_missing",r["blockers"])
        self.assertIn("calibration_record_missing",r["blockers"])
        self.assertIn("B01:observation_reference_missing",r["blockers"])

    def test_counter_reset_resolution_and_bool_rejected(self):
        for field,value in (("end_mwh",99000),("end_mwh",105001),("start_mwh",True)):
            data=p.example()
            data["observations"][0]["measurement"][field]=value
            with self.assertRaises(ValueError):
                p.analyze(data)
        data=p.example()
        data["observations"][1]["measurement"].update(start_mwh=100000,end_mwh=105000)
        with self.assertRaises(ValueError):
            p.analyze(data)

    def test_duration_and_low_signal_block(self):
        data=p.example()
        data["observations"][0]["measurement"].update(ended_at_utc="2026-01-01T12:09:00Z",end_mwh=100100)
        r=p.analyze(data)
        self.assertIn("B01:duration_outside_protocol",r["blockers"])
        self.assertIn("B01:energy_not_resolved_above_declared_error",r["blockers"])

    def test_overlap_and_bad_error_rejected(self):
        data=p.example()
        data["observations"][1]["measurement"]["started_at_utc"]="2026-01-01T12:09:00Z"
        with self.assertRaises(ValueError):
            p.analyze(data)
        data=p.example()
        data["meter"]["reading_error_mwh"]=0
        with self.assertRaises(ValueError):
            p.analyze(data)

    def test_operator_source_is_not_verified(self):
        data=p.example()
        data["source"]="operator_declared_external_meter"
        r=p.analyze(data)
        self.assertEqual(r["source"],"operator_declared_external_meter")
        self.assertFalse(r["physical_energy_measured"])
        self.assertFalse(r["independent_review_completed"])

    def test_cli_template_and_file_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            workspace=root/"absent"
            path=root/"physical.local.json"
            path.write_text(json.dumps(p.template()),encoding="utf-8")
            out=io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["--workspace",str(workspace),"physical-review","--input",str(path)]),0)
            r=json.loads(out.getvalue())
            self.assertEqual(len(r["input_sha256"]),64)
            self.assertEqual(r["review_status"],"incomplete")
            self.assertFalse(workspace.exists())
            out=io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["--workspace",str(workspace),"physical-template"]),0)
            self.assertEqual(json.loads(out.getvalue()),p.template())
            self.assertFalse(workspace.exists())
            with self.assertRaises(SystemExit):
                main(["physical-review"])
