# RC7 — Native Distribution (internal analysis-only candidate)

RC6 commit 634f5a0dc748154da3d8cdd07964e95f15e3cc72 passed all six workflows (22 jobs). RC7 adds PyInstaller 6.22.3 as a build-only dependency and OS-specific onedir packaging on Windows/Linux Python 3.12. Do not install PyInstaller in the end-user environment. It bundles Python/Tcl-Tk and collected libraries. No mining engine, operational modules, Rust prototype, credentials, autostart, privileged system changes, native MSI/deb installer or public stable release. Windows intentionally uses console bootloader; default no-argument entry opens the branded Tk launcher. Linux requires compatible OS libraries and display. No claim of cross-distro compatibility.

Build from reviewed checkout in isolated development environment:
    python -m pip install -r requirements-native-build.txt
    python -m tools.build_native dist/native

Linux graphical CI runs under Xvfb. Build uses a temporary source allowlist shared with the analysis wheel, explicit excluded modules, onedir, no UPX. Embedded application module names and resource payloads are checked before relocation. Smoke tests run the relocated executable from outside checkout, check readiness, doctor, GUI creation/closure, initialize examples, run all 12 modules, reject mine/benchmark and verify removal preserves workspace. The GUI check opens/closes Tk without intentional data writes; not a full accessibility review. The test uses the bundled runtime, but runners also have Python installed, so a clean machine without Python remains an acceptance gate.

Windows artifact ZIP and Linux TAR.GZ preserve the onedir layout (Linux symlinks retained within bundle). Extract the entire archive into its own local folder; do not move the executable away from _internal. Native manifest records archive bytes, digest and declared source commit, not publisher authentication. Artifacts are internal experimental CI outputs retained 14 days. No signing or public release. Exact archive extraction smoke and independent provenance review remain pending. The existing verifier applies to Wheel/PYZ, not native archives; compare native manifest digest with independently trusted evidence before extraction.

Dependency audit now includes native build requirements in existing Linux target environments. Does not cover Windows-specific build dependencies, bundled interpreter/Tcl/Tk, OS libraries, or native binary CVEs comprehensively. PyInstaller has a distribution exception; review actual licenses and notices of bundled components and Obelisco ownership before public distribution. No license choice inferred. Runtime size/performance and clean-system Windows/Linux tests remain open. Native installer, icon resource and digital signature pending. Physical validation and actual mining not performed.

Current RC7 CI pending.

RC8: absolute resource paths fix RC7 failure; exact resource sets and generated archive roundtrip now required before smoke. Actual generated file inventory and archive/diagnostic metrics accompany artifacts. Linux runner Ubuntu 24.04. See FINAL_ACCEPTANCE.md. Prior note on pending roundtrip superseded by implementation, not by verified CI evidence.

RC9: optional verified developer-side per-user delivery tool, tested with the actual extracted candidate in native CI. See PRODUCT_DELIVERY.md. Not a signed installer or GUI wizard.
