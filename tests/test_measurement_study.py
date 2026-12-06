import copy
import json
import tempfile
import unittest
from pathlib import Path
from obelisco import measurement_study as study
from obelisco.analysis_cli import main

class MeasurementStudyTests(unittest.TestCase):
    def test_example_weighted_mean_and_gap(self):
        result=study.load()
        self.assertEqual(result["energy_wh"],11)
        self.assertEqual(result["covered_seconds"],1200)
        self.assertEqual(result["unobserved_gap_seconds"],300)
        self.assertEqual(result["mean_wall_watts"],33)
        self.assertAlmostEqual(result["mean_wall_watts_bounds"][0],10.6*3600/1202)
        self.assertAlmostEqual(result["mean_wall_watts_bounds"][1],11.4*3600/1198)
        self.assertFalse(result["physical_energy_measured"])
        self.assertFalse(result["operational_authorization"])
        self.assertIsNone(result["input_sha256"])

    def test_unequal_duration_weighting(self):
        d=study.example()
        d["intervals"][1]["ended_at_utc"]="2026-01-01T12:35:00Z"
        self.assertEqual(study.analyze(d)["mean_wall_watts"],22)

    def test_temperature_location_separation(self):
        d=study.example()
        d["intervals"][1]["temperature_location"]="case_surface"
        self.assertEqual([r["location"] for r in study.analyze(d)["temperature_by_location"]],
                         ["ambient","case_surface"])

    def test_thermal_envelope(self):
        result=study.load()["temperature_by_location"][0]
        self.assertEqual(result["median_declared_c"],23.5)
        self.assertEqual(result["observed_envelope_c"],[22.5,24.5])

    def test_missing_temperature(self):
        d=study.example()
        for row in d["intervals"]:
            row.update(temperature_c=None,temperature_location=None,temperature_error_c=None)
        self.assertEqual(study.analyze(d)["temperature_by_location"],[])

    def test_overlap_and_duplicate_rejected(self):
        d=study.example()
        d["intervals"][1]["started_at_utc"]="2026-01-01T12:09:00Z"
        with self.assertRaisesRegex(ValueError,"solapados"):
            study.analyze(d)
        d=study.example()
        d["intervals"].append(copy.deepcopy(d["intervals"][-1]))
        with self.assertRaises(ValueError):
            study.analyze(d)

    def test_invalid_uncertainty(self):
        for patch in ({"energy_error_wh":-1},{"energy_error_wh":True},
                      {"duration_error_seconds":600},{"temperature_error_c":None},
                      {"temperature_error_c":float("inf")},{"energy_wh":float("nan")}):
            d=study.example()
            d["intervals"][0].update(patch)
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                study.analyze(d)

    def test_zero_energy_lower_bound(self):
        d=study.example()
        d["intervals"][0]["energy_wh"]=0
        self.assertEqual(study.analyze(d)["intervals"][0]["energy_bounds_wh"][0],0)

    def test_declared_record_and_exact_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=study.example()
            d["source"]="operator_declared_external_meter"
            p=Path(tmp)/"input.json"
            p.write_text(json.dumps(d),encoding="utf-8")
            result=study.load(p)
            self.assertEqual(result["source"],d["source"])
            self.assertEqual(len(result["input_sha256"]),64)
            self.assertFalse(result["independently_verified"])
            self.assertFalse(result["calibration_verified"])

    def test_strict_json_and_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"input.json"
            for payload in (b'{"schema":1,"schema":1}',b" "* (study.MAX_BYTES+1)):
                p.write_bytes(payload)
                with self.assertRaises(ValueError):
                    study.load(p)

    def test_explicit_cli_choice(self):
        with self.assertRaises(SystemExit) as error:
            main(["measurement-study"])
        self.assertEqual(error.exception.code,2)

    def test_schema_and_interval_limit(self):
        for patch in ({"schema":True},{"source":"verified"},{"intervals":[]},
                      {"intervals":[study.example()["intervals"][0]]*121}):
            d=study.example()
            d.update(patch)
            with self.assertRaises(ValueError):
                study.analyze(d)
