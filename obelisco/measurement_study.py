"""Offline review of declared whole-system energy intervals, never a workload driver."""
import hashlib
import statistics
from . import __version__
from .instrumentation import meter_record, number, utc_timestamp
from .validation import read_bounded, strict_json

MAX_BYTES=256_000
MAX_INTERVALS=120
FIELDS={"schema","source","scope","intervals"}
INTERVAL_FIELDS={"started_at_utc","ended_at_utc","energy_wh","energy_error_wh",
                 "duration_error_seconds","temperature_c","temperature_location","temperature_error_c"}

def example():
    """Fixed illustration, not physical measurements."""
    return {"schema":1,"source":"synthetic","scope":"whole_system_wall","intervals":[
        {"started_at_utc":"2026-01-01T12:00:00Z","ended_at_utc":"2026-01-01T12:10:00Z",
         "energy_wh":5,"energy_error_wh":0.2,"duration_error_seconds":1,
         "temperature_c":23,"temperature_location":"ambient","temperature_error_c":0.5},
        {"started_at_utc":"2026-01-01T12:15:00Z","ended_at_utc":"2026-01-01T12:25:00Z",
         "energy_wh":6,"energy_error_wh":0.2,"duration_error_seconds":1,
         "temperature_c":24,"temperature_location":"ambient","temperature_error_c":0.5}]}

def bounds(value,error):
    return (max(0,value-error),value+error)

def analyze(data):
    if (not isinstance(data,dict) or set(data)!=FIELDS or type(data["schema"]) is not int
            or data["schema"]!=1 or data["source"] not in ("synthetic","operator_declared_external_meter")
            or data["scope"]!="whole_system_wall"):
        raise ValueError("Formato de estudio inválido.")
    intervals=data["intervals"]
    if not isinstance(intervals,list) or not 1<=len(intervals)<=MAX_INTERVALS:
        raise ValueError("Se requieren de 1 a 120 intervalos.")
    rows=[]
    temperatures={}
    previous=None
    total_gap=0
    for item in intervals:
        if not isinstance(item,dict) or set(item)!=INTERVAL_FIELDS:
            raise ValueError("Campos de intervalo inválidos.")
        record=meter_record({"schema":1,"source":"operator_declared_external_meter",
              "scope":"whole_system_wall",**{k:item[k] for k in
              ("started_at_utc","ended_at_utc","energy_wh","temperature_c","temperature_location")}})
        start=utc_timestamp(item["started_at_utc"])
        end=utc_timestamp(item["ended_at_utc"])
        if previous is not None:
            gap=(start-previous).total_seconds()
            if gap<0:
                raise ValueError("Intervalos solapados o fuera de orden.")
            total_gap+=gap
        previous=end
        seconds=record["duration_seconds"]
        energy=record["declared_energy_wh"]
        energy_error=number(item["energy_error_wh"],0,1_000_000)
        duration_error=number(item["duration_error_seconds"],0,3600)
        if duration_error>=seconds:
            raise ValueError("Incertidumbre temporal debe ser menor que el intervalo.")
        energy_low,energy_high=bounds(energy,energy_error)
        duration_low,duration_high=seconds-duration_error,seconds+duration_error
        temp=record["declared_temperature_c"]
        location=record["temperature_location"]
        error=item["temperature_error_c"]
        if temp is None:
            if error is not None:
                raise ValueError("Incertidumbre térmica sin lectura.")
        else:
            error=number(error,0,50)
            temperatures.setdefault(location,[]).append((temp,error))
        rows.append({"started_at_utc":item["started_at_utc"],"ended_at_utc":item["ended_at_utc"],
                     "duration_seconds":seconds,"duration_bounds_seconds":[duration_low,duration_high],
                     "energy_wh":energy,"energy_bounds_wh":[energy_low,energy_high],
                     "mean_wall_watts":energy*3600/seconds,
                     "mean_wall_watts_bounds":[energy_low*3600/duration_high,energy_high*3600/duration_low],
                     "temperature_c":temp,"temperature_location":location,"temperature_error_c":error})
    # Only measured/declaratively covered intervals contribute. No gap interpolation.
    seconds=sum(r["duration_seconds"] for r in rows)
    energy=sum(r["energy_wh"] for r in rows)
    low_e=sum(r["energy_bounds_wh"][0] for r in rows)
    high_e=sum(r["energy_bounds_wh"][1] for r in rows)
    low_t=sum(r["duration_bounds_seconds"][0] for r in rows)
    high_t=sum(r["duration_bounds_seconds"][1] for r in rows)
    thermal=[]
    for location,values in sorted(temperatures.items()):
        thermal.append({"location":location,"observations":len(values),
                        "median_declared_c":statistics.median(v for v,_ in values),
                        "observed_envelope_c":[min(v-e for v,e in values),max(v+e for v,e in values)],
                        "scope":"point_observations_not_continuous_temperature"})
    return {"schema":1,"app_version":__version__,"source":data["source"],
            "scope":"whole_system_wall_interval_review","interval_count":len(rows),
            "covered_seconds":seconds,"unobserved_gap_seconds":total_gap,
            "energy_wh":energy,"energy_bounds_wh":[low_e,high_e],
            "mean_wall_watts":energy*3600/seconds,
            "mean_wall_watts_bounds":[low_e*3600/high_t,high_e*3600/low_t],
            "temperature_by_location":thermal,"intervals":rows,
            "uncertainty_method":"declared_absolute_error_worst_case_bounds_not_confidence_interval",
            "calibration_verified":False,"independently_verified":False,
            "physical_hardware_validated":False,"physical_energy_measured":False,
            "mining_performed":False,"operational_authorization":False,
            "notes":"Declared or synthetic records only. Bounds depend on stated errors; gaps excluded. No extrapolation, workload attribution, profitability or live sensor claims."}

def load(path=None):
    if path is None:
        result=analyze(example())
        result["input_sha256"]=None
        return result
    raw=read_bounded(path,MAX_BYTES)
    result=analyze(strict_json(raw.decode("utf-8")))
    result["input_sha256"]=hashlib.sha256(raw).hexdigest()
    return result
