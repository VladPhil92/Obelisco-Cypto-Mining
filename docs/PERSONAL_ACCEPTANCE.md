# Private owner evaluation — RC30

Owner clarified 2026-12-06: personal cryptocurrency mining on their own hardware; no commercial distribution. Commercial code signing, installer, public release and redistribution approvals are deferred, not completed. Retain applicable internal-use licensing, independent security review, provenance and explicit local consent; never weaken OS security, install untrusted roots or bypass SmartScreen. PR #24 is a separate optional signing workstream, not a prerequisite to private source-based analytical evaluation.

## First evidence — no Obelisco executable or mining workload needed
From ordinary Windows PowerShell, run the following read-only OS diagnostics:
```powershell
Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors
Get-CimInstance Win32_ComputerSystem | Select-Object @{Name='RAM_GiB';Expression={[math]::Round($_.TotalPhysicalMemory/1GB,2)}}
python --version
git --version
```
No serial numbers or account identifiers requested. Record errors if Python or Git is absent; do not install anything automatically. These commands do not launch Obelisco or a miner.

## Local source route, after exact source/dependency review
Use trusted installed Python 3.10+ and a separately reviewed exact source checkout. Source contains experimental engine; distribution RC30 excludes it. Do not use source install to bypass OS warnings. No elevated execution, no dependency installation needed for standard-library diagnostics. Reviewer must approve scope first. From the reviewed checkout:
```
python -m tools.personal_preflight
python -m obelisco scan
python -m obelisco financial-check
```
The new developer-only preflight is not in the analytic artifact and requires fresh CI review. If an existing operator-owned config is available, optional --config reads it locally and checks static backend, binary digest and one configured temperature sample, session marker and pool format separately. No execution, write, wallet credentials, remote query or authorization. Do not share config or secrets. Diagnostic exit 0 is not operational readiness; inspect statuses. Single sample does not prove continuous trustworthy telemetry. No new package or version required for these preparatory checks.

## Sequence
1. Read-only OS diagnostic now; review exact source and safe local evaluation environment, including dependencies and applicable internal-use terms.
2. First analytical acceptance from reviewed source or separately reviewed trusted analytic artifact. Frozen RC30 ab13ff885 remains unchanged, unsigned. Do not override Windows warnings. Preserve prior workspace. Complete synthetic tests and record outcomes.
3. Verify actual hardware-specific sensor source and physical limits, independently reviewed XMRig binary, process containment and shutdown behavior, external energy measurement if available. Windows currently requires a trusted external JSON exporter; no fabricated values, no disabling sensor requirement. Validate freshness, provenance, continuity, stop behavior without mining first. Read-only diagnostics are not evidence of physical safety.
4. Only following separate approval and validated safeguards, design and review supervised bounded local benchmark before considering mining. No autonomous launch, no background or remote mining, no production payout or profitability claim from synthetic tests.
5. Real mining evaluation requires separate explicit operator consent, validated local hardware, pool eligibility and address/network checks, independently verified security, physical and legal review. Reconcile actual receipts and costs separately. No schedule or guarantee for payout or profit.

Keep all commercial requirements deferred, not misrepresented as approved. Do not claim commercial code signing is a requirement to run reviewed Python source in an appropriate personal test environment. No independent review or physical acceptance inferred from this change.

Owner local OS evidence: Intel Core 3 100U, 6 physical/8 logical cores, 7.65 GiB RAM, Python 3.12.10, Windows 11 Home; observed free RAM below 1 GiB, local daemon subsequently stopped, wallet remote mode. LHM showed physical readings; supplied short CSV has one-second timestamps, not stability evidence. Passive LHM diagnostic is separate from engine; no mining or physical approval. See TELEMETRY.md. Unit workflow duplicate run key from combined branches corrected, fresh exact CI required.

Passive rotation review added to account for observed fragmented LHM logs and memory pressure. Prioritize ordinary idle thermal assessment, normal app closure and manufacturer support if high temperatures recur. No imposed workloads or mining while thermal and memory flags remain unresolved. This is diagnostic, not an integrated runtime guard or permission to benchmark.
