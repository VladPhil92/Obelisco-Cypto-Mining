"""Explicit local analysis-only entry point for experimental distribution."""
import argparse
import hashlib
import json
import os
import platform
import sqlite3
import sys
from importlib.resources import files
from pathlib import Path
from .workbench import TASKS, execute
from .readiness import assess
from .validation import read_bounded
from .hardware import scan

def default_workspace():
    variable = "LOCALAPPDATA" if platform.system() == "Windows" else "XDG_DATA_HOME"
    candidate = os.environ.get(variable)
    if candidate and Path(candidate).is_absolute():
        return Path(candidate) / "ObeliscoResearch"
    return Path.home() / ".local" / "share" / "ObeliscoResearch"

def initialize(workspace):
    workspace = Path(workspace).expanduser().resolve()
    examples = workspace / "experiments"
    examples.mkdir(parents=True, exist_ok=True)
    created, preserved = [], []
    for name in sorted({v[1] for v in TASKS.values() if v[1]}):
        payload = files("obelisco").joinpath("fixtures").joinpath(name).read_bytes()
        try:
            with (examples / name).open("xb") as stream:
                stream.write(payload)
        except FileExistsError:
            preserved.append(name)
        else:
            created.append(name)
    return {"workspace":str(workspace),"created":created,"preserved":preserved,
            "operational_authorization":False,"mode":"local_analysis_only"}

def doctor(workspace):
    """Read-only local diagnostics; no mining authorization."""
    workspace = Path(workspace).expanduser().resolve()
    root = files("obelisco").joinpath("fixtures")
    checks = []
    for name in sorted({v[1] for v in TASKS.values() if v[1]}):
        target = workspace / "experiments" / name
        bundled = root.joinpath(name)
        status = "missing"
        if not bundled.is_file():
            status = "bundle_resource_missing"
        elif target.is_symlink():
            status = "unverified_link"
        elif target.exists():
            try:
                data = read_bounded(target, 2_000_000)
                status = ("matches_bundled_example" if
                          hashlib.sha256(data).digest() == hashlib.sha256(bundled.read_bytes()).digest()
                          else "user_modified")
            except (OSError, ValueError):
                status = "unreadable_or_oversized"
        checks.append({"file":name,"status":status})
    return {"schema":1,"workspace":str(workspace),"mode":"local_analysis_only",
            "package":assess(),"hardware":scan(),"examples":checks,
            "example_set_verified":all(c["status"]=="matches_bundled_example" for c in checks),
            "operational_authorization":False,"physical_hardware_validated":False,
            "notes":"Diagnóstico local; sensores y consumo físico no verificados. No inicia minería."}

def main(argv=None):
    parser=argparse.ArgumentParser(prog="obelisco-console",description="Obelisco Research Console: análisis local, sin minería.")
    parser.add_argument("--workspace",type=Path,default=default_workspace())
    commands=parser.add_subparsers(dest="command",required=True)
    acceptance=commands.add_parser("local-acceptance",help="Prueba analítica sintética en directorio nuevo")
    acceptance.add_argument("directory",type=Path)
    acceptance.add_argument("--confirm",action="store_true",required=True)
    integrated=commands.add_parser("integrated-acceptance",help="Aceptación sintética integrada en directorio nuevo")
    integrated.add_argument("directory",type=Path)
    integrated.add_argument("--confirm",action="store_true",required=True)
    financial_validation=commands.add_parser("financial-validation",help="Revisar evidencia económica declarada")
    financial_group=financial_validation.add_mutually_exclusive_group(required=True)
    financial_group.add_argument("--input",type=Path)
    financial_group.add_argument("--example",action="store_true")
    commands.add_parser("financial-template",help="Imprimir plantilla financiera vacía")
    comparison=commands.add_parser("comparison-review",help="Revisar evidencia comparativa declarada")
    comparison_group=comparison.add_mutually_exclusive_group(required=True)
    comparison_group.add_argument("--input",type=Path)
    comparison_group.add_argument("--example",action="store_true")
    commands.add_parser("comparison-template",help="Imprimir plantilla de comparación sin datos")
    physical=commands.add_parser("physical-review",help="Revisar evidencia pasiva de energía declarada")
    physical_group=physical.add_mutually_exclusive_group(required=True)
    physical_group.add_argument("--input",type=Path)
    physical_group.add_argument("--example",action="store_true")
    commands.add_parser("physical-template",help="Imprimir plantilla vacía de observaciones pasivas")
    commands.add_parser("financial-check",help="Comprobar integración financiera sintética sin escritura")
    commands.add_parser("init",help="Copiar ejemplos sintéticos sin sobrescribir archivos existentes")
    instrument=commands.add_parser("instrumentation",help="Inventario y sensores de solo lectura; medición externa opcional")
    instrument.add_argument("--measurement",type=Path)
    measurement=commands.add_parser("measurement-study",help="Revisar intervalos energéticos declarados sin ejecutar cargas")
    input_group=measurement.add_mutually_exclusive_group(required=True)
    input_group.add_argument("--input",type=Path)
    input_group.add_argument("--example",action="store_true")
    cost=commands.add_parser("cost-study",help="Revisión contable de intervalos energéticos declarados")
    cost_group=cost.add_mutually_exclusive_group(required=True)
    cost_group.add_argument("--input",type=Path)
    cost_group.add_argument("--example",action="store_true")
    treasury=commands.add_parser("treasury",help="Revisar plan de tesorería local sin custodia")
    treasury_group=treasury.add_mutually_exclusive_group(required=True)
    treasury_group.add_argument("--input",type=Path)
    treasury_group.add_argument("--example",action="store_true")
    pool=commands.add_parser("pool-report",help="Normalizar captura local de MoneroOcean")
    pool_group=pool.add_mutually_exclusive_group(required=True)
    pool_group.add_argument("--input",type=Path)
    pool_group.add_argument("--example",action="store_true")
    payment=commands.add_parser("payment-review",help="Conciliar observaciones locales de pagos XMR")
    payment_group=payment.add_mutually_exclusive_group(required=True)
    payment_group.add_argument("--input",type=Path)
    payment_group.add_argument("--example",action="store_true")
    profit=commands.add_parser("profitability",help="Revisión contable de cohorte de pagos XMR")
    profit_group=profit.add_mutually_exclusive_group(required=True)
    profit_group.add_argument("--input",type=Path)
    profit_group.add_argument("--example",action="store_true")
    exchange=commands.add_parser("exchange-review",help="Revisar ruta declarada XMR a BTC/USDT")
    exchange_group=exchange.add_mutually_exclusive_group(required=True)
    exchange_group.add_argument("--input",type=Path)
    exchange_group.add_argument("--example",action="store_true")
    summary=commands.add_parser("treasury-summary",help="Revisar expediente financiero local integrado")
    summary_group=summary.add_mutually_exclusive_group(required=True)
    summary_group.add_argument("--input",type=Path)
    summary_group.add_argument("--example",action="store_true")
    commands.add_parser("treasury-dashboard",help="Abrir panel gráfico de tesorería")
    commands.add_parser("treasury-dashboard-check",help="Comprobar demostración y limpieza del panel")
    commands.add_parser("dashboard",help="Panel gráfico de instrumentación de solo lectura")
    commands.add_parser("dashboard-check",help="Comprobar panel gráfico y consulta local")
    commands.add_parser("doctor",help="Diagnóstico de solo lectura")
    commands.add_parser("first-run",help="Inicializar ejemplos y obtener diagnóstico local")
    commands.add_parser("readiness",help="Diagnóstico del paquete sin cambios en disco")
    analysis=commands.add_parser("analyze",help="Ejecutar un módulo analítico")
    analysis.add_argument("task",choices=list(TASKS))
    analysis.add_argument("--input",type=Path)
    web=commands.add_parser("web",help="Abrir servidor local de análisis; Ctrl+C para detener")
    web.add_argument("--port",type=int,default=8765,help="Puerto local; 0 selecciona uno disponible")
    start=commands.add_parser("start",help="Inicializar ejemplos y abrir consola local en primer plano")
    start.add_argument("--port",type=int,default=8765)
    backup=commands.add_parser("backup",help="Exportar copia lógica local a un archivo nuevo")
    backup.add_argument("output",type=Path)
    inspect=commands.add_parser("backup-check",help="Verificar copia sin restaurarla")
    inspect.add_argument("input",type=Path)
    restore=commands.add_parser("restore",help="Restaurar copia en un espacio de trabajo nuevo")
    restore.add_argument("input",type=Path)
    commands.add_parser("history-check",help="Verificar historial SQLite sin modificar informes")
    commands.add_parser("workspace-center",help="Abrir centro gráfico de respaldo e historial")
    commands.add_parser("workspace-gui-check",help="Comprobar apertura gráfica sin escribir datos")
    commands.add_parser("gui-check",help="Comprobar apertura gráfica sin inicializar datos")
    commands.add_parser("launcher",help="Centro gráfico de inicio local")
    commands.add_parser("desktop",help="Abrir laboratorio Tkinter, si está disponible")
    args=parser.parse_args(argv)
    try:
        if args.command=="local-acceptance":
            from .local_acceptance import run
            result=run(args.directory,args.confirm)
        elif args.command in ("financial-validation","financial-template"):
            from . import financial_validation
            result=financial_validation.template() if args.command=="financial-template" else financial_validation.load(args.input)
        elif args.command in ("comparison-review","comparison-template"):
            from . import comparison_review
            result=comparison_review.template() if args.command=="comparison-template" else comparison_review.load(args.input)
        elif args.command in ("physical-review","physical-template"):
            from . import physical_review
            result=physical_review.template() if args.command=="physical-template" else physical_review.load(args.input)
        elif args.command in ("financial-check","integrated-acceptance"):
            from . import integrated_acceptance as acceptance_checks
            result=acceptance_checks.financial_check() if args.command=="financial-check" else acceptance_checks.run(args.directory,args.confirm)
            print(json.dumps(result,ensure_ascii=True,allow_nan=False,indent=2))
            return 0 if result["status"]=="PASS" else 2
        elif args.command=="init":
            result=initialize(args.workspace)
        elif args.command=="instrumentation":
            from .instrumentation import report
            result=report(args.measurement)
        elif args.command=="measurement-study":
            from .measurement_study import load
            result=load(args.input)
        elif args.command=="cost-study":
            from .cost_study import load
            result=load(args.input)
        elif args.command=="treasury":
            from .treasury import load
            result=load(args.input)
        elif args.command=="pool-report":
            from .pool_import import load
            result=load(args.input)
        elif args.command=="payment-review":
            from .payment_verification import load
            result=load(args.input)
        elif args.command=="profitability":
            from .profitability import load
            result=load(args.input)
        elif args.command=="exchange-review":
            from .exchange_gateway import load
            result=load(args.input)
        elif args.command=="treasury-summary":
            from .treasury_dashboard import load
            result=load(args.input)
        elif args.command=="treasury-dashboard":
            from .treasury_gui import launch
            return launch()
        elif args.command=="treasury-dashboard-check":
            from .treasury_gui import gui_check
            result=gui_check()
        elif args.command=="dashboard":
            from .dashboard import launch
            return launch()
        elif args.command=="dashboard-check":
            from .dashboard import gui_check
            result=gui_check()
        elif args.command=="doctor":
            result=doctor(args.workspace)
        elif args.command=="first-run":
            result={"initialization":initialize(args.workspace),"diagnostic":doctor(args.workspace),
                    "operational_authorization":False,"mode":"local_analysis_only"}
        elif args.command=="readiness":
            result=assess()
        elif args.command=="analyze":
            path=args.input
            if TASKS[args.task][1] and path is None:
                path=args.workspace/"experiments"/TASKS[args.task][1]
            result=execute(args.task,path)
        elif args.command in ("web","start"):
            from .web import serve
            if args.command=="start":
                if args.port!=0 and not 1024<=args.port<=65535:
                    raise ValueError("Puerto local inválido.")
                if not assess()["static_asset_budget_pass"]:
                    raise ValueError("Recursos de interfaz incompletos o fuera de presupuesto.")
                initialize(args.workspace)
            return serve(args.workspace,args.port)
        elif args.command in ("backup","backup-check","restore","history-check"):
            from . import workspace_backup as backup
            if args.command=="backup":
                result=backup.export(args.workspace,args.output)
            elif args.command=="backup-check":
                result=backup.inspect(args.input)
            elif args.command=="restore":
                result=backup.restore(args.input,args.workspace)
            else:
                result=backup.check(args.workspace)
        elif args.command=="workspace-center":
            from .workspace_center import launch
            return launch(args.workspace)
        elif args.command=="workspace-gui-check":
            from .workspace_center import create_window
            root,_,_=create_window(args.workspace)
            try:
                root.update_idletasks()
                result={"gui_available":True,"operational_authorization":False}
            finally:
                root.destroy()
        elif args.command=="gui-check":
            from .launcher import create_window
            root, selection = create_window(args.workspace)
            try:
                root.update_idletasks()
                result={"gui_available":True,"operational_authorization":False,
                        "workspace_initialized":False,"mode":"local_analysis_only"}
            finally:
                root.destroy()
        elif args.command=="launcher":
            from .launcher import launch
            return launch(args.workspace)
        else:
            from .desktop import launch
            return launch(args.workspace)
        # ASCII JSON is portable even when the terminal uses a legacy code page.
        print(json.dumps(result,ensure_ascii=True,allow_nan=False,indent=2))
        return 0
    except (OSError,ValueError,TypeError,KeyError,RuntimeError,sqlite3.Error) as exc:
        print("Error: "+str(exc),file=sys.stderr)
        return 2
