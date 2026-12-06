"""Explicit local analysis-only entry point for experimental distribution."""
import argparse
import json
import os
import platform
import sys
from importlib.resources import files
from pathlib import Path
from .workbench import TASKS, execute
from .readiness import assess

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

def main(argv=None):
    parser=argparse.ArgumentParser(prog="obelisco-console",description="Obelisco Research Console: análisis local, sin minería.")
    parser.add_argument("--workspace",type=Path,default=default_workspace())
    commands=parser.add_subparsers(dest="command",required=True)
    commands.add_parser("init",help="Copiar ejemplos sintéticos sin sobrescribir archivos existentes")
    commands.add_parser("readiness",help="Diagnóstico del paquete sin cambios en disco")
    analysis=commands.add_parser("analyze",help="Ejecutar un módulo analítico")
    analysis.add_argument("task",choices=list(TASKS))
    analysis.add_argument("--input",type=Path)
    web=commands.add_parser("web",help="Abrir servidor local de análisis; Ctrl+C para detener")
    web.add_argument("--port",type=int,default=8765)
    commands.add_parser("desktop",help="Abrir laboratorio Tkinter, si está disponible")
    args=parser.parse_args(argv)
    try:
        if args.command=="init":
            result=initialize(args.workspace)
        elif args.command=="readiness":
            result=assess()
        elif args.command=="analyze":
            path=args.input
            if TASKS[args.task][1] and path is None:
                path=args.workspace/"experiments"/TASKS[args.task][1]
            result=execute(args.task,path)
        elif args.command=="web":
            from .web import serve
            return serve(args.workspace,args.port)
        else:
            from .desktop import launch
            return launch(args.workspace)
        # ASCII JSON is portable even when the terminal uses a legacy code page.
        print(json.dumps(result,ensure_ascii=True,allow_nan=False,indent=2))
        return 0
    except (OSError,ValueError,TypeError,KeyError,RuntimeError) as exc:
        print("Error: "+str(exc),file=sys.stderr)
        return 2
