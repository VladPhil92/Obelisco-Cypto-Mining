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
import time
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from obelisco import __version__
from tools.build_analysis import ROOT, MODULES, ASSETS, stage
from obelisco.workbench import TASKS
from tools.delivery import install, remove, read_inventory
from tools.release_governance import collect, verify as verify_release

ENTRY = """import sys
import importlib.util
from obelisco.analysis_cli import main
for name in ("engine", "backends", "session", "safety", "telemetry", "cli", "pool_live"):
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
    resource_names={"web_assets":set(ASSETS),
                    "fixtures":{v[1] for v in TASKS.values() if v[1]}}
    for directory in ("web_assets","fixtures"):
        expected=ROOT/("obelisco/web_assets" if directory=="web_assets" else "experiments")
        packaged=bundle/"_internal"/"obelisco"/directory
        if not packaged.is_dir():
            raise ValueError("Missing packaged resource directory.")
        if {p.name for p in packaged.iterdir()}!=resource_names[directory]:
            raise ValueError("Unexpected or missing packaged resources.")
        for path in packaged.iterdir():
            if path.is_symlink() or not path.is_file() or path.read_bytes()!=(expected/path.name).read_bytes():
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
        started=time.perf_counter()
        readiness=json.loads(run(exe,[*args,"readiness"],root))
        readiness_ms=(time.perf_counter()-started)*1000
        assert readiness["version"]==__version__ and readiness["static_asset_budget_pass"]
        assert not workspace.exists()
        doctor=json.loads(run(exe,[*args,"doctor"],root))
        assert not doctor["physical_hardware_validated"] and not workspace.exists()
        instrument=json.loads(run(exe,[*args,"instrumentation"],root))
        assert instrument["scope"]=="read_only_instrumentation" and instrument["external_meter"] is None
        assert instrument["instrumentation"]["wall_power_watts"] is None
        assert instrument["physical_energy_measured"] is False and not workspace.exists()
        study=json.loads(run(exe,[*args,"measurement-study","--example"],root))
        assert study["source"]=="synthetic" and study["energy_wh"]==11
        assert study["mean_wall_watts"]==33 and study["unobserved_gap_seconds"]==300
        assert study["mean_wall_watts_bounds"][0]<33<study["mean_wall_watts_bounds"][1]
        assert study["physical_energy_measured"] is False and study["operational_authorization"] is False
        assert not workspace.exists()
        run(exe,[*args,"measurement-study"],root,2)
        cost=json.loads(run(exe,[*args,"cost-study","--example"],root))
        assert cost["source"]=="synthetic" and cost["electricity_cost_cop"]=={"low":"9.54","nominal":"11.00","high":"12.54"}
        assert cost["net_declared_balance_cop"]=={"low":"1.46","nominal":"6.00","high":"10.46"}
        assert cost["realized_profit_verified"] is False and cost["operational_authorization"] is False
        assert not workspace.exists()
        run(exe,[*args,"cost-study"],root,2)
        treasury=json.loads(run(exe,[*args,"treasury","--example"],root))
        assert treasury["wallet_balance_xmr"] is None and treasury["payout_address_sha256"] is None
        assert treasury["funds_moved"] is False and treasury["operational_authorization"] is False
        assert not workspace.exists()
        run(exe,[*args,"treasury"],root,2)
        pool=json.loads(run(exe,[*args,"pool-report","--example"],root))
        assert pool["pool_pending_xmr"]=="0.000250000000" and pool["wallet_balance_xmr"] is None
        assert pool["operational_authorization"] is False and not workspace.exists()
        run(exe,[*args,"pool-query"],root,2)
        payment=json.loads(run(exe,[*args,"payment-review","--example"],root))
        assert payment["eligible_observed_xmr"]=="0.000500000000" and payment["verified_on_chain"] is False
        assert payment["wallet_balance_xmr"] is None and not workspace.exists()
        run(exe,[*args,"payment-review"],root,2)
        profit=json.loads(run(exe,[*args,"profitability","--example"],root))
        assert profit["declared_marked_cohort_surplus_cop"]["nominal"]=="490.00"
        assert profit["verified_profit_cop"] is None and profit["operational_authorization"] is False
        assert not workspace.exists()
        run(exe,[*args,"profitability"],root,2)
        exchange=json.loads(run(exe,[*args,"exchange-review","--example"],root))
        assert exchange["conditional_destination_credit"]["nominal"]=="14.000000"
        assert exchange["funds_moved"] is False and exchange["operational_authorization"] is False
        assert not workspace.exists()
        run(exe,[*args,"exchange-review"],root,2)
        summary=json.loads(run(exe,[*args,"treasury-summary","--example"],root))
        assert summary["profitability"]["declared_marked_cohort_surplus_cop"]["nominal"]=="490.00"
        assert summary["wallet_balance_xmr"] is None and summary["verified_profit_cop"] is None
        assert summary["operational_authorization"] is False and not workspace.exists()
        run(exe,[*args,"treasury-summary"],root,2)
        financial=json.loads(run(exe,[*args,"financial-check"],root))
        assert financial["cases_passed"]==financial["cases_total"]==16 and financial["status"]=="PASS"
        assert not workspace.exists()
        physical=json.loads(run(exe,[*args,"physical-review","--example"],root))
        assert physical["review_status"]=="declared_protocol_complete" and physical["completed_intervals"]==3
        assert physical["completed_interval_study"]["mean_wall_watts"]==30
        assert physical["physical_energy_measured"] is False and physical["operational_authorization"] is False
        template=json.loads(run(exe,[*args,"physical-template"],root))
        assert all(r["measurement"] is None for r in template["observations"]) and not workspace.exists()
        run(exe,[*args,"physical-review"],root,2)
        comparison=json.loads(run(exe,[*args,"comparison-review","--example"],root))
        assert comparison["review_status"]=="declared_criteria_met" and comparison["complete_pairs"]==12
        assert abs(comparison["statistics"]["paired_statistics"]["median_gain_pct"]-25)<1e-8
        assert comparison["operational_authorization"] is False and comparison["physical_hardware_validated"] is False
        blank=json.loads(run(exe,[*args,"comparison-template"],root))
        assert all(r["status"]=="not_run" for p in blank["pairs"] for r in p["observations"]) and not workspace.exists()
        run(exe,[*args,"comparison-review"],root,2)
        financial_review=json.loads(run(exe,[*args,"financial-validation","--example"],root))
        assert financial_review["experiment_electricity"]["cost_reduction_pct"]["nominal"]=="20.00"
        assert financial_review["payout_cohort_accounting"]["break_even_price_cop_per_xmr"]["nominal"]=="20000.00"
        assert financial_review["verified_profit_cop"] is None and financial_review["operational_authorization"] is False
        blank=json.loads(run(exe,[*args,"financial-template"],root))
        assert blank["comparison"] is None and blank["payout_cohort"] is None and not workspace.exists()
        run(exe,[*args,"financial-validation"],root,2)
        profile_metrics=None
        if gui:
            from tools.native_profile import profile
            profile_metrics=profile(exe,workspace,root)
            check=json.loads(run(exe,[*args,"gui-check"],root))
            assert check["gui_available"] and not check["operational_authorization"]
            center=json.loads(run(exe,[*args,"workspace-gui-check"],root))
            assert center["gui_available"] and not center["operational_authorization"]
            dashboard=json.loads(run(exe,[*args,"dashboard-check"],root))
            assert dashboard["dashboard_gui_available"] and dashboard["refresh_passed"]
            assert dashboard["operational_authorization"] is False
            treasury_gui=json.loads(run(exe,[*args,"treasury-dashboard-check"],root))
            assert treasury_gui["treasury_gui_available"] and treasury_gui["example_and_clear_passed"]
            assert treasury_gui["operational_authorization"] is False
            assert not workspace.exists()
        result=json.loads(run(exe,[*args,"first-run"],root))
        assert result["diagnostic"]["example_set_verified"]
        assert len(result["initialization"]["created"])==9
        for task in ("hardware","algorithms","plan","research","twin","bayes","predictive",
                     "economics","rewards","unified","market","evidence"):
            report=json.loads(run(exe,[*args,"analyze",task],root))
            assert report["task"]==task and report["operational_authorization"] is False
        backup=root/"workspace-backup.json"
        recovered=root/"recovered workspace"
        exported=json.loads(run(exe,[*args,"backup",backup],root))
        assert exported["experiments"]==9
        assert json.loads(run(exe,[*args,"backup-check",backup],root))["backup_sha256"]==exported["sha256"]
        assert json.loads(run(exe,["--workspace",recovered,"restore",backup],root))["experiments"]==9
        assert (recovered/"experiments"/"evidence_synthetic.json").read_bytes()==(workspace/"experiments"/"evidence_synthetic.json").read_bytes()
        run(exe,["--workspace",recovered,"restore",backup],root,2)
        acceptance=root/"analytical acceptance"
        receipt=json.loads(run(exe,["local-acceptance",acceptance,"--confirm"],root))
        assert receipt["modules_passed"]==12 and receipt["fixtures_verified"]==9
        assert receipt["backup_restore_passed"] and receipt["history_roundtrip_passed"]
        assert receipt["operational_authorization"] is False
        assert json.loads((acceptance/"acceptance.json").read_text(encoding="utf-8"))==receipt
        run(exe,["local-acceptance",acceptance,"--confirm"],root,2)
        integrated=root/"integrated acceptance"
        receipt=json.loads(run(exe,["integrated-acceptance",integrated,"--confirm"],root))
        assert receipt["status"]=="PASS" and receipt["analytical_modules_passed"]==12 and receipt["fixtures_verified"]==9
        assert receipt["financial"]["cases_passed"]==16 and receipt["operational_authorization"] is False
        assert json.loads((integrated/"integrated-acceptance.json").read_text(encoding="utf-8"))==receipt
        run(exe,["integrated-acceptance",integrated,"--confirm"],root,2)
        run(exe,[*args,"mine"],root,2)
        run(exe,[*args,"benchmark"],root,2)
        # Removing the portable program cannot remove the separate workspace.
        shutil.rmtree(local)
        assert (workspace/"experiments"/"evidence_synthetic.json").is_file()
        return {"readiness_process_wall_ms":readiness_ms,"analytical_modules_checked":12,
                "gui_checked":gui,"workspace_preserved":True,"gui_runtime_profile":profile_metrics,"workspace_backup_roundtrip":True,"local_acceptance_smoke_passed":True,"instrumentation_smoke_passed":True,"dashboard_gui_smoke_passed":gui,"measurement_study_smoke_passed":True,"cost_study_smoke_passed":True}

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

def inventory(bundle):
    """Inventory of actual generated files, not a component-license SBOM."""
    root=Path(bundle).resolve()
    entries=[]
    for path in sorted(root.rglob("*")):
        name=path.relative_to(root).as_posix()
        if path.is_symlink():
            if not path.resolve(strict=True).is_relative_to(root):
                raise ValueError("External bundle link.")
            entries.append({"path":name,"type":"symlink","target":os.readlink(path)})
        elif path.is_file():
            entries.append({"path":name,"type":"file","bytes":path.stat().st_size,"sha256":digest(path)})
        elif not path.is_dir():
            raise ValueError("Unsupported bundle entry.")
    return entries

def roundtrip(archive,bundle,destination):
    """Only unpack an archive generated in the current trusted build."""
    expected=inventory(bundle)
    files={e["path"]:e for e in expected}
    directories={"Obelisco"}
    for p in bundle.rglob("*"):
        if p.is_dir() and not p.is_symlink():
            directories.add("Obelisco/"+p.relative_to(bundle).as_posix())
    names={"Obelisco/"+name for name in files}
    destination.mkdir()
    if archive.suffix==".zip":
        with zipfile.ZipFile(archive) as z:
            items=z.infolist()
            if len(items)!=len(names) or {i.filename for i in items}!=names:
                raise ValueError("Archive names differ from build.")
            for item in items:
                e=files[item.filename.removeprefix("Obelisco/")]
                if e["type"]!="file" or item.file_size!=e["bytes"]:
                    raise ValueError("Archive member differs from build.")
                target=destination/item.filename
                target.parent.mkdir(parents=True,exist_ok=True)
                with z.open(item) as reader,target.open("xb") as writer:
                    shutil.copyfileobj(reader,writer)
    else:
        # Python 3.12 native build only; data filter rejects unsafe link targets.
        with tarfile.open(archive,"r:gz") as t:
            items=t.getmembers()
            if len(items)!=len(names|directories) or {i.name for i in items}!=names|directories:
                raise ValueError("Archive names differ from build.")
            for item in items:
                if item.name in directories:
                    if not item.isdir():
                        raise ValueError("Unexpected archive directory.")
                    continue
                e=files[item.name.removeprefix("Obelisco/")]
                if e["type"]=="symlink":
                    if not item.issym() or item.linkname!=e["target"]:
                        raise ValueError("Archive link differs from build.")
                elif not item.isfile() or item.size!=e["bytes"]:
                    raise ValueError("Archive member differs from build.")
            t.extractall(destination,members=items,filter="data")
    extracted=destination/"Obelisco"
    if inventory(extracted)!=expected:
        raise ValueError("Extracted bundle differs from build inventory.")
    return extracted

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
        (bundle/"START_HERE.txt").write_text(
            "OBELISCO / RESEARCH CONSOLE\nExperimental analysis-only candidate; unsigned.\n"
            "Extract the entire archive to a local folder. Keep _internal next to Obelisco.\n"
            "Open Obelisco.exe (Windows) or run ./Obelisco (Linux) to open the graphical launcher.\n"
            "The console window is intentional. No separate Python installation is required.\n"
            "Linux requires compatible system libraries and graphical display.\n"
            "Use --help for explicit CLI commands. No mining or wallet custody.\n"
            "Delete the extracted program folder to remove it. User workspace stays separate.\n"
            "Verify the archive SHA-256 from a trusted source before extraction or execution.\n"
            "Checksums are not signatures. Internal testing only; license review pending.\n"
            "Optional controlled per-user delivery: reviewed tools/delivery.py or tools/delivery_gui.py in the source checkout.\n",
            encoding="utf-8")
        archive=pack(bundle,output)
        entries=inventory(bundle)
        restored=roundtrip(archive,bundle,root/"extracted")
        inventory_path=output/"native-inventory.json"
        inventory_path.write_text(json.dumps({"schema":1,"scope":"generated_file_inventory_not_sbom",
            "entries":entries},indent=2)+"\n",encoding="utf-8")
        verified=read_inventory(inventory_path,digest(inventory_path))
        parent=root/"user programs"
        parent.mkdir()
        user_data=root/"separate user data"
        user_data.mkdir()
        (user_data/"example.txt").write_bytes(b"preserved")
        installed=Path(install(restored,parent,__version__,verified)["installed"])
        metrics=smoke(installed,gui)
        removal=remove(parent,__version__,verified)
        assert removal["program_files_removed"] and not removal["directory_remaining"]
        assert (user_data/"example.txt").read_bytes()==b"preserved"
        if gui:
            from tools.delivery_gui_smoke import check
            check(restored,parent,inventory_path,digest(inventory_path))
            assert (user_data/"example.txt").read_bytes()==b"preserved"
    governance_path=output/"release-governance.json"
    governance_path.write_text(json.dumps(collect(entries,__version__),indent=2)+"\n",encoding="utf-8")
    manifest={"schema":1,"version":__version__,"platform":platform.system(),
              "architecture":platform.machine(),"python":platform.python_version(),
              "source_commit":os.environ.get("GITHUB_SHA"),
              "archive":archive.name,"bytes":archive.stat().st_size,"sha256":digest(archive),
              "mode":"local_analysis_only","signed":False,"gui_smoke_passed":gui,
              "archive_roundtrip_passed":True,"delivery_install_remove_passed":True,
              "delivery_gui_smoke_passed":gui,"inventory_sha256":digest(inventory_path),
              "governance_sha256":digest(governance_path),
              "file_count":sum(e["type"]=="file" for e in entries),
              "uncompressed_file_bytes":sum(e.get("bytes",0) for e in entries),
              "smoke_metrics":metrics,
              "operational_authorization":False}
    (output/"native-manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    (output/"SHA256SUMS").write_text("".join(digest(p)+"  "+p.name+"\n" for p in sorted(output.iterdir()) if p.is_file()),encoding="ascii")
    if gui:
        verify_release(output,__version__,os.environ.get("GITHUB_SHA"))
    print(json.dumps(manifest,indent=2))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    build(args.output)
