"""Synthetic, offline integrated acceptance; no operational authorization."""
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from . import __version__, local_acceptance, treasury_dashboard as dashboard
from . import workspace_backup as backup
from .treasury_gui import view
from .validation import strict_json


def require(condition):
    if not condition:
        raise ValueError("Resultado de prueba inesperado.")


def rejected(data):
    try:
        dashboard.analyze(data)
    except ValueError:
        return
    raise ValueError("Expediente incompatible aceptado.")


def baseline():
    report = dashboard.load()
    require(report["source"] == "synthetic")
    require(report["pool"]["pool_pending_xmr"] == "0.000250000000")
    require(report["pool"]["pool_cumulative_paid_reported_xmr"] == "0.000500000000")
    require(report["payments"]["eligible_observed_xmr"] == "0.000500000000")
    require(report["profitability"]["electricity_cost_cop"] == {"low":"4.32","nominal":"5.00","high":"5.72"})
    require(report["profitability"]["declared_marked_cohort_surplus_cop"] ==
            {"low":"437.28","nominal":"490.00","high":"542.68"})
    require(report["exchange"]["conditional_destination_credit"] ==
            {"low":"13.900000","nominal":"14.000000","high":"14.100000"})
    require(report["profitability"]["declared_conversion_accounting_surplus_cop"] is None)
    return report


def no_authorization():
    report = baseline()
    for key in ("wallet_balance_xmr","verified_profit_cop"):
        require(report[key] is None)
    for key in ("verified_on_chain","provider_verified","physical_energy_measured",
                "funds_moved","operational_authorization"):
        require(report[key] is False)


def absent_evidence():
    data=dashboard.example()
    data["profitability"]=data["exchange"]=None
    report=dashboard.analyze(data)
    require(all(report[k] is None for k in ("pool","payments","profitability","exchange")))
    require(view(report)["Pool"][0][1]=="No disponible")


def scope_conflict():
    data=dashboard.example()
    data["treasury_plan"]["wallet_scope"]="different"
    rejected(data)


def provenance_conflict():
    data=dashboard.example()
    data["profitability"]["source"]="operator_imported"
    rejected(data)


def snapshot_conflict():
    data=dashboard.example()
    data["pool_capture"]=dashboard.pool_import.example()
    data["pool_capture"]["stats"]["amtDue"]="1"
    rejected(data)


def duplicate_payment():
    data=dashboard.example()
    data["profitability"]["payment_evidence"]["pool_capture"]["payments"] *= 2
    rejected(data)


def unresolved_payment():
    data=dashboard.example()
    data["profitability"]["payment_evidence"]["wallet_observation"]["transfers"][0]["locked"]=True
    report=dashboard.analyze(data)
    require(report["payments"]["counts_by_status"]["locked_reported"]==1)
    require(report["profitability"]["declared_marked_cohort_surplus_cop"] is None)


def uncovered_energy():
    data=dashboard.example()
    data["profitability"]["measurement"]["intervals"][0]["ended_at_utc"]="2026-01-01T00:09:00Z"
    report=dashboard.analyze(data)
    require("energy_period_not_fully_covered" in report["profitability"]["comparison_blockers"])
    require(report["profitability"]["declared_marked_cohort_surplus_cop"] is None)


def unknown_cost():
    data=dashboard.example()
    data["profitability"]["expenses"]["taxes_cop"]=None
    report=dashboard.analyze(data)
    require("unknown_expenses" in report["profitability"]["comparison_blockers"])
    require(report["profitability"]["declared_marked_cohort_surplus_cop"] is None)


def network_mismatch():
    data=dashboard.example()
    data["exchange"]["destination_leg"]["deposit_network"]="ethereum_erc20"
    report=dashboard.analyze(data)
    require("network_mismatch" in report["exchange"]["blockers"])
    require(report["exchange"]["conditional_destination_credit"] is None)


def expired_quote():
    data=dashboard.example()
    data["exchange"]["reviewed_at_utc"]=data["exchange"]["quote"]["expires_at_utc"]
    report=dashboard.analyze(data)
    require("quote_outside_declared_review_window" in report["exchange"]["blockers"])
    require(report["exchange"]["conditional_destination_credit"] is None)


def pending_not_income():
    data=dashboard.example()
    data["profitability"]["payment_evidence"]["pool_capture"]["stats"]["amtDue"]="999999999999"
    report=dashboard.analyze(data)
    require(report["profitability"]["eligible_cohort_marked_value_cop"]["nominal"]=="500.00")


def conversion_separation():
    data=dashboard.example()
    data["profitability"]["conversions"]=[{"txid":"a"*64,"converted_atomic":"500000000",
        "converted_at_utc":"2026-01-01T00:05:00Z","net_proceeds_cop":"480"}]
    report=dashboard.analyze(data)
    pr=report["profitability"]
    require(pr["declared_marked_cohort_surplus_cop"]["nominal"]=="490.00")
    require(pr["declared_conversion_cash_surplus_cop"]["nominal"]=="472.00")
    require(pr["declared_conversion_accounting_surplus_cop"]["nominal"]=="470.00")
    require(report["verified_profit_cop"] is None)


def privacy_projection():
    data=dashboard.example()
    data["profitability"]["valuation"]["source_label"]="private synthetic label"
    report=dashboard.analyze(data)
    serialized=json.dumps(report,allow_nan=False)
    require("a"*64 not in serialized and "private synthetic label" not in serialized)
    require("wallet_fingerprint" not in serialized and "payout_address_sha256" not in serialized)
    rejected(report)


def strict_input():
    for raw in ('{"schema":1,"schema":1}', '{"value":NaN}'):
        try:
            strict_json(raw)
        except ValueError:
            continue
        raise ValueError("JSON inválido aceptado.")


CASES=(("F01_baseline",baseline),("F02_no_authorization",no_authorization),
       ("F03_missing_evidence",absent_evidence),("F04_scope",scope_conflict),
       ("F05_provenance",provenance_conflict),("F06_snapshot",snapshot_conflict),
       ("F07_duplicate",duplicate_payment),("F08_unresolved",unresolved_payment),
       ("F09_energy_coverage",uncovered_energy),("F10_unknown_cost",unknown_cost),
       ("F11_network",network_mismatch),("F12_quote_expiry",expired_quote),
       ("F13_pending_excluded",pending_not_income),("F14_conversion_separation",conversion_separation),
       ("F15_privacy",privacy_projection),("F16_strict_json",strict_input))


def financial_check():
    results=[]
    for case_id, case in CASES:
        start=time.perf_counter()
        try:
            case()
        except Exception:
            # Retain failure status without disclosing arbitrary exception data.
            status="FAIL"
        else:
            status="PASS"
        results.append({"id":case_id,"status":status,"wall_ms":round((time.perf_counter()-start)*1000,3)})
    passed=sum(r["status"]=="PASS" for r in results)
    return {"schema":1,"app_version":__version__,"source":"synthetic",
            "scope":"offline_financial_regression","cases":results,"cases_passed":passed,
            "cases_total":len(results),"status":"PASS" if passed==len(results) else "FAIL",
            "physical_energy_measured":False,"realized_profit_verified":False,
            "operational_authorization":False}


def run(directory, confirmed=False):
    if confirmed is not True:
        raise ValueError("Se requiere confirmación explícita.")
    target=Path(directory).expanduser()
    if backup.link(target) or target.exists():
        raise ValueError("Usa un directorio de aceptación nuevo, no un enlace.")
    # Only create the specified new directory; no overwrite or cleanup of user data.
    target.mkdir(exist_ok=False)
    started=time.perf_counter()
    analytical=None
    receipt_digest=None
    try:
        analytical=local_acceptance.run(target/"analytical",True)
        raw=(target/"analytical"/"acceptance.json").read_bytes()
        require(json.loads(raw)==analytical)
        require(analytical["modules_passed"]==12 and analytical["fixtures_verified"]==9)
        require(analytical["backup_restore_passed"] is True and analytical["history_roundtrip_passed"] is True)
        require(analytical["operational_authorization"] is False)
        receipt_digest=hashlib.sha256(raw).hexdigest()
        analytical_status="PASS"
    except Exception:
        analytical_status="FAIL"
    financial=financial_check()
    result={"schema":1,"app_version":__version__,"utc":datetime.now(timezone.utc).isoformat(),
            "scope":"integrated_synthetic_acceptance","environment_kind":"not_independently_verified",
            "status":"PASS" if analytical_status=="PASS" and financial["status"]=="PASS" else "FAIL",
            "analytical_status":analytical_status,
            "analytical_modules_passed":analytical["modules_passed"] if analytical_status=="PASS" else None,
            "fixtures_verified":analytical["fixtures_verified"] if analytical_status=="PASS" else None,
            "analytical_receipt_sha256":receipt_digest,"financial":financial,
            "manual_gui_acceptance":"NOT_RUN","artifact_provenance_verified":False,
            "clean_machine_verified":False,"independent_review_completed":False,
            "physical_hardware_validated":False,"physical_energy_measured":False,
            "real_wallet_receipt_verified":False,"realized_profit_verified":False,
            "mining_performed":False,"funds_moved":False,"operational_authorization":False,
            "elapsed_wall_ms":round((time.perf_counter()-started)*1000,3)}
    with (target/"integrated-acceptance.json").open("x",encoding="utf-8") as stream:
        json.dump(result,stream,ensure_ascii=True,allow_nan=False,indent=2)
        stream.write("\n")
    return result
