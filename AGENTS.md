# Obelisco repository instructions

Scope: all contributors and coding agents. Read README and docs/ARCHITECTURE.md before editing. Maintain Python 3.10+ and Windows/Linux support. Keep research/desktop offline and separate from explicitly authorized local execution. Never run mining or XMRig in CI, cloud or third-party hardware; tests must mock process launch. Never weaken consent, thermal checks, duration limits or binary verification. Never add autostart, covert execution, remote workers, credentials or a default wallet. Do not use synthetic results as measured evidence.

Use a small reviewable change, add regression tests, update docs and version consistently. Run:
    python -m ruff check obelisco tests
    python -m coverage run -m unittest discover -s tests -v
    python -m coverage report -m
Do not claim passing tests without logs. Report outstanding hardware validation, data provenance and model assumptions. Prefer stdlib; add dependencies only for justified functionality and pin versions. No external agent installation, privileged changes, secrets or paid services without authorization. Agent profiles/skills are repository configuration, not running agents.

For frontend/backend and releases, read docs/WEB.md and docs/PRODUCT_PLAN.md, use local-console and release-readiness skills. No browser mining endpoints, no private wallet keys, distinguish estimates from payments. Verify CI logs and retain Python 3.10 compatibility.

Use reward-reconciliation for payout accounting. Never infer wallet balance from historic payments; never mark operator-imported events as verified on-chain.

Before marking a phase complete consult docs/PHASE_GATES.md. Cite exact commit and CI evidence. Never infer completion from file count or passing tests alone; retain physical and independent review gates.

Use native-lifecycle and dependency-governance skills; consult docs/TECHNOLOGY_ROADMAP.md. New dependency proposals must document purpose, license and cost; do not auto-merge Dependabot updates. No automatic marker removal or remote execution.

For rewards batches use financial-data-integrity; retain exact atomic units, reject conflicting duplicate records, never sum historical report snapshots or infer a wallet balance. Dated valuation is not realized profit.

Use model-integration for joint studies. Do not join unrelated experiments by thread count, mix provenance or allow economic scores to override hard constraints. Current roadmap is PHASE_GATES.md.

Native prototype: read docs/NATIVE_SYSTEMS.md and rust-engineering skill. Test only fixed inert fixtures, no arbitrary executable/PID and no mining in CI. Keep Rust separate until independent integration and physical safety review. Verify both native and Python workflows after dependency merges.

Quality v0.9.6: use property-based-testing, browser-testing and static-quality-audit skills. Run dedicated quality CI and preserve existing unittest/native gates. Browser testing is loopback-only with disposable data. Never suppress failures or vulnerability findings to mark a phase complete. Development-only tooling is not a runtime dependency.

Performance v0.9.7: use performance-profiling and memory-optimization skills. Profile only fixed offline analytical fixtures in CI. Separate timing and allocation runs; record output equivalence and environment. Do not treat process CPU or RSS as wall energy or mining efficiency. Avoid adding accelerators without measured need.

Distribution v0.9.8: use cross-platform-build and sbom-integrity. Maintain analysis-only artifact allowlist; never bundle miner or operational modules. Verify isolated installation, uninstall and data preservation. No public release or signing claim without license/owner decision and evidence.

Security v0.9.9: use codeql-review and adversarial-regression. Consult docs/SECURITY_AUDIT.md. Verify scans and actual alerts separately, preserve dependency checks and explicit distribution allowlist. Do not infer full security certification or operational readiness.

RC1: use release-evidence and RELEASE_CANDIDATE.md. Audit resolved target and scanner separately. Doctor read-only; first-run preserves existing files. No operational modules in distributed artifacts and no stable release until gates satisfied.

Visual identity: use brand-identity skill and brand/README.md for all interface and documentation changes. Preserve logo artwork and contrast, do not add external font/icon CDNs or fictional live mining indicators; check local asset budget and browser/desktop regressions.

RC2: verify source-member equivalence, package UI evidence and static asset digests. Use actual installed/portable analysis-only artifacts and loopback-only browser tests. Do not treat screenshots or scans as physical validation, signatures or independent audit. See docs/RC2_ACCEPTANCE.md.

Workspace: preserve official identity and explicit report provenance. Use market-data-integrity and blockchain-market-researcher for offline market research. No automated trading, custodial keys, or invented live indicators. No new external runtime dependencies.

RC4: use scientific-evidence skill for paired evidence. Preserve fixed planned scope and failure records, never silently omit incomplete blocks, distinguish nominal inference from measurement uncertainty and independent validation. No mining in CI.

RC5: use release-verification and docs/RELEASE_READINESS.md. Verify download integrity from trusted source before execution, preserve user data, keep start explicit and foreground-only. No stable release or authenticity claim without independent evidence.

RC6: use desktop-experience skill. Launcher and preferences are analysis-only, explicit and local. Preserve visual identity and user data. Verify installed Tk smoke, keep CLI/web fallback, no native installer or physical claims without evidence.

RC7: use native-distribution skill and NATIVE_DISTRIBUTION.md. Build from staged analysis allowlist, no arbitrary execution, no mining, no autostart. Verify actual native build logs and retain legal, clean-machine, signature and physical gates.

RC8: use final-acceptance and docs/FINAL_ACCEPTANCE.md. Require actual generated archive roundtrip before smoke, maintain resource allowlist and record inventory scope. No public stable release or mining activation; record unresolved gates.

RC9: use product-delivery skill. Keep delivery explicit and scoped to verified analysis program files in new versioned folders. No startup hooks, privileged installation, arbitrary recursive deletion or mining. Distinguish developer-side utility from native GUI installer.

RC10: use release-governance skill. Keep generated evidence separate from external approvals; verify native archive without execution before delivery. No license selection, signature, complete SBOM, independent review or public/operational authorization inferred from CI.

RC11: use product-integration skill. Graphical delivery stays in reviewed checkout, rechecks each operation, explicitly confirms exact target, never launches binary or creates shortcuts/services. Record GUI CI separately from clean-machine, independent and legal/physical evidence.

RC12: use runtime-acceptance skill. GUI delivery runs one explicit local I/O operation and returns results on Tk thread, no persistent workers. Measure trusted generated GUI-check process only; no inferred energy, physical, or commercial advantage. Keep independent and legal review gates open.

RC13: use workspace-reliability skill. Explicit bounded logical backups, source history read-only, restore only into new workspace, no overwrite or arbitrary archive extraction. Preserve data, disclose backup exclusions and partial-write risks. No operational authorization.

RC14: follow docs/EXECUTION_PLAN.md. Freeze feature expansion after CI acceptance; prioritize real analytical usability and independent acceptance evidence. Keep backup operations explicit, non-overwriting and local. No mining-enabled distribution or physical/commercial claims inferred from CI.

RC14 hito B: preserve exact-commit historical evidence, separate provenance permissions from build, attest only verified analysis artifacts from main; no PR signing, no executing artifacts in attestation job, no signing/public approval claims without logs and independent evidence.

RC14 delivery verification: use docs/DELIVERY_VERIFICATION.md; reviewer-side trusted gh only, fixed repository/workflow/ref/commit, exact file integrity and all five verified attestations. Read-only verification job, no signing permissions, no executable launch or approval inferred.

RC14 consolidation: preserve one canonical pin per dependency; do not merge conflicted dependency PRs. Enforce cumulative backup limits before allocating history payloads and validate exact history schema. Validate native inventory entry structure and required acceptance evidence. Record actual CI results; no independent audit inferred.

RC14 local acceptance: only explicit synthetic analysis in a new directory, no overwrite, no mining/stress workloads. Record reported hardware and wall times separately from independent physical measurement; never claim local user acceptance from CI.

RC15 instrumentation: read-only bounded local inventory, known sensor channels with source and scope, no inferred wall power or CPU junction temperature. Declared meter intervals separate from OS readings and independently verified evidence. No active mining, stress, privilege, persistent monitor, hardware control or physical/operational approval.

RC16 dashboard: manual single snapshot only, separate declared historical energy from current power, never fabricate readings or authorize operations. Keep no workspace writes, automatic monitoring, mining or new network endpoints. Test actual Tk and web behavior in packages.

RC17 measurement evidence: accept only bounded chronological nonoverlapping whole-system intervals; explicit declared absolute errors, no gap extrapolation, no calibration/physical approval inferred. Separate temperature location and historical mean watts from instantaneous sensors. No mining, workloads, hardware controls or profitability claims.

RC18 cost study: fixed declared effective tariff, bounded decimal monetary ranges, unknown costs/receipts null, no gap extrapolation or workload attribution, conservative arithmetic only. No mining, forecast, verified realized profit or operational authorization.

RC19 treasury: offline CLI review only, no private keys/credentials, default payout address, wallet ownership claims, transfers, or automatic provider connections. Validate original Keccak checksum against documented vectors; keep destination an intention and rewards/costs separate. No wallet configuration modification, no balance/profit inference, no mining in CI. See docs/TREASURY_ENGINE.md.

RC20 pool adapter: keep packages offline, source-only explicit fixed-host HTTPS GET with separate address disclosure consent, no polling or credentials, bounded input, mocked network in tests. Never equate cumulative pool payments or first page with wallet balance. No payout policy inferred or changed. See POOL_INTEGRATION.md.

RC21 payment review: strict normalized public financial fields only, no wallet RPC/network/private keys or raw exports. Match declared scope, fingerprint and time; exact atomic units, TXID uniqueness, explicit eligibility and unresolved states. Never infer chain verification, wallet sync/ownership, completeness, spendable balance or profit. Suppress aggregate/reward reconciliation on inconsistent pool capture. See PAYMENT_VERIFICATION.md.

RC22 profitability: distinguish payout cohort from production and whole-account cash flow. Require nominal full measurement coverage, supported first-page coverage, declared scopes, eligible records and known expenses before surplus; no pending rewards, conversion/price verification, annualization or trading. No double-count fees or infer true profit. CodeQL covers stacked PRs too. See PROFITABILITY_ENGINE.md.

RC23 exchange gateway: offline conditional route checks only; no exchange API/credentials/destination address, order, signing or transfer. No direct XMR to Binance. Exact atomic units and matching network/asset, conservative fee/minimum checks, unknown inputs block, declared quote/policy times not live freshness. No bypass of account/legal restrictions, no provider recommendation or inferred balance/profit. See EXCHANGE_GATEWAY.md.

RC24 treasury dashboard: recompute from one bounded local dossier, require exact provenance/scope/fingerprint/plan and repeated-input equality. Never sum snapshots or link independent periods/conversion budgets. Start blank; explicit synthetic demo, import, clear. No raw addresses, TXIDs, fingerprints, scope labels or provider payloads in projections; no persistence, background monitoring or network. Preserve brand and package allowlist. See TREASURY_DASHBOARD.md.

RC25: freeze feature expansion; exact-commit CI, verified delivery, independent review and explicit new-directory synthetic acceptance only. Retain failures, never infer external gates or actual profit. No new operational modules or user-data overwrite. See INTEGRATED_ACCEPTANCE.md.

RC26 acceptance tooling only: passive ordinary idle baseline, explicit three slots including failed/not-run, cumulative meter difference with conservative per-reading errors, no workload/control/mining. Evidence references are unverified; no physical/calibration/operational approval. See PHYSICAL_VALIDATION.md.

RC27 acceptance preparation only: fixed counterbalanced 12 pairs, declared preregistration digest and matched scope, retain safety stops and all missing trials; conservative H/J and H/s bounds, no aggregate when blocked. No workload, configuration application, mining or operational authorization. See SUPERVISED_COMPARISON.md.

RC28 acceptance preparation only: separate RC27 covered-window unit electricity costs and RC22 payout-cohort thresholds; conservative decimal bounds, zero denominator unknown, no cross-study production attribution, pending rewards, projections, trading, realized profit or authorization. See FINANCIAL_VALIDATION.md.

RC29 scope freeze and remediation: retain adverse complete valid comparison statistics and unit costs separately from failed targets; invalid/unsafe/incomplete evidence still suppresses aggregates. Validate wheel entry point and metadata, retain post-safety-concern blockers. No release, signature, license choice or independent approval inferred. See RC29_RELEASE_AUDIT.md.

RC30 owner-requested performance remediation: preserve RC29 frozen build and analytical semantics, exact reference outputs, bounded temporary weights/shared GP factors, new-workspace-only history index and strict logical backup schema. No mining, new runtime dependency, or claimed physical speedup. See RC30_PERFORMANCE.md.

RC30 signing readiness: preserve frozen unsigned evidence, no signing credentials, no trust-root installation or protection bypass. Reviewer-only Windows signature screening; exact independent certificate and binary digests; no publication/operational authorization. Real signing requires owner approval and new provenance/inventory.
Owner scope clarification: personal use only, no commercial release or paid certificate prerequisite. Defer commercial gates, preserve applicable internal-use terms, independent source/security review and exact provenance, OS protections, local explicit consent and physical safeguards. Developer-only personal_preflight is read-only, redacted and never authorizes execution. See PERSONAL_ACCEPTANCE.md.

Personal LHM diagnostic: bounded read-only CSV inspection, explicit offset, sensor ID/label matching, strict freshness/continuity, no raw operator logs, no engine adapter/export, power scope separated, no mining or physical approval. Fix duplicate CI run key; verify exact CI.

Personal rotation review: bounded passive multi-file snapshot, conservative duplicate peaks/minimum memory, retain gaps and stale flags. No live sensor, exporter or runtime guard; no raw owner data, no workload authorization. Applicable independent review and physical safeguards unchanged.
