# Obelisco 1.0.0rc1 — analysis-only candidate

Candidate for local analytical evaluation, not a validated mining release. No public stable release, signature or license choice. Python 3.10+ portable PYZ/wheel; no miner or operational modules. Keep separate from development distribution. Review exact CI results and artifact checksum before installation. No mining in CI.

Commands from verified packaged artifact:
    python obelisco-analysis-1.0.0rc1.pyz doctor
    python obelisco-analysis-1.0.0rc1.pyz first-run
    python obelisco-analysis-1.0.0rc1.pyz web

doctor is read-only: package assets, local hardware metadata and presence/equality of seven known example files; no physical sensor measurement. first-run initializes absent examples without replacing modified files and runs doctor; it does not start web or mining. Explicit web command opens loopback only. Modified example is not evidence of maliciousness. Report contains hardware metadata and local workspace path; review before sharing.

## Acceptance gates
| Gate | Evidence required | Status |
|---|---|---|
| Software | Exact commit, all workflows passed, CodeQL alerts reviewed | Pending current CI |
| Distribution | Wheel/PYZ install, doctor/first-run, data preservation and uninstall | Pending current CI |
| UI | Chromium and actual packaged interface review, Tk if supported | Prior Chromium passed; packaged UI pending |
| Physical hardware | Owner-authorized machine, independent sensor calibration, wall-energy meter, safety review | Not performed |
| Scientific claims | Preregistered controlled study, raw measurements, uncertainty, independent comparison | Not performed |
| Financial claims | Actual attributable payments, costs and dates; no custody | Not performed |
| Legal/security | License, signature, full inventory, independent audit and native containment | Pending |

Synthetic reports and CI time do not establish physical efficiency. No operational authorization from doctor or first-run. Experimental source-code engine not included in candidate. Previous audit remediation documented in SECURITY_AUDIT.md and PHASE_GATES.md. No suppressed findings.

## RC2
See RC2_ACCEPTANCE.md for packaged browser tests, source-content verification and remaining gates. RC1 branded revision passed all workflows. Current candidate version 1.0.0rc2; replace RC1 filename in example commands with the exact verified RC2 artifact name.

## RC3 / RC4
RC3 workspace/market module and RC4 offline paired evidence review extend the analysis-only candidate. Use exact verified 1.0.0rc4 artifact name, not the old RC1 examples. RC4 is not physical or scientific validation itself; see SCIENTIFIC_EVIDENCE.md for evidence limitations.

## RC5
Use the exact 1.0.0rc5 artifact after verification from a trusted checkout. See RELEASE_READINESS.md for start, verification and remaining gates. No stable release or physical approval.

## RC6
Graphical launcher and local preferences, verified analysis-only packages remain Wheel/PYZ. See DESKTOP_EXPERIENCE.md. No physical approval or stable release.

## RC7
Internal native onedir distribution configured on Windows/Linux; see NATIVE_DISTRIBUTION.md. Retain existing Wheel/PYZ and explicit analysis-only constraints. No native installer, signature or stable release authorization.

## RC8
Native archive roundtrip and exact inventory gates, see FINAL_ACCEPTANCE.md. Analysis-only internal candidate; no stable or operational approval.

## RC9 / RC10
RC9 verified per-user delivery passed CI. RC10 adds generated review leads and a read-only native release verifier. See PRODUCT_DELIVERY.md and RELEASE_GOVERNANCE.md. External approval gates remain pending.

## RC11
Graphical delivery assistant in reviewed source checkout, with explicit confirmation and actual package CI. See PRODUCT_INTEGRATION.md. No public release or signed installer.
