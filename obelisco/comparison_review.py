"""Offline review of a preregistered comparative experiment; no execution."""
import hashlib
import json
import statistics
from datetime import datetime, timedelta, timezone
from . import __version__, evidence
from .instrumentation import utc_timestamp, number
from .physical_review import exact, integer, digest
from .validation import read_bounded, strict_json

MAX_BYTES=300_000
N=12
ARMS=("baseline","candidate")
FLAGS=("same_hardware","same_meter_boundary","same_binary_and_algorithm",
       "fixed_profile_followed","matched_workload","matched_initial_conditions",
       "supervision_and_safety_records")
PROTOCOL={"registered_utc","binary_sha256","hardware_scope_sha256","meter_review_sha256",
          "independent_review_sha256","baseline_profile_sha256","candidate_profile_sha256",
          "window_seconds","relative_energy_error","relative_count_error","relative_time_error",
          "temperature_error_c","max_declared_peak_c","max_declared_average_watts",
          "min_gain_pct","min_rate_ratio","tariff_cop_kwh"}
OBS={"arm","status","started_at_utc","ended_at_utc","hashes","wall_joules",
     "peak_temp_c","evidence_sha256","conditions"}
FIELDS={"schema","source","protocol","protocol_sha256","pairs"}


def protocol_digest(protocol):
    raw=json.dumps(protocol,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
    return hashlib.sha256(raw).hexdigest()


def order(block):
    # Fixed counterbalanced design; not claimed randomized.
    return ARMS if block%2 else ARMS[::-1]


def blank(arm):
    return {"arm":arm,"status":"not_run","started_at_utc":None,"ended_at_utc":None,
            "hashes":None,"wall_joules":None,"peak_temp_c":None,"evidence_sha256":None,
            "conditions":{k:None for k in FLAGS}}


def template():
    return {"schema":1,"source":"operator_imported","protocol":{k:None for k in sorted(PROTOCOL)},
            "protocol_sha256":None,"pairs":[{"block":i,"observations":[blank(a) for a in order(i)]}
                                            for i in range(1,N+1)]}


def example():
    data=template()
    data["source"]="synthetic"
    p={"registered_utc":"2026-01-01T00:00:00Z","binary_sha256":"a"*64,
       "hardware_scope_sha256":"b"*64,"meter_review_sha256":"c"*64,"independent_review_sha256":"d"*64,
       "baseline_profile_sha256":"e"*64,"candidate_profile_sha256":"f"*64,
       "window_seconds":120,"relative_energy_error":0.01,"relative_count_error":0.01,
       "relative_time_error":0.005,"temperature_error_c":1,"max_declared_peak_c":70,
       "max_declared_average_watts":100,"min_gain_pct":5,"min_rate_ratio":0.9,"tariff_cop_kwh":950}
    data["protocol"]=p
    data["protocol_sha256"]=protocol_digest(p)
    start=datetime(2026,1,2,tzinfo=timezone.utc)
    for pair in data["pairs"]:
        for row in pair["observations"]:
            row.update(status="ok",started_at_utc=start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                       ended_at_utc=(start+timedelta(seconds=120)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                       hashes=120000,wall_joules=6000 if row["arm"]=="baseline" else 4800,
                       peak_temp_c=55,evidence_sha256=hashlib.sha256(str(start).encode()).hexdigest(),
                       conditions={k:True for k in FLAGS})
            start+=timedelta(minutes=5)
    return data


def analyze(data):
    exact(data,FIELDS)
    if type(data["schema"]) is not int or data["schema"]!=1 or data["source"] not in ("synthetic","operator_imported"):
        raise ValueError("Esquema u origen comparativo inválidos.")
    p=data["protocol"]
    exact(p,PROTOCOL)
    blockers=[]
    configured=all(v is not None for v in p.values())
    pd=digest(data["protocol_sha256"])
    if not configured:
        blockers.append("protocol_incomplete")
        if pd is not None:
            raise ValueError("No se admite huella de protocolo incompleto.")
    else:
        registered=utc_timestamp(p["registered_utc"])
        for key in ("binary_sha256","hardware_scope_sha256","meter_review_sha256","independent_review_sha256",
                    "baseline_profile_sha256","candidate_profile_sha256"):
            digest(p[key])
        if p["baseline_profile_sha256"]==p["candidate_profile_sha256"]:
            blockers.append("profiles_not_distinguished")
        if pd!=protocol_digest(p):
            raise ValueError("Huella de protocolo no coincide.")
        window=integer(p["window_seconds"],30,600)
        e=number(p["relative_energy_error"],0,.25)
        h=number(p["relative_count_error"],0,.25)
        t=number(p["relative_time_error"],0,.25)
        temp_error=number(p["temperature_error_c"],0,50)
        max_temp=number(p["max_declared_peak_c"],0,125)
        max_watts=number(p["max_declared_average_watts"],1,100000)
        min_gain=number(p["min_gain_pct"],0,100)
        floor=number(p["min_rate_ratio"],0.1,1)
        tariff=number(p["tariff_cop_kwh"],0,100000)
    pairs=data["pairs"]
    if not isinstance(pairs,list) or len(pairs)!=N:
        raise ValueError("Conserve los 12 bloques planificados, incluidos los no ejecutados.")
    previous=None
    projections=[]
    results=[]
    observed_hashes=set()
    safety_stop_seen=False
    for i,pair in enumerate(pairs,1):
        exact(pair,{"block","observations"})
        if type(pair["block"]) is not int or pair["block"]!=i:
            raise ValueError("Bloques fuera de orden.")
        obs=pair["observations"]
        if not isinstance(obs,list) or len(obs)!=2:
            raise ValueError("Dos registros por bloque requeridos.")
        projected={}
        metrics={}
        issues=[]
        statuses={}
        for expected,row in zip(order(i),obs):
            exact(row,OBS)
            arm=row["arm"]
            if arm!=expected or row["status"] not in ("ok","failed","safety_stop","not_run"):
                raise ValueError("Orden o estado de ensayo inválido.")
            status=row["status"]
            statuses[arm]=status
            cond=row["conditions"]
            exact(cond,set(FLAGS))
            if any(v is not None and type(v) is not bool for v in cond.values()):
                raise ValueError("Condiciones deben ser true, false o null.")
            if safety_stop_seen and status!="not_run":
                issues.append(arm+":observation_after_safety_stop")
            if status=="safety_stop":
                safety_stop_seen=True
            if status!="ok":
                if any(row[k] is not None for k in ("started_at_utc","ended_at_utc","hashes","wall_joules","peak_temp_c")):
                    raise ValueError("No introducir métricas comparables en ensayo incompleto.")
                digest(row["evidence_sha256"])
                issues.append(arm+":"+status)
                projected[arm]={"status":"failed" if status=="not_run" else status,
                                "seconds":None,"hashes":None,"wall_joules":None,"peak_temp_c":None}
                continue
            if not configured:
                raise ValueError("Observación completa sin protocolo configurado.")
            start,end=utc_timestamp(row["started_at_utc"]),utc_timestamp(row["ended_at_utc"])
            seconds=(end-start).total_seconds()
            if seconds<=0 or (previous is not None and start<previous):
                raise ValueError("Ventanas solapadas, invertidas o fuera de orden.")
            previous=end
            if start<=registered:
                issues.append(arm+":protocol_not_prior_to_observation")
            if abs(seconds/window-1)>.05:
                issues.append(arm+":window_mismatch")
            ref=digest(row["evidence_sha256"])
            if ref is None:
                issues.append(arm+":evidence_reference_missing")
            elif ref in observed_hashes:
                issues.append(arm+":evidence_reference_reused")
            else:
                observed_hashes.add(ref)
            hashes=integer(row["hashes"],1,10**15)
            joules=number(row["wall_joules"],1,1e10)
            temp=number(row["peak_temp_c"],-10,125)
            if temp+temp_error>=max_temp:
                issues.append(arm+":declared_peak_limit")
            if joules*(1+e)/(seconds*(1-t))>=max_watts:
                issues.append(arm+":declared_mean_power_limit")
            for key in FLAGS:
                if cond[key] is not True:
                    issues.append(arm+":condition_not_confirmed_"+key)
            projected[arm]={"status":"ok","seconds":seconds,"hashes":hashes,"wall_joules":joules,"peak_temp_c":temp}
            metrics[arm]=(hashes/seconds,hashes/joules)
        if len(metrics)==2:
            a,b=metrics["baseline"],metrics["candidate"]
            ratio=b[0]/a[0]
            rate_lower=ratio*(1-h)*(1-t)/((1+h)*(1+t))
            gain=b[1]/a[1]
            gain_lower=gain*(1-h)*(1-e)/((1+h)*(1+e))
            if abs(projected["candidate"]["seconds"]/projected["baseline"]["seconds"]-1)>.05:
                issues.append("pair_window_mismatch")
            if rate_lower<floor:
                issues.append("throughput_floor_not_met")
            if (gain_lower-1)*100<min_gain:
                issues.append("conservative_gain_target_not_met")
            comparison={"nominal_gain_pct":100*(gain-1),"lower_gain_pct":100*(gain_lower-1),
                        "nominal_rate_ratio":ratio,"lower_rate_ratio":rate_lower}
        else:
            comparison=None
        blockers.extend(f"P{i:02d}:"+issue for issue in issues)
        results.append({"block":i,"planned_order":list(order(i)),"statuses":statuses,
                        "comparison":comparison,"issues":issues})
        projections.append({"block":i,**projected})
    # Separate adverse performance outcomes from invalid or unsafe evidence.
    target_reasons={"throughput_floor_not_met","conservative_gain_target_not_met"}
    target_failures=[b for b in blockers if b.rsplit(":",1)[-1] in target_reasons]
    evidence_blockers=[b for b in blockers if b.rsplit(":",1)[-1] not in target_reasons]
    stats=None
    if not evidence_blockers:
        review=evidence.evaluate({"schema":1,"source":data["source"],"study_id":"comparison-review",
            "protocol":{"planned_pairs":N,"window_seconds":window,"tariff_cop_kwh":tariff,
                        "relative_energy_error":e,"relative_count_error":h,"protocol_sha256":pd},"pairs":projections})
        if not review["complete_declared_dataset"]:
            raise ValueError("Proyección de evidencia incompatible.")
        stats={"paired_statistics":review["statistics"],"electricity_costs":review["electricity_costs"],
               "median_lower_rate_ratio":statistics.median(r["comparison"]["lower_rate_ratio"] for r in results)}
    return {"schema":1,"app_version":__version__,"source":data["source"],
            "scope":"offline_preregistered_comparison_review","planned_pairs":N,
            "complete_pairs":sum(r["comparison"] is not None for r in results),
            "review_status":"declared_criteria_met" if not blockers else "incomplete_or_criteria_not_met",
            "pairs":results,"blockers":blockers,"evidence_blockers":evidence_blockers,
            "target_failures":target_failures,"statistics":stats,
            "protocol_authenticated":False,"physical_hardware_validated":False,
            "independent_review_completed":False,"mining_performed":False,
            "hardware_recommendation":None,"operational_authorization":False,
            "limitations":"Declared timestamps, references and limits, not verified preregistration or safety. "
                          "Fixed counterbalanced order, not randomized. Whole-system H/J of two fixed profiles using the same engine; "
                          "not proof of software superiority, live safety, independent pairs, profit or future results. "
                          "No execution; all gates remain external."}


def load(path=None):
    if path is None:
        result=analyze(example())
        result["input_sha256"]=None
        return result
    raw=read_bounded(path,MAX_BYTES)
    result=analyze(strict_json(raw.decode("utf-8")))
    result["input_sha256"]=hashlib.sha256(raw).hexdigest()
    return result
