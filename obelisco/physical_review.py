"""Offline passive baseline evidence review. Never starts or controls workloads."""
import hashlib
import re
from . import __version__, measurement_study
from .instrumentation import utc_timestamp
from .validation import read_bounded, strict_json

MAX_BYTES = 80_000
SLOTS = ("B01", "B02", "B03")
CONDITIONS = ("same_system_boundary", "stable_power_supply", "battery_absent_or_stable",
              "ordinary_idle_conditions", "no_workload_or_setting_changes")
FIELDS = {"schema", "source", "meter", "observations"}
METER = {"resolution_mwh", "reading_error_mwh", "error_basis_sha256", "calibration"}
ROW = {"id", "status", "reason", "conditions", "measurement"}
MEASUREMENT = {"started_at_utc", "ended_at_utc", "start_mwh", "end_mwh",
               "duration_error_seconds", "temperature_c", "temperature_location",
               "temperature_error_c", "evidence_sha256"}
REASONS = ("not_started", "interrupted", "meter_unavailable", "conditions_changed", "safety_concern", "other")


def exact(value, keys):
    if not isinstance(value, dict) or set(value) != keys:
        raise ValueError("Campos de evidencia física inválidos.")


def integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError("Contador o resolución fuera de límites.")
    return value


def digest(value):
    if value is not None and (not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{64}", value)):
        raise ValueError("Huella SHA-256 declarada inválida.")
    return value


def template():
    """Empty real-observation template: no fabricated measurements or metadata."""
    return {"schema":1, "source":"operator_declared_external_meter", "meter":None,
            "observations":[{"id":slot, "status":"not_run", "reason":"not_started",
                             "conditions":{key:None for key in CONDITIONS}, "measurement":None}
                            for slot in SLOTS]}


def example():
    data=template()
    data["source"]="synthetic"
    data["meter"]={"resolution_mwh":100, "reading_error_mwh":100,
                   "error_basis_sha256":"a"*64,
                   "calibration":{"evidence_sha256":"b"*64,"valid_from_utc":"2025-12-01T00:00:00Z",
                                  "valid_until_utc":"2026-12-01T00:00:00Z"}}
    for index,row in enumerate(data["observations"]):
        start=12*60+index*15
        end=start+10
        row.update(status="completed",reason=None,conditions={key:True for key in CONDITIONS},
                   measurement={"started_at_utc":f"2026-01-01T{start//60:02d}:{start%60:02d}:00Z",
                                "ended_at_utc":f"2026-01-01T{end//60:02d}:{end%60:02d}:00Z",
                                "start_mwh":100000+index*6000, "end_mwh":105000+index*6000,
                                "duration_error_seconds":1, "temperature_c":23,
                                "temperature_location":"ambient", "temperature_error_c":0.5,
                                "evidence_sha256":"c"*64})
    return data


def analyze(data):
    exact(data,FIELDS)
    if (type(data["schema"]) is not int or data["schema"]!=1
            or data["source"] not in ("synthetic","operator_declared_external_meter")):
        raise ValueError("Esquema u origen de evidencia inválidos.")
    meter=data["meter"]
    blockers=[]
    calibration=None
    if meter is None:
        blockers.append("meter_metadata_missing")
    else:
        exact(meter,METER)
        resolution=integer(meter["resolution_mwh"],1,1_000_000)
        reading_error=integer(meter["reading_error_mwh"],(resolution+1)//2,1_000_000)
        if digest(meter["error_basis_sha256"]) is None:
            blockers.append("meter_error_basis_missing")
        calibration=meter["calibration"]
        if calibration is None:
            blockers.append("calibration_record_missing")
        else:
            exact(calibration,{"evidence_sha256","valid_from_utc","valid_until_utc"})
            if digest(calibration["evidence_sha256"]) is None:
                blockers.append("calibration_reference_missing")
            valid_from=utc_timestamp(calibration["valid_from_utc"])
            valid_until=utc_timestamp(calibration["valid_until_utc"])
            if valid_from>=valid_until:
                raise ValueError("Vigencia declarada de calibración inválida.")
    rows=data["observations"]
    if not isinstance(rows,list) or len(rows)!=len(SLOTS):
        raise ValueError("Se requieren los tres registros planificados, incluso los no realizados.")
    intervals=[]
    results=[]
    previous=None
    previous_counter=None
    safety_stop_seen=False
    for expected,row in zip(SLOTS,rows):
        exact(row,ROW)
        if row["id"]!=expected or row["status"] not in ("completed","aborted","not_run"):
            raise ValueError("Orden, ID o estado de observación inválido.")
        conditions=row["conditions"]
        exact(conditions,set(CONDITIONS))
        if any(value is not None and type(value) is not bool for value in conditions.values()):
            raise ValueError("Condiciones deben declararse true, false o null.")
        item=row["measurement"]
        issues=[]
        if safety_stop_seen and row["status"]!="not_run":
            issues.append("observation_after_safety_concern")
        if row["status"]=="aborted" and row["reason"]=="safety_concern":
            safety_stop_seen=True
        if row["status"]!="completed":
            if item is not None or row["reason"] not in REASONS:
                raise ValueError("Registro no completado requiere motivo y ninguna medición.")
            issues.append("observation_not_completed")
        else:
            if meter is None or row["reason"] is not None:
                raise ValueError("Medición completa requiere metadatos y ningún motivo de interrupción.")
            exact(item,MEASUREMENT)
            start=utc_timestamp(item["started_at_utc"])
            end=utc_timestamp(item["ended_at_utc"])
            seconds=(end-start).total_seconds()
            if previous is not None and start<previous:
                raise ValueError("Observaciones solapadas o fuera de orden.")
            previous=end
            first=integer(item["start_mwh"],0,10**12)
            last=integer(item["end_mwh"],0,10**12)
            if first%resolution or last%resolution or last<first:
                raise ValueError("Contador decreciente o incompatible con resolución.")
            if previous_counter is not None and first<previous_counter:
                raise ValueError("Reinicio del contador entre intervalos; use expediente separado.")
            previous_counter=last
            if not 595<=seconds<=605:
                issues.append("duration_outside_protocol")
            if calibration is not None and not valid_from<=start<end<=valid_until:
                issues.append("outside_declared_calibration_period")
            if digest(item["evidence_sha256"]) is None:
                issues.append("observation_reference_missing")
            # Conservative difference of two readings; no independent-error assumption.
            interval={key:item[key] for key in ("started_at_utc","ended_at_utc","duration_error_seconds",
                                                "temperature_c","temperature_location","temperature_error_c")}
            interval.update(energy_wh=(last-first)/1000,energy_error_wh=2*reading_error/1000)
            measurement_study.analyze({"schema":1,"source":data["source"],"scope":"whole_system_wall",
                                       "intervals":[interval]})
            if last-first<=2*reading_error:
                issues.append("energy_not_resolved_above_declared_error")
            for key in CONDITIONS:
                if conditions[key] is not True:
                    issues.append("condition_not_confirmed_"+key)
            intervals.append(interval)
        blockers.extend(expected+":"+issue for issue in issues)
        results.append({"id":expected,"status":row["status"],"reason":row["reason"],"issues":issues})
    study_input={"schema":1,"source":data["source"],"scope":"whole_system_wall","intervals":intervals}
    study=measurement_study.analyze(study_input) if intervals else None
    return {"schema":1,"app_version":__version__,"source":data["source"],
            "scope":"passive_whole_system_baseline_review",
            "planned_intervals":len(SLOTS),"completed_intervals":len(intervals),
            "observations":results,"blockers":blockers,
            "review_status":"declared_protocol_complete" if not blockers else "incomplete",
            "completed_interval_study":study,"measurement_study_input":study_input if intervals else None,
            "calibration_verified":False,"evidence_files_verified":False,
            "independent_review_completed":False,"physical_hardware_validated":False,
            "physical_energy_measured":False,"mining_performed":False,"operational_authorization":False,
            "limitations":"Passive baseline only. Completed intervals are declared, not independently verified. "
                          "References are declared hashes, not checked evidence. Missing/aborted intervals remain visible. "
                          "No workload attribution, CPU junction limit, efficiency gain, live power, profit or authorization."}


def load(path=None):
    if path is None:
        result=analyze(example())
        result["input_sha256"]=None
        return result
    raw=read_bounded(path,MAX_BYTES)
    result=analyze(strict_json(raw.decode("utf-8")))
    result["input_sha256"]=hashlib.sha256(raw).hexdigest()
    return result
