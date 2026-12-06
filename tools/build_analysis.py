"""Build an explicitly allowlisted analysis-only wheel and portable Python archive."""
import hashlib
import configparser
from email import policy
from email.parser import BytesParser
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from obelisco import __version__
from obelisco.workbench import TASKS

ROOT=Path(__file__).resolve().parents[1]
MODULES=("__init__","analysis_cli","algorithms","bayes","comparison_review","cost_study","dashboard","desktop","economics","evidence","exchange_gateway","financial_validation","hardware",
         "history","instrumentation","integrated_acceptance","launcher","local_acceptance","market","measurement_study","optimizer","payment_verification","physical_review","pool_import","portfolio","preferences","predictive","profitability","readiness","research",
         "reward_batches","rewards","treasury","treasury_dashboard","treasury_gui","twin","unified","validation","web","workbench","workspace_backup","workspace_center")
ASSETS=("app.js","index.html","style.css","brand-gold.webp")
FORBIDDEN={"engine.py","backends.py","session.py","safety.py","telemetry.py","cli.py","pool_live.py"}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def stage(destination):
    package=destination/"obelisco"
    package.mkdir()
    for module in MODULES:
        shutil.copyfile(ROOT/"obelisco"/(module+".py"),package/(module+".py"))
    (package/"__main__.py").write_bytes(b"from .analysis_cli import main\nraise SystemExit(main())\n")
    for name in ASSETS:
        target=package/"web_assets"/name
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT/"obelisco"/"web_assets"/name,target)
    for name in sorted({v[1] for v in TASKS.values() if v[1]}):
        target=package/"fixtures"/name
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT/"experiments"/name,target)
    (destination/"pyproject.toml").write_text(
        '[build-system]\nrequires = ["setuptools==84.1.0", "wheel==0.46.2"]\n'
        'build-backend = "setuptools.build_meta"\n\n[project]\n'
        'name = "obelisco-analysis"\nversion = "'+__version__+'"\n'
        'description = "Experimental offline analysis console"\nrequires-python = ">=3.10"\n'
        'dependencies = []\n\n[project.scripts]\nobelisco-console = "obelisco.analysis_cli:main"\n'
        '\n[tool.setuptools.packages.find]\ninclude = ["obelisco*"]\n'
        '\n[tool.setuptools.package-data]\nobelisco = ["web_assets/*", "fixtures/*"]\n',encoding="utf-8")
    (destination/"__main__.py").write_bytes(b"from obelisco.analysis_cli import main\nraise SystemExit(main())\n")

def verify_wheel_metadata(archive, prefix):
    """Reject unexpected entry points, runtime dependencies and incompatible tags."""
    parser=configparser.ConfigParser(interpolation=None,strict=True)
    parser.optionxform=str
    try:
        parser.read_string(archive.read(prefix+"entry_points.txt").decode("utf-8"))
    except (configparser.Error,UnicodeError) as exc:
        raise ValueError("Invalid wheel entry points.") from exc
    if (parser.defaults() or parser.sections()!=["console_scripts"]
            or dict(parser["console_scripts"])!={"obelisco-console":"obelisco.analysis_cli:main"}):
        raise ValueError("Unexpected wheel entry point.")
    metadata=BytesParser(policy=policy.default).parsebytes(archive.read(prefix+"METADATA"))
    wheel=BytesParser(policy=policy.default).parsebytes(archive.read(prefix+"WHEEL"))
    if (metadata.defects or wheel.defects
            or metadata.get_all("Name")!=["obelisco-analysis"]
            or metadata.get_all("Version")!=[__version__]
            or metadata.get_all("Requires-Python")!=[">=3.10"]
            or metadata.get_all("Requires-Dist") is not None
            or metadata.get_all("Provides-Extra") is not None
            or wheel.get_all("Root-Is-Purelib")!=["true"]
            or wheel.get_all("Tag")!=["py3-none-any"]):
        raise ValueError("Unexpected wheel metadata or tags.")


def verify_archive(path):
    path=Path(path)
    expected={"obelisco/"+m+".py" for m in MODULES}
    expected.add("obelisco/__main__.py")
    expected.update("obelisco/web_assets/"+name for name in ASSETS)
    expected.update("obelisco/fixtures/"+v[1] for v in TASKS.values() if v[1])
    if path.suffix==".pyz":
        expected.add("__main__.py")
    elif path.suffix==".whl":
        prefix="obelisco_analysis-"+__version__+".dist-info/"
        expected.update(prefix+name for name in ("METADATA","WHEEL","RECORD","entry_points.txt","top_level.txt"))
    else:
        raise ValueError("Unexpected archive format.")
    with zipfile.ZipFile(path) as archive:
        entries=archive.infolist()
        names=[entry.filename for entry in entries]
        if len(names)!=len(set(names)) or len(names)!=len({n.casefold() for n in names}):
            raise ValueError("Duplicate archive member.")
        if set(names)!=expected:
            raise ValueError("Unexpected or missing archive member.")
        if any(stat.S_ISLNK(entry.external_attr >> 16) or entry.file_size>2_000_000
               or entry.flag_bits & 1 for entry in entries):
            raise ValueError("Invalid archive member.")
        if sum(entry.file_size for entry in entries)>5_000_000:
            raise ValueError("Archive exceeds uncompressed budget.")
        if archive.testzip() is not None:
            raise ValueError("Invalid ZIP archive.")
        if path.suffix==".whl":
            verify_wheel_metadata(archive,prefix)

def verify_source_members(path):
    """Compare the staged payload to this exact checkout, not just its names."""
    expected={"obelisco/"+m+".py":(ROOT/"obelisco"/(m+".py")).read_bytes() for m in MODULES}
    expected.update({"obelisco/web_assets/"+name:(ROOT/"obelisco"/"web_assets"/name).read_bytes() for name in ASSETS})
    expected.update({"obelisco/fixtures/"+v[1]:(ROOT/"experiments"/v[1]).read_bytes() for v in TASKS.values() if v[1]})
    expected["obelisco/__main__.py"]=b"from .analysis_cli import main\nraise SystemExit(main())\n"
    if Path(path).suffix==".pyz":
        expected["__main__.py"]=b"from obelisco.analysis_cli import main\nraise SystemExit(main())\n"
    with zipfile.ZipFile(path) as archive:
        for name,data in expected.items():
            if archive.read(name)!=data:
                raise ValueError("Archive payload does not match checkout: "+name)

def build(output):
    output=Path(output).resolve()
    output.mkdir(parents=True,exist_ok=True)
    if any(output.iterdir()):
        raise ValueError("Use an empty output directory.")
    with TemporaryDirectory(prefix="obelisco-build-") as temp:
        source=Path(temp)
        stage(source)
        portable=output/("obelisco-analysis-"+__version__+".pyz")
        with zipfile.ZipFile(portable,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
            for path in sorted([source/"__main__.py",*source.joinpath("obelisco").rglob("*")]):
                if path.is_file():
                    info=zipfile.ZipInfo(path.relative_to(source).as_posix(),date_time=(2020,1,1,0,0,0))
                    info.compress_type=zipfile.ZIP_DEFLATED
                    info.external_attr=0o100644<<16
                    archive.writestr(info,path.read_bytes())
        env=dict(os.environ,SOURCE_DATE_EPOCH="1577836800",PIP_DISABLE_PIP_VERSION_CHECK="1")
        subprocess.run([sys.executable,"-m","pip","wheel","--no-build-isolation","--no-deps",
                        "--no-index","--wheel-dir",str(output),str(source)],env=env,check=True,timeout=120)
    artifacts=sorted([*output.glob("*.whl"),*output.glob("*.pyz")])
    if len(artifacts)!=2:
        raise ValueError("Expected one wheel and one portable archive.")
    for path in artifacts:
        verify_archive(path)
        verify_source_members(path)
    # Scope: application and declared Python distribution dependencies only.
    bom={"bomFormat":"CycloneDX","specVersion":"1.5","version":1,
         "metadata":{"component":{"type":"application","name":"obelisco-analysis","version":__version__,"bom-ref":"obelisco-analysis"}},
         "components":[],"dependencies":[{"ref":"obelisco-analysis","dependsOn":[]}],
         "properties":[{"name":"obelisco:scope","value":"Declared application Python package dependencies only; excludes interpreter, OS, browser, and build tools."}]}
    (output/"sbom.cdx.json").write_text(json.dumps(bom,indent=2)+"\n",encoding="utf-8")
    guide=output/"START_HERE.txt"
    guide.write_text(
        "OBELISCO CRYPTO MINING / RESEARCH CONSOLE\n"
        "Version "+__version__+" - experimental, analysis-only, unsigned.\n"
        "Requires Python 3.10+; no miner, no administrator access required.\n"
        "Before execution, review the exact CI run and verify the download using\n"
        "tools/verify_release.py from the trusted source checkout, not this download.\n"
        "Checksums alone are not proof of publisher identity.\n\n"
        "Portable: python obelisco-analysis-"+__version__+".pyz start\n"
        "Open the printed local URL in your browser. Ctrl+C closes the server.\n"
        "Graphical launcher (requires Tk): use launcher instead of start.\n"
        "Windows may use py -3; Linux may use python3.\n"
        "Wheel: install in a fresh Python virtual environment, offline with\n"
        "pip install --no-index --no-deps obelisco_analysis-"+__version__+"-py3-none-any.whl\n"
        "Then run obelisco-console start. Never install both distributions together.\n"
        "start initializes absent examples, preserves existing files and opens only\n"
        "the foreground local analysis server. No mining or wallet custody.\n"
        "Uninstall the wheel with pip uninstall obelisco-analysis; delete the PYZ\n"
        "to remove the portable program. User data is preserved.\n"
        "See docs/RELEASE_READINESS.md in the source repository for limitations.\n",
        encoding="utf-8")
    commit=os.environ.get("GITHUB_SHA")
    if commit is not None and not re.fullmatch(r"[0-9a-f]{40}",commit):
        raise ValueError("Invalid declared build commit.")
    manifest={"schema":2,"version":__version__,"mode":"local_analysis_only","signed":False,
              "source_commit":commit,
              "artifacts":[{"file":p.name,"bytes":p.stat().st_size,"sha256":sha(p)} for p in [*artifacts,output/"sbom.cdx.json",guide]]}
    (output/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    (output/"SHA256SUMS").write_text("".join(f"{sha(p)}  {p.name}\n" for p in sorted(output.iterdir()) if p.is_file()),encoding="utf-8")
    print(json.dumps(manifest,indent=2))
    return artifacts

if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("Usage: python -m tools.build_analysis EMPTY_OUTPUT")
    build(sys.argv[1])
