"""Explicit analytical acceptance in a new local test directory, no mining."""
import json
import time
from datetime import datetime, timezone
from importlib.resources import files
from pathlib import Path
from . import __version__
from .history import History
from .preferences import save
from .readiness import assess
from .workbench import TASKS, execute
from . import workspace_backup as backup

def fixture_root():
    return files("obelisco").joinpath("fixtures")

def require(condition,message):
    if not condition:
        raise ValueError(message)

def run(directory,confirmed=False):
    if confirmed is not True:
        raise ValueError("Se requiere confirmación explícita.")
    target=Path(directory).expanduser()
    if backup.link(target) or target.exists():
        raise ValueError("Usa un directorio de pruebas nuevo, no un enlace.")
    package=assess()
    require(package["static_asset_budget_pass"],"Recursos de interfaz incompletos.")
    names=sorted({v[1] for v in TASKS.values() if v[1]})
    resources=fixture_root()
    payloads={}
    for name in names:
        resource=resources.joinpath(name)
        require(resource.is_file(),"Ejemplo empaquetado ausente: "+name)
        with resource.open("rb") as stream:
            raw=stream.read(backup.MAX_INPUT+1)
        require(len(raw)<=backup.MAX_INPUT,"Ejemplo demasiado grande.")
        payloads[name]=raw
    started=time.perf_counter()
    target.mkdir(exist_ok=False)
    workspace=target/"workspace"
    inputs=workspace/"experiments"
    inputs.mkdir(parents=True)
    for name,raw in payloads.items():
        with (inputs/name).open("xb") as stream:
            stream.write(raw)
    history=History(workspace/"results"/"history.sqlite3")
    save(workspace,{"schema":1,"initial_module":"hardware"})
    timings=[]
    hardware=None
    for task,(_,name) in TASKS.items():
        begin=time.perf_counter()
        report=execute(task,inputs/name if name else None)
        duration=(time.perf_counter()-begin)*1000
        require(report["task"]==task and report["operational_authorization"] is False,
                "Informe inesperado: "+task)
        if name:
            require(report["source"]=="synthetic","Origen no sintético: "+task)
            require(report["input_file_sha256"]==backup.digest(payloads[name]),"Entrada modificada: "+task)
        key=history.add(report)
        expected=json.loads(json.dumps(report,allow_nan=False))
        require(history.get(key)==expected,"Historial inconsistente: "+task)
        timings.append({"task":task,"status":"PASS","wall_ms":round(duration,3),
                        "source":report["source"]})
        if task=="hardware":
            hardware={k:report["result"].get(k) for k in
                      ("os","architecture","cpu","logical_cpus","ram_gib")}
    require(backup.check(workspace)["reports_checked"]==len(TASKS),"Historial incompleto.")
    exported=backup.export(workspace,target/"backup.json")
    require(backup.inspect(target/"backup.json")["backup_sha256"]==exported["sha256"],
            "Copia inconsistente.")
    recovered=target/"recovered"
    backup.restore(target/"backup.json",recovered)
    require(backup.collect(workspace)==backup.collect(recovered),"Recuperación inconsistente.")
    require(backup.check(recovered)["reports_checked"]==len(TASKS),"Historial recuperado incompleto.")
    result={"schema":1,"app_version":__version__,"utc":datetime.now(timezone.utc).isoformat(),
            "scope":"analytical_acceptance_synthetic_fixtures","environment_kind":"not_independently_verified",
            "hardware_reported":hardware,"modules":timings,"modules_passed":len(timings),
            "fixtures_verified":len(payloads),"history_roundtrip_passed":True,
            "backup_restore_passed":True,"elapsed_wall_ms":round((time.perf_counter()-started)*1000,3),
            "manual_gui_acceptance":"NOT_RUN","clean_machine_verified":False,
            "physical_hardware_validated":False,"physical_energy_measured":False,
            "mining_performed":False,"operational_authorization":False}
    with (target/"acceptance.json").open("x",encoding="utf-8") as stream:
        json.dump(result,stream,ensure_ascii=True,allow_nan=False,indent=2)
        stream.write("\n")
    return result
