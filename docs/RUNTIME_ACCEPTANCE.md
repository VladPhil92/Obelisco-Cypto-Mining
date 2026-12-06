# RC12 — Runtime Optimization & Acceptance

RC11 commit 4a2efa5d304d5b29c7265845f18a73bd88167e0f passed seven workflows and 24 jobs, including actual native graphical delivery (47609366188). RC12 current CI pending.

## Responsiveness
Explicit verification/install/remove uses a single non-daemon worker for local file I/O and a one-result queue. Only the Tk main thread updates widgets. Inputs are snapshotted after the user selects an operation, confirmation remains explicit, all controls are disabled while busy, overlapping operations are refused and window close is blocked until completion. Polling at 40 ms is limited to the active operation; no permanent worker, autostart, network calls or mining. No force cancellation during mutation: interruption may leave partial files, requiring manual review as before. Worker exceptions become visible failure status. This improves responsiveness, not necessarily throughput. Actual Tk CI tests hold a verification briefly using an inert synchronization gate, prove a Tk event can run during it, verify disabled controls, and repeat existing install/remove acceptance.

## Native runtime measurements
Build-only psutil (existing pin 7.2.2) samples only the generated executable's gui-check process every ~20 ms, three repetitions, 30 second deadline per run. Captured output is validated, no workspace initialization, no arbitrary executable selection in end-user interface. Wall time includes launch, Tk creation, layout, close and process exit; not time to first visible frame or a guaranteed cold start. Maximum sampled RSS is not true peak or total system/child-process RAM. Missing RSS samples are null, not zero. No energy/temperature or throughput claims. Values are stored in native-manifest.json smoke_metrics.gui_runtime_profile, included in existing checksum index. Report scope and basic evidence are checked by native verifier. No new user runtime dependencies; psutil remains build-only and outside staged analysis modules.

## Open gates
No package size reduction or measured speedup claimed until comparative evidence exists. Full manual accessibility, clean-machine and platform tests, independent security review, full component SBOM/license review, owner license decision, provenance and signing, icon and final installer remain pending. No public stable or physical mining release.
