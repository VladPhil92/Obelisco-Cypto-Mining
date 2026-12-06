"""Build a self-contained, analysis-only onedir candidate on its target OS."""
import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from obelisco import __version__
from tools.build_analysis import ROOT, MODULES, stage

ENTRY = """import sys
import importlib.util
from obelisco.analysis_cli import main
for name in ("engine", "backends", "session", "safety", "telemetry", "cli"):
    if importlib.util.find_spec("obelisco."+name) is not None:
        raise RuntimeError("Unexpected operational module in analysis build.")
raise SystemExit(main(sys.argv[1:] or ["launcher"]))
"""

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda:stream.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()

def verify_bundle(bundle):
    """Check filesystem boundary and embedded Obelisco Python module names."""
    from PyInstaller.archive.readers import CArchiveReader
    bundle=Path(bundle).resolve()
    exe=bundle/("Obelisco.exe" if os.name=="nt" else "Obelisco")
    if not exe.is_file() or exe.is_symlink():
        raise ValueError("Missing native launcher.")
    root=bundle.resolve()
    for path in bundle.rglob("*"):
        if path.is_symlink():
            if not path.resolve(strict=True).is_relative_to(root):
                raise ValueError("Bundle contains external symbolic link.")
        elif not path.is_dir() and not path.is_file():
            raise ValueError("Unsupported bundle entry.")
    archive=CArchiveReader(str(exe))
    embedded=[name for name in archive.toc if name.endswith(".pyz")]
    if len(embedded)!=1:
        raise ValueError("Unexpected embedded Python archive.")
    modules=set(archive.open_embedded_archive(embedded[0]).toc)
    actual={name for name in modules if name=="obelisco" or name.startswith("obelisco.")}
    allowed={"obelisco",*("obelisco."+m for m in MODULES if m!="__init__")}
    required={"obelisco","obelisco.analysis_cli","obelisco.launcher","obelisco.desktop",
              "obelisco.workbench","obelisco.preferences"}
    if not required.issubset(actual) or not actual.issubset(allowed):
        raise ValueError("Unexpected or missing application modules: "+str(sorted(actual)))
    for directory in ("web_assets","fixtures"):
        expected=ROOT/("obelisco/web_assets" if directory=="web_assets" else "experiments")
        packaged=bundle/"_internal"/"obelisco"/directory
        if not packaged.is_dir():
            raise ValueError("Missing packaged resource directory.")
        for path in packaged.iterdir():
            if not path.is_file() or path.read_bytes()!=(expected/path.name).read_bytes():
                raise ValueError("Packaged resource differs from checkout.")
    return exe

def run(exe,args,cwd,expected=0):
    env={k:v for k,v in os.environ.items() if k not in ("PYTHONPATH","PYTHONHOME")}
    p=subprocess.run([str(exe),*map(str,args)],cwd=cwd,env=env,capture_output=True,
                     text=True,encoding="utf-8",errors="replace",timeout=90)
    if p.returncode!=expected:
        raise RuntimeError("Native smoke failed: "+str(p.returncode)+"\n"+p.stdout+"\n"+p.stderr)
    return p.stdout

def smoke(bundle,gui):
    with TemporaryDirectory(prefix="obelisco-native-smoke-") as d:
        root=Path(d)
        # Relocate the actual bundle before tests; never rely on checkout or build paths.
        local=root/"Obelisco relocated"
        shutil.copytree(bundle,local,symlinks=True)
        exe=verify_bundle(local)
        workspace=root/"user data"
        args=["--workspace",workspace]
        assert "launcher" in run(exe,["--help"],root)
        readiness=json.loads(run(exe,[*args,"readiness"],root))
        assert readiness["version"]==__version__ and readiness["static_asset_budget_pass"]
        assert not workspace.exists()
        doctor=json.loads(run(exe,[*args,"doctor"],root))
        assert not doctor["physical_hardware_validated"] and not workspace.exists()
        if gui:
            check=json.loads(run(exe,[*args,"gui-check"],root))
            assert check["gui_available"] and not check["operational_authorization"]
            assert not workspace.exists()
        result=json.loads(run(exe,[*args,"first-run"],root))
        assert result["diagnostic"]["example_set_verified"]
        assert len(result["initialization"]["created"])==9
        for task in ("hardware","algorithms","plan","research","twin","bayes","predictive",
                     "economics","rewards","unified","market","evidence"):
            report=json.loads(run(exe,[*args,"analyze",task],root))
            assert report["task"]==task and report["operational_authorization"] is False
        run(exe,[*args,"mine"],root,2)
        run(exe,[*args,"benchmark"],root,2)
        # Removing the portable program cannot remove the separate workspace.
        shutil.rmtree(local)
        assert (workspace/"experiments"/"evidence_synthetic.json").is_file()

def pack(bundle,output):
    label="obelisco-analysis-"+__version__+"-"+platform.system().lower()+"-"+platform.machine().lower()
    if os.name=="nt":
        path=output/(label+".zip")
        with zipfile.ZipFile(path,"w",zipfile.ZIP_DEFLATED) as archive:
            for item in sorted(bundle.rglob("*")):
                if item.is_symlink():
                    raise ValueError("Unexpected Windows archive symlink.")
                if item.is_file():
                    archive.write(item,Path("Obelisco",item.relative_to(bundle)).as_posix())
    else:
        path=output/(label+".tar.gz")
        with tarfile.open(path,"w:gz",dereference=False) as archive:
            archive.add(bundle,arcname="Obelisco")
    return path

def build(output,gui=True):
    output=Path(output).resolve()
    output.mkdir(parents=True,exist_ok=True)
    if any(output.iterdir()):
        raise ValueError("Use an empty native output directory.")
    if platform.system() not in ("Windows","Linux"):
        raise ValueError("Unsupported native build platform.")
    with TemporaryDirectory(prefix="obelisco-native-build-") as d:
        root=Path(d)
        source=root/"source"
        source.mkdir()
        stage(source)
        entry=source/"native_entry.py"
        entry.write_text(ENTRY,encoding="utf-8")
        command=[sys.executable,"-m","PyInstaller","--noconfirm","--clean","--onedir",
                 "--console","--noupx","--name","Obelisco","--paths",str(source),
                 "--distpath",str(root/"dist"),"--workpath",str(root/"work"),
                 "--specpath",str(root/"spec"),
                 "--add-data",str(source/"obelisco/web_assets")+":obelisco/web_assets",
                 "--add-data",str(source/"obelisco/fixtures")+":obelisco/fixtures"]
        for name in ("engine","backends","session","safety","telemetry","cli"):
            command.extend(["--exclude-module","obelisco."+name])
        subprocess.run([*command,str(entry)],cwd=source,check=True,timeout=600)
        bundle=root/"dist"/"Obelisco"
        verify_bundle(bundle)
        smoke(bundle,gui)
        (bundle/"START_HERE.txt").write_text(
            "OBELISCO / RESEARCH CONSOLE\nExperimental analysis-only candidate; unsigned.\n"
            "Extract the entire archive to a local folder. Keep _internal next to Obelisco.\n"
            "Open Obelisco.exe (Windows) or run ./Obelisco (Linux) to open the graphical launcher.\n"
            "The console window is intentional. No separate Python installation is required.\n"
            "Linux requires compatible system libraries and graphical display.\n"
            "Use --help for explicit CLI commands. No mining or wallet custody.\n"
            "Delete the extracted program folder to remove it. User workspace stays separate.\n"
            "Verify the archive SHA-256 from a trusted source before extraction or execution.\n"
            "Checksums are not signatures. Internal testing only; license review pending.\n",
            encoding="utf-8")
        archive=pack(bundle,output)
    manifest={"schema":1,"version":__version__,"platform":platform.system(),
              "architecture":platform.machine(),"python":platform.python_version(),
              "source_commit":os.environ.get("GITHUB_SHA"),
              "archive":archive.name,"bytes":archive.stat().st_size,"sha256":digest(archive),
              "mode":"local_analysis_only","signed":False,"gui_smoke_passed":gui,
              "operational_authorization":False}
    (output/"native-manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    (output/"SHA256SUMS").write_text(manifest["sha256"]+"  "+archive.name+"\n",encoding="ascii")
    print(json.dumps(manifest,indent=2))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    build(args.output)
