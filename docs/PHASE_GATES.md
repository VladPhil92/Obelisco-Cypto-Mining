# Obelisco — matriz de aceptación y cierre por fase

Implemented = code published; software verified = exact CI commit passed; experimental validation = independent measured data; complete = all gates including physical, UI, legal and distribution evidence where applicable. Never label a phase 100% solely from CI.

Baseline evidence: commit a24e716d7045db26ee8bbc89e0077fbe81a91388, Actions run 47595082972, success in Windows/Linux Python 3.10/3.12. Windows 3.12 log: 121 tests, 71% aggregate branch-enabled coverage. Applies to that commit.

| Phase | Software delivered | Remaining acceptance |
|---|---|---|
| 0.1 | CLI/economics/XMRig adapter | Real local execution, accepted shares, bounded stop |
| 0.2 | Sensors, safety and CSV | Physical mapping/accuracy, wall meter, device failure tests |
| 0.3 | Offline paired analysis | Synchronized counters and independent paired confirmation |
| 0.4 | RC digital twin | Physical calibration and held-out loads |
| 0.5 | Discrete GP comparison | Independent synthetic suite and measured evaluation |
| 0.6 | RC identification and bands | Independent hardware datasets, drift evaluation |
| 0.7 | Registry, economics, dispatch | GPU/ASIC analysis only, real backend compatibility |
| 0.8/0.8.1 | Tk/browser, SQLite, package | UI interactions, accessibility, measured overhead |
| 0.9.0 | Noncustodial reconciliation | GUI ledger, real payment evidence, audit/signing |
| 0.9.1 | Strict configuration/HTTP/sensor JSON, preflight, history schema | Parent-crash containment, permissions, full audit |
| 0.9.2 | State machine, persistent per-user marker, status and mock tests | Orphan containment, physical verification, audit |
| 0.9.3 | Shared dashboard, offline batch reconciliation, dated COP valuation | Actual UI, provider-specific adapter, real payment evidence |
| 0.9.4 | Integrated synthetic advisory and numeric regression checks | Independent physical validation |
| 0.9.5 | Standalone Rust inert lifecycle prototype and CI | Actual native OS containment and integration review |
| 0.9.6 | Property tests, scoped typing, Chromium E2E, dependency audit | Exact CI results, broader typing/accessibility, transitive lock and independent audit |
| 0.9.7 | Fixed offline workload profiling, backend idle/status measurements, reproducibility tests | Physical PC and browser overhead measurements, matched comparison and power meter |
| 0.9.8 | Analysis-only wheel/PYZ, artifact hashes, limited SBOM, isolated install/uninstall checks | Packaged graphical checks, native installer, signature, license decision, full SBOM |
| 0.9.9 | Scoped internal audit, CodeQL Python/JS, expanded dependency audit, HTTP/history/archive regressions | Latest CI and alerts review, independent security review, full inventory, process containment and physical evidence |
| 1.0 | Planned | Authorized physical experiments, measured H/J, comparative evidence |

## Gate protocol
Run lint, all regression tests, dependency checks and installed-package smoke tests for supported platforms. Record exact commit and actual logs. Add tests for critical uncovered failure branches. Run actual UI and resource checks. Separate synthetic and measured inputs. No mining in CI. Keep financial and operational claims blocked until evidence. Obtain owner license decision and independent review before stable release.

## v0.9.1 review
Reinforced strict JSON for config, sensor, HTTP envelopes and stored reports; strict session parameter types, finite supervisor measurements, second preflight, schema checks, termination race. Remaining risks include local filesystem races, executable substitution between check and start, parent-process crash, cross-process exclusion, external sensor accuracy and independent audit. The loopback boundary does not protect against a compromised local account. No complete audit claimed.

Additional v0.9.1 hardening: all five JSON research/reward loaders use common strict byte-bounded parsing; both CSV readers require exact unique headers, bounded rows and file size; CI verifies installed package resources in isolated Python mode. New test evidence pending for latest commit.

CI regression: run 47595534402 on intermediate commit bed362d exposed that Python 3.12 Linux accepts nesting rejected by other interpreters. Added explicit 64-container depth limit before parsing and boundary/quoted-string tests. Recheck latest commit; do not classify the intermediate run as passing.

Verified v0.9.1 commit 96adaaf7095ea1726e67e09897a82921d62457d3, run 47595645108: four jobs successful; Ubuntu Python 3.10 log 138 tests, 74% coverage. Latest v0.9.2 evidence pending.

Verified v0.9.2 commit 613ac410f4c8556b153cf9d6702d808aaa4641d8, run 47596138516: all four jobs successful. Windows Python 3.12: 151 tests, 79% aggregate coverage. v0.9.3 CI pending.

Verified v0.9.3: commit ae5c6529d5f59b007949a48aadf29609e8a49f41, run 47596471966, four jobs successful, Ubuntu Python 3.12: 165 tests and 79% coverage. v0.9.4 evidence pending.

Additional v0.9.4 review: common bounded snapshot reader, portfolio derived-ratio overflow rejection, HTTP integration regression. Latest CI evidence pending.

Verified v0.9.4 commit ebc5b26cc3e6e93f9e6c4c54028c0f028e894f29, run 47597024218: all four jobs successful; Ubuntu Python 3.12: 177 tests and 80% aggregate coverage. Dependabot PRs #1–#5 individually passed and merged; #4/#5 conflict resolution preserves all upgrades. Combined CI pending at merge 5ba67bada34db21a406da14f6dec424be96a566f. v0.9.5 native CI pending.

Verified v0.9.5 Python run 47597575154: four jobs passed, 177 tests, 80% coverage. Native run 47597575137 failed Rustfmt before compilation on both platforms. Formatting corrected in 5e974a257660dee2949b236924bb297e1d1265db; native run 47597749188 and Python run 47597749220 both completed successfully. Combined PR merge run 47597435297 passed. v0.9.6 quality jobs pending.

v0.9.6: Python run 47598025954 and Rust run 47598025957 passed. Both Chromium jobs passed in quality run 47598025993; dependency audit identified five findings in pytest/setuptools/wheel. Update direct pins to reported fixed versions (pytest 9.0.3, setuptools 84.1.0, wheel 0.46.2), including build-system manifest. Audit and regressions must rerun; no advisory ignored.

v0.9.7: added isolated psutil performance manifest, offline profiling on Windows/Linux, five regression tests and documented measurement limitations. Audit includes performance dependencies. Latest results pending.

Verified v0.9.7 commit 7bbc4eee01e590170e8477386980cd6cfca53ff4: runs 47598340571–47598340574 all successful (15 jobs). Performance idle RSS after: Windows 30945280 bytes; Linux 30625792 bytes; idle CPU one-core 0.0% recorded / 0.0160758%; startup 37.457 / 5.382668 ms. CI only. v0.9.8 distribution evidence pending.

v0.9.8 initial distribution run 47598765663 passed Linux 3.10/3.12 and uploaded artifacts; Windows 3.12 failed decoding console output under isolated Python. Fix ASCII-safe JSON and explicitly select UTF-8 in smoke subprocesses; require new matrix evidence.

Verified v0.9.8 corrected commit d4ba48e9c1f8f4c39caadaf4a1cc7d3653db05ef: all 19 jobs passed in runs 47598869831, 47598869832, 47598869857, 47598869860, 47598869886. v0.9.9 internal review and new regression evidence pending.

Verified v0.9.9: 20/22 CI jobs passed; JS CodeQL extraction failed (47599319385) and 3.10 dependency audit found 44 advisories in scanner transitive filelock 4.1.0 (47599319386). Python CodeQL completed but alerts API inaccessible. Remediation: isolate scanner on Python 3.12 with filelock 4.3.0 and audit scanner plus exact resolved target inventories separately. Improve source layout of condensed JS without changing logic; extraction cause not confirmed. Require new CI, no suppressed findings.

1.0.0rc1: analysis-only candidate with read-only doctor and first-run initialization, exact package smoke tests, no physical or stable release authorization. CI pending. See RELEASE_CANDIDATE.md.

Branded RC1 2ed488e1c86bcccdf9d00b88e711cbb4a1853246: all six workflows successful (47600708092, 47600708137, 47600707971, 47600707975, 47600708008, 47600708149). RC2: exact packaged source payload verification, asset SHA-256 and actual packaged Chromium checks configured. New CI pending; CodeQL alert review and independent/physical/legal gates remain open.

RC2 corrected revision d6c6f5af99a5d0cbac8845cb583402653fdbdab6 passed all six workflows (22 jobs). RC3 workspace and offline market/network expansion added; latest CI pending. Physical validation not performed.

RC3 ac86366a54a07a57ca3a2df315cc9a15785de3a1: six workflows successful (47602565442, 47602565338, 47602565366, 47602565315, 47602565290, 47602565266). RC4 scientific evidence review: fixed paired study, uncertainty and declared electricity cost; current CI pending. Physical tests, independent review, licensing/signature and alert review remain open. See SCIENTIFIC_EVIDENCE.md.

RC4 2ab223a7c69e17372a221f79a569295ceeda31a6: all six workflows successful (47603480501, 47603480467, 47603480459, 47603480464, 47603480468, 47603480446). RC5 adds pre-execution integrity verifier, distribution guide and explicit local start. Current CI pending; independent review, signature, licensing, native installer and physical evidence still open. See RELEASE_READINESS.md.

RC5 61cf823876f9016e6423444021b8122b27666078: all six workflows successful (47604250033, 47604250039, 47604250053, 47604250080, 47604250018, 47604250013). RC6 graphical launcher, preference persistence and installed Tk smoke checks; latest CI pending. Native installers, signature, license and independent/physical validation remain open. See DESKTOP_EXPERIENCE.md.

RC6 634f5a0dc748154da3d8cdd07964e95f15e3cc72: all six workflows successful (47605048002, 47605047959, 47605048003, 47605047995, 47605047940, 47605048018). RC7 PyInstaller onedir internal builds, relocated executable and GUI smoke, native archive digest. Latest CI pending; clean OS without Python, full bundled license/inventory, signature and physical validation remain gates. See NATIVE_DISTRIBUTION.md.

RC7 c8f942a0467f4ef1ea484004b2b69fcbe50b7824: six workflows passed, native distribution failed on both OSes (47606983335). Absolute resource path correction facc3d7b38e1418d67caa930b0d5e874cee0c401. RC8 archive roundtrip, inventory and runtime metrics added; current CI pending. See FINAL_ACCEPTANCE.md.

RC8 8538e56d2e7cfed18e05a6fc9aacb163d2c4b261: all seven workflows successful (47607335352, 47607335379, 47607335389, 47607335449, 47607335395, 47607335407, 47607335448). RC9 explicit per-user delivery and actual artifact installation/removal CI; latest validation pending. See PRODUCT_DELIVERY.md. Native installer, legal/signing, independent and physical gates remain open.

RC9 b1e055350d75126815d4bbaf93d9dc2cf522f1ff: all seven workflows successful (47607769695, 47607769598, 47607769653, 47607769626, 47607769613, 47607769604, 47607769644). RC10 native governance metadata, exact delivery integrity verifier and pending review register. Current CI pending. See RELEASE_GOVERNANCE.md; no public authorization or legal/security/physical approval.

RC10 26f49f21522d0b3136a5c552b055f2f8a3a4fb17: all seven workflows successful (47608994626, 47608994641, 47608994682, 47608994603, 47608994678, 47608994652, 47608994721). RC11 graphical developer-side delivery and actual bundle Tk acceptance; current CI pending. See PRODUCT_INTEGRATION.md. All external review gates remain pending.

RC11 4a2efa5d304d5b29c7265845f18a73bd88167e0f: all seven workflows successful (47609366180, 47609366182, 47609366188, 47609366194, 47609366181, 47609366184, 47609366165). RC12 responsive graphical delivery and sampled native GUI diagnostic profile. Current CI pending. See RUNTIME_ACCEPTANCE.md. External review gates remain open.

RC12 669c0c1490d61efa8a747140d34aaa2bf3e258cd: all seven workflows successful (47609842041, 47609842100, 47609842153, 47609842077, 47609842147, 47609842083, 47609842051). RC13 logical workspace backup and recovery, exact package regressions; latest CI pending. See WORKSPACE_RELIABILITY.md. External review gates remain open.

RC13 79d99b5cda2a462d4ed504ce6b74b9fb761af5a4: all seven workflows successful (47610426729, 47610426722, 47610426757, 47610426771, 47610426762, 47610426715, 47610426710). RC14 integrated workspace center and finite execution plan. Current CI pending. See EXECUTION_PLAN.md. External gates remain open.

RC14 inicial 609a428d8846fd0831128d204942a5fa9027a5f4: 22/24 jobs, dos fallos de distribución Python 3.12 (run 47611092994, KeyError actions por ruta absoluta de widget Toplevel); corregida prueba con rutas relativas y ampliada aceptación. Revalidación pendiente. Registro manual LOCAL_ACCEPTANCE.md; revisión individual CodeQL y procedencia autenticada pendientes.

RC14 corregida e5f60b5f547a500857b1fe03c5db3b444576dd53: 24/24 jobs aprobados en siete workflows (47612054877, 47612054846, 47612054851, 47612054901, 47612054862, 47612054874, 47612054866). Hito A aprobado para este commit exacto. ACCEPTED_CANDIDATE.md registra artefactos y evidencia; no revisión independiente ni autorización operativa. Cambios posteriores exclusivamente documentales.

RC14 documento dfbaac018b8ee58052b79a5c77197b1571b96a36: siete workflows aprobados. Hito B incorpora trabajos aislados de attestation/verification de procedencia en main. CI de esta modificación pendiente. Sin cambio de código de aplicación, nueva compilación con commit propio; conservar evidencia histórica. PR Dependabot 6–9 separados.

Hito B follow-up: f9a4e9fbaaf73bdc35c575333692ef92ae068957 native builds 2/2 successful, attestation in progress at inspection (47640866422). Add reviewer verifier and read-only CI (28 jobs configured on main); latest evidence pending. Dependabot 6–9 passed on previous base; not merged. External gates remain open.

During publication, main advanced through externally merged Dependabot PRs. The new change preserves the current workflow and development dependencies; the open PRs at reconciliation were #9. Both platform attestation jobs of run 47640866422 completed successfully. Fresh combined-commit CI is required; no independent review inferred.

RC14 650274e44cb5a7456002f74f992cf9ecea66bf63: siete workflows aprobados, 28/28 jobs; native attestation and read-only verification succeeded (47641277366). Follow-up: CODE_CONSOLIDATION.md documents malformed PR #9, canonical dependency update and targeted backup/inventory corrections with ten tests. Combined CI pending.

RC14 e810e832c6a7fa5f260197f5afe80ae3cff03fea: all seven workflows successful (47641803249, 47641803279, 47641803229, 47641803269, 47641803265, 47641803273, 47641803298), 28/28 jobs. Local analytical acceptance tooling added in next revision, package and unit regressions pending. No physical acceptance.

RC14 880a61f3c4fc9aac3dee8a27916e98249d481507: 28/28 CI jobs passed (47642287524 native incl. provenance). User-provided local acceptance: 12/12 modules, 9 fixtures, history and backup recovery passed, 658.08 ms; synthetic analytical evidence, not independent hardware validation. RC15 read-only instrumentation and external declared meter import published; CI pending. See HARDWARE_INSTRUMENTATION.md.

RC15 6fe9704f2b4b487569168b2831e2a95255226a00: all 28 CI jobs successful (47645879707, 47645879584, 47645879532, 47645879588, 47645879595, 47645879596, 47645879630). RC16 read-only desktop dashboard and web hardware report presentation; CI pending. See HARDWARE_DASHBOARD.md. No physical validation.

RC16 ceaa26273e32f9d9ce43658ed5ff7e999f858c54: 28/28 jobs passed in seven workflows (47646496898, 47646496833, 47646496863, 47646496860, 47646496844, 47646496884, 47646496802). RC17 offline measurement study and uncertainty envelope added; CI pending. No measured energy or calibration verified. See MEASUREMENT_STUDY.md.

RC17 f211bdae04ee6d33eb40fa4f21a30a9ffcfa81b2: initial review 25/28 passed, three running, no failures (native run 47647301798 builds and attestations passed). RC18 offline declared cost study added; fresh CI pending. See COST_STUDY.md. No verified realized profit.

RC17 final inspection: all seven workflows completed successfully, 28/28 jobs. RC18 follow-up fixes the documented input example, adds extreme finite decimal precision and normalizes rounded zero, with two additional tests. Current combined commit CI pending.

RC19 proposed: offline treasury foundation, address checksum vectors, declared destination, separate reward and cost reports, package smoke. CI and independent review pending; no verified payouts, physical operation or live transfer. See TREASURY_ENGINE.md.

RC19 initial PR #10: native and wheel/PYZ verification failed because workflows still expected RC18; builds produced RC19. Updated workflow version/attestation archive expectations to RC19. Fresh CI required; no approval inferred.

RC20 proposed atop RC19 correction: MoneroOcean offline adapter plus explicitly consented source-only GET. No live wallet evidence, CI pending; all prior gates open. See POOL_INTEGRATION.md.

RC21 proposed: offline payment evidence comparison, exact amounts, confirmation/lock/double-spend states, no claims of verified funds. RC19 correction had 6/7 workflows successful at inspection, final quality pending; RC20 and RC21 CI pending. See PAYMENT_VERIFICATION.md.

RC19 corrected PR a0dc934c86455a806c6002160435783cd4b20117 and merged main 169980ccf0f8fb0d14e74ae6bfa84c3fa0f90c76: all seven workflows successful; native run 47649644153 build, attest and delivery verification passed on both OSes. RC20 4624b0bf8a5a0f900a95267d3bc3502de4189368 and RC21 819ef20afa3d134ff818e4ac57cc7602782478bd: six workflows successful each; CodeQL PR trigger filtered out non-main bases. RC22 extends CodeQL PR trigger to all bases, adds conditional cohort economics; fresh CI pending. No independent or physical acceptance.

RC22 720f2ef5149b808a44ad742b8ed454b60fc97f47: seven PR workflows successful including CodeQL (47650659153), native (47650659043) and unit tests (47650659081). RC23 proposed: offline manual exchange route review, synthetic package smoke, no orders/transfers or live provider claims. Fresh CI pending; independent, physical and legal gates open.

RC22 merged main e0b8152afc32c016d93542c798db3c9ee0efc80b: seven push workflows successful (native 47652373855). RC23 PR 5098012f4d4efbc89469e3b4cc1bb651c66ae148: seven PR workflows successful (native 47652312785, CodeQL 47652312758). Merged main c5c862fc252d26359ae0b119bcdab77127808f6e; post-merge CI pending at publication. RC24 proposed: offline integrated financial dashboard, exact dossier scope, explicit synthetic demo and import, installed/native GUI smoke. Fresh CI and independent physical/legal/financial acceptance pending.

RC24 PR b9cf39114f428255484c3b177e78a4439d667d55: seven workflows successful (native 47653234687, CodeQL 47653234619). Merged main c1db2a4b74f4ed5292086cc1b583f3f220e9218a; post-merge evidence pending at inspection. RC25 proposed: 16 integrated financial checks, existing 12 analytical modules and nine fixtures, explicit failure receipts and local acceptance guide. Fresh CI and all independent gates pending.

RC25 PR 01140ade5a95cc840535c4a94273b6aaf30c65b8: seven workflows successful (native 47654598924, CodeQL 47654598931). Merged main 9a2bebbcce3424b2b6fef436b2a6dcf586f4ec56; post-merge evidence pending. RC24 main push seven successful workflows including native 47654391242 and CodeQL 47654391204. RC26 proposed passive evidence protocol only, no actual measurement or external gate closure. Fresh CI pending.

RC26 PR 8e51a9275768e7429a742a3130d7bd29bb5644c1: seven workflows successful (native 47655217801, CodeQL 47655217747); merged main 6345634e3d6fde06c531ee0f2994568637fc939d, post-merge evidence pending. RC27 proposed offline paired comparison preparation only; new CI pending. No real trials or external gate closure.

RC27 PR e403782fda26344124ee8252ac9891294c8807d5: seven workflows successful (native 47655752102, CodeQL 47655752144); merged main eace8058c481c3f3142da618f20221a7c55099b6, post-merge evidence pending. RC26 main seven successful workflows including native 47655551616 and CodeQL 47655551624. RC28 proposed separate retrospective financial evidence review, no real measurements, payments or external gate closure. Fresh CI pending.

RC29 scoped internal audit and remediation stacked on RC28 while its PR CI remained incomplete. See RC29_RELEASE_AUDIT.md. Fresh exact combined CI and all external gates pending. No stable release.

RC29 merged main 031f967dc9289de23d44c7a752cf57ba3ee5c791 passed seven workflows, 28/28 jobs and both native delivery verification jobs; frozen record RC29_DELIVERY_EVIDENCE.md. RC30 owner-requested performance remediation on main 3c37f455, fresh CI and same-environment equivalence/timing pending; RC29 external gates unchanged.

RC30 main ab13ff885ec85e46a36d16a509e1da14cfc6bcd5 seven workflows successful, Windows/Linux native delivery provenance CI successful. Operator screenshots: five local SHA-256 matches, five gh attestation verification successes, Authenticode NotSigned, Defender custom scan reported 0 threats (2,349 files). Scope of actual scan not independently confirmed. Security UI revealed open High CodeQL alert #1 in source-only engine.py; targeted no-real-credential correction proposed. Do not dismiss the alert, claim independent review, authorize execution or substitute a rebuilt same-version artifact. See SECURITY_AUDIT.md.

Owner screenshot evidence: RC30 local five hashes and five attributions passed; Authenticode NotSigned, Defender zero detected threats; Dependabot and Secret scanning zero open alerts; CodeQL #1 Fixed via PR #23. Main 1163ad60 seven workflows successful. Signing preparation only; identity/provider, independent review, signed distribution and physical gates pending. See RC30_SIGNING_READINESS.md.
RC30 personal-use scope clarification: commercial signing/redistribution deferred. CodeQL #1 Fixed confirmed by operator, Dependabot/Secret scanning zero open at inspection; independent review still open. New source-only passive preflight proposed, fresh CI pending. No new runtime or artifact version. See PERSONAL_ACCEPTANCE.md.
