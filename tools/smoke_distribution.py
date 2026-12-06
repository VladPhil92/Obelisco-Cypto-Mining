"""Test portable and installed distributions outside the source checkout."""
import hashlib
import json
import os
import subprocess
import sys
import venv
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.build_analysis import verify_archive, verify_source_members, ROOT
from obelisco import __version__

def run(args,cwd,expected=0):
    process=subprocess.run([str(args[0]),"-X","utf8",*[str(x) for x in args[1:]]],
                           cwd=cwd,capture_output=True,text=True,encoding="utf-8",timeout=90)
    if process.returncode!=expected:
        raise RuntimeError(f"Unexpected exit {process.returncode}: {process.stdout}\n{process.stderr}")
    return process.stdout

def smoke(prefix,root):
    workspace=root/"user data"
    args=[*prefix,"--workspace",workspace]
    # JSON output must also be portable without relying on UTF-8 mode.
    raw=subprocess.run([str(x) for x in [*args,"readiness"]],cwd=root,
                       capture_output=True,check=True,timeout=30).stdout
    assert json.loads(raw.decode("ascii"))["static_asset_budget_pass"]
    result=json.loads(run([*args,"readiness"],root))
    assert result["static_asset_budget_pass"]
    assert not workspace.exists()
    diagnostic=json.loads(run([*args,"doctor"],root))
    assert not workspace.exists()
    assert not diagnostic["example_set_verified"]
    assert not diagnostic["physical_hardware_validated"]
    first_run=json.loads(run([*args,"first-run"],root))
    assert first_run["diagnostic"]["example_set_verified"]
    assert first_run["operational_authorization"] is False
    first=first_run["initialization"]
    assert len(first["created"])==9
    second=json.loads(run([*args,"init"],root))
    assert not second["created"] and len(second["preserved"])==9
    result=json.loads(run([*args,"analyze","rewards"],root))
    assert result["source"]=="synthetic"
    assert result["operational_authorization"] is False
    assert result["result"]["wallet_balance_xmr"] is None
    for task in ("algorithms","plan","research","twin","bayes","predictive","economics","unified","market","evidence"):
        report=json.loads(run([*args,"analyze",task],root))
        assert report["operational_authorization"] is False
    target=workspace/"experiments"/"reward_batches_synthetic.json"
    original=target.read_bytes()
    target.write_bytes(b"preserved user example")
    try:
        again=json.loads(run([*args,"first-run"],root))
        assert not again["initialization"]["created"]
        assert not again["diagnostic"]["example_set_verified"]
        assert any(c["file"]==target.name and c["status"]=="user_modified"
                   for c in again["diagnostic"]["examples"])
        assert target.read_bytes()==b"preserved user example"
    finally:
        target.write_bytes(original)
    run([*args,"mine"],root,2)
    run([*args,"benchmark"],root,2)
    return workspace

def main(output, evidence=None):
    output=Path(output).resolve()
    manifest=json.loads((output/"manifest.json").read_text(encoding="utf-8"))
    expected={"obelisco-analysis-"+__version__+".pyz",
              "obelisco_analysis-"+__version__+"-py3-none-any.whl","sbom.cdx.json"}
    if (manifest.get("schema")!=1 or manifest.get("version")!=__version__
            or manifest.get("mode")!="local_analysis_only" or manifest.get("signed") is not False
            or len(manifest["artifacts"])!=3
            or {item["file"] for item in manifest["artifacts"]}!=expected):
        raise ValueError("Invalid distribution manifest.")
    for item in manifest["artifacts"]:
        path=output/item["file"]
        assert hashlib.sha256(path.read_bytes()).hexdigest()==item["sha256"]
        assert path.stat().st_size==item["bytes"]
        if path.suffix in (".pyz",".whl"):
            verify_archive(path)
            verify_source_members(path)
    wheel=next(output.glob("*.whl"))
    portable=next(output.glob("*.pyz"))
    with TemporaryDirectory(prefix="obelisco-smoke-") as directory:
        root=Path(directory)
        portable_dir=root/"portable"
        portable_dir.mkdir()
        portable_prefix=[sys.executable,"-I",portable]
        portable_workspace=smoke(portable_prefix,portable_dir)
        if evidence is not None:
            from tools.packaged_ui import check_browser
            logo_sha=hashlib.sha256((ROOT/"obelisco/web_assets/brand-gold.webp").read_bytes()).hexdigest()
            check_browser(portable_prefix,portable_dir,portable_workspace,evidence,"portable",logo_sha)
        environment=root/"env"
        venv.EnvBuilder(with_pip=True).create(environment)
        python=environment/("Scripts/python.exe" if os.name=="nt" else "bin/python")
        run([python,"-I","-m","pip","install","--no-index","--no-deps",wheel],root)
        run([python,"-I","-m","pip","check"],root)
        installed_dir=root/"installed"
        installed_dir.mkdir()
        wheel_prefix=[python,"-I","-m","obelisco"]
        workspace=smoke(wheel_prefix,installed_dir)
        if evidence is not None:
            check_browser(wheel_prefix,installed_dir,workspace,evidence,"wheel",logo_sha)
        run([python,"-I","-c","import importlib.util; assert importlib.util.find_spec('obelisco.engine') is None; assert importlib.util.find_spec('obelisco.backends') is None"],root)
        run([python,"-I","-m","pip","uninstall","-y","obelisco-analysis"],root)
        run([python,"-I","-c","import importlib.util; assert importlib.util.find_spec('obelisco') is None"],root)
        assert (workspace/"experiments"/"reward_batches_synthetic.json").exists()
    print("Distribution smoke checks passed (portable, wheel install, offline analyses, uninstall).")

if __name__=="__main__":
    if len(sys.argv) not in (2,3):
        raise SystemExit("Usage: python -m tools.smoke_distribution OUTPUT [UI_EVIDENCE_DIR]")
    main(sys.argv[1],sys.argv[2] if len(sys.argv)==3 else None)
