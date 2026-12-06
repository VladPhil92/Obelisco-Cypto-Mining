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
from tools.verify_release import verify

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
    instrument=json.loads(run([*args,"instrumentation"],root))
    assert instrument["scope"]=="read_only_instrumentation" and instrument["external_meter"] is None
    assert instrument["instrumentation"]["wall_power_watts"] is None
    assert instrument["physical_energy_measured"] is False and not workspace.exists()
    study=json.loads(run([*args,"measurement-study","--example"],root))
    assert study["source"]=="synthetic" and study["energy_wh"]==11
    assert study["mean_wall_watts"]==33 and study["unobserved_gap_seconds"]==300
    assert study["mean_wall_watts_bounds"][0]<33<study["mean_wall_watts_bounds"][1]
    assert study["physical_energy_measured"] is False and study["operational_authorization"] is False
    assert not workspace.exists()
    run([*args,"measurement-study"],root,2)
    cost=json.loads(run([*args,"cost-study","--example"],root))
    assert cost["source"]=="synthetic" and cost["electricity_cost_cop"]=={"low":"9.54","nominal":"11.00","high":"12.54"}
    assert cost["net_declared_balance_cop"]=={"low":"1.46","nominal":"6.00","high":"10.46"}
    assert cost["realized_profit_verified"] is False and cost["operational_authorization"] is False
    assert not workspace.exists()
    run([*args,"cost-study"],root,2)
    treasury=json.loads(run([*args,"treasury","--example"],root))
    assert treasury["wallet_balance_xmr"] is None and treasury["payout_address_sha256"] is None
    assert treasury["funds_moved"] is False and treasury["operational_authorization"] is False
    assert not workspace.exists()
    run([*args,"treasury"],root,2)
    pool=json.loads(run([*args,"pool-report","--example"],root))
    assert pool["pool_pending_xmr"]=="0.000250000000" and pool["wallet_balance_xmr"] is None
    assert pool["operational_authorization"] is False and not workspace.exists()
    run([*args,"pool-query"],root,2)
    payment=json.loads(run([*args,"payment-review","--example"],root))
    assert payment["eligible_observed_xmr"]=="0.000500000000" and payment["verified_on_chain"] is False
    assert payment["wallet_balance_xmr"] is None and not workspace.exists()
    run([*args,"payment-review"],root,2)
    profit=json.loads(run([*args,"profitability","--example"],root))
    assert profit["declared_marked_cohort_surplus_cop"]["nominal"]=="490.00"
    assert profit["verified_profit_cop"] is None and profit["operational_authorization"] is False
    assert not workspace.exists()
    run([*args,"profitability"],root,2)
    exchange=json.loads(run([*args,"exchange-review","--example"],root))
    assert exchange["conditional_destination_credit"]["nominal"]=="14.000000"
    assert exchange["funds_moved"] is False and exchange["operational_authorization"] is False
    assert not workspace.exists()
    run([*args,"exchange-review"],root,2)
    summary=json.loads(run([*args,"treasury-summary","--example"],root))
    assert summary["profitability"]["declared_marked_cohort_surplus_cop"]["nominal"]=="490.00"
    assert summary["wallet_balance_xmr"] is None and summary["verified_profit_cop"] is None
    assert summary["operational_authorization"] is False and not workspace.exists()
    run([*args,"treasury-summary"],root,2)
    financial=json.loads(run([*args,"financial-check"],root))
    assert financial["cases_passed"]==financial["cases_total"]==16 and financial["status"]=="PASS"
    assert not workspace.exists()
    physical=json.loads(run([*args,"physical-review","--example"],root))
    assert physical["review_status"]=="declared_protocol_complete" and physical["completed_intervals"]==3
    assert physical["completed_interval_study"]["mean_wall_watts"]==30
    assert physical["physical_energy_measured"] is False and physical["operational_authorization"] is False
    template=json.loads(run([*args,"physical-template"],root))
    assert all(r["measurement"] is None for r in template["observations"]) and not workspace.exists()
    run([*args,"physical-review"],root,2)
    comparison=json.loads(run([*args,"comparison-review","--example"],root))
    assert comparison["review_status"]=="declared_criteria_met" and comparison["complete_pairs"]==12
    assert abs(comparison["statistics"]["paired_statistics"]["median_gain_pct"]-25)<1e-8
    assert comparison["operational_authorization"] is False and comparison["physical_hardware_validated"] is False
    blank=json.loads(run([*args,"comparison-template"],root))
    assert all(r["status"]=="not_run" for p in blank["pairs"] for r in p["observations"]) and not workspace.exists()
    run([*args,"comparison-review"],root,2)
    financial_review=json.loads(run([*args,"financial-validation","--example"],root))
    assert financial_review["experiment_electricity"]["cost_reduction_pct"]["nominal"]=="20.00"
    assert financial_review["payout_cohort_accounting"]["break_even_price_cop_per_xmr"]["nominal"]=="20000.00"
    assert financial_review["verified_profit_cop"] is None and financial_review["operational_authorization"] is False
    blank=json.loads(run([*args,"financial-template"],root))
    assert blank["comparison"] is None and blank["payout_cohort"] is None and not workspace.exists()
    run([*args,"financial-validation"],root,2)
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
    backup=root/"workspace-backup.json"
    recovered=root/"recovered workspace"
    exported=json.loads(run([*args,"backup",backup],root))
    assert exported["experiments"]==9
    assert json.loads(run([*args,"backup-check",backup],root))["backup_sha256"]==exported["sha256"]
    assert json.loads(run([*prefix,"--workspace",recovered,"restore",backup],root))["experiments"]==9
    assert (recovered/"experiments"/"evidence_synthetic.json").read_bytes()==(workspace/"experiments"/"evidence_synthetic.json").read_bytes()
    run([*prefix,"--workspace",recovered,"restore",backup],root,2)
    acceptance=root/"analytical acceptance"
    receipt=json.loads(run([*prefix,"local-acceptance",acceptance,"--confirm"],root))
    assert receipt["modules_passed"]==12 and receipt["fixtures_verified"]==9
    assert receipt["history_roundtrip_passed"] and receipt["backup_restore_passed"]
    assert receipt["operational_authorization"] is False
    assert json.loads((acceptance/"acceptance.json").read_text(encoding="utf-8"))==receipt
    run([*prefix,"local-acceptance",acceptance,"--confirm"],root,2)
    integrated=root/"integrated acceptance"
    receipt=json.loads(run([*prefix,"integrated-acceptance",integrated,"--confirm"],root))
    assert receipt["status"]=="PASS" and receipt["analytical_modules_passed"]==12 and receipt["fixtures_verified"]==9
    assert receipt["financial"]["cases_passed"]==16 and receipt["operational_authorization"] is False
    assert json.loads((integrated/"integrated-acceptance.json").read_text(encoding="utf-8"))==receipt
    run([*prefix,"integrated-acceptance",integrated,"--confirm"],root,2)
    assert "launcher" in run([*prefix,"--help"],root)
    run([*args,"mine"],root,2)
    run([*args,"benchmark"],root,2)
    return workspace

def main(output, evidence=None):
    output=Path(output).resolve()
    verification=verify(output,__version__,expected_source_commit=os.environ.get("GITHUB_SHA"))
    assert verification["files_verified"]==4
    assert not verification["publisher_authenticated"]
    for path in [*output.glob("*.pyz"),*output.glob("*.whl")]:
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
            from tools.launcher_smoke import check_launcher
            check_launcher(python,root)
        run([python,"-I","-c","import importlib.util; assert importlib.util.find_spec('obelisco.engine') is None; assert importlib.util.find_spec('obelisco.backends') is None"],root)
        run([python,"-I","-m","pip","uninstall","-y","obelisco-analysis"],root)
        run([python,"-I","-c","import importlib.util; assert importlib.util.find_spec('obelisco') is None"],root)
        assert (workspace/"experiments"/"reward_batches_synthetic.json").exists()
    print("Distribution smoke checks passed (portable, wheel install, offline analyses, uninstall).")

if __name__=="__main__":
    if len(sys.argv) not in (2,3):
        raise SystemExit("Usage: python -m tools.smoke_distribution OUTPUT [UI_EVIDENCE_DIR]")
    main(sys.argv[1],sys.argv[2] if len(sys.argv)==3 else None)
