# Technology roadmap and dependency policy
## Layered stack
Python: retain research/economics/controller coordination. Rust: evaluate native foreground lifecycle, verified child containment and OS integration using harmless test executables first. C/C++: external XMRig/RandomX, no custom consensus change. Native JS/CSS/HTML and SQLite remain default; TypeScript checking optional at development time, not a shipped browser framework. Bash/PowerShell for packaging diagnostics. No cloud mining, remote execution, mandatory ML service or wallet custody.
## Candidates (not installed)
- pytest/Hypothesis: property-based tests for parser, numeric and state invariants; preserve unittest suite.
- mypy or Pyright: incremental typing, especially data boundaries.
- Playwright: browser-only local analysis E2E on Windows/Linux, keyboard accessibility, failure responses.
- pip-audit, dependency review, Dependabot, CodeQL: supply-chain and static security checks, reviewed updates, no automatic merge.
- psutil: optional read-only resource measurements; distinguish CPU/package telemetry and measured wall power.
- NumPy/SciPy: optional research extra only if benchmark and numerical validation justify; do not force on base package.
- Rust cargo fmt/clippy/test, cargo audit, proptest: when a native prototype exists. Use platform APIs documented by Microsoft/Linux; test with inert children, no mining in CI.
- PyInstaller or native installer tool: compare size and startup, separate build environment, signed artifacts, SBOM, checksums, uninstall and rollback.
## Gates
Each dependency needs purpose, license, supported Python/OS, pinned resolved versions, reproducible install, review and measurements of size/CPU/RAM where relevant. Keep base runtime dependency-free until proven need; tools for testing/building are separate. No claim that adding languages produces better energy efficiency. No release without actual hardware and UI evidence, permissions and security review. Use official documentation, not unreviewed third-party executables.
## Next sequence
0.9.3 rewards dashboard; 0.9.4 unify advisory models; 0.9.5 native systems feasibility; 0.9.6 advanced quality engineering; 0.9.7 resource/performance measurements; 0.9.8 packaging; 0.9.9 audit; 1.0 RC independent physical validation. Introduce native code only after design review and test evidence. No production mining in CI.

## Native feasibility v0.9.5
Rust/Cargo, Rustfmt and Clippy configured for standalone inert lifecycle tests in CI. No external crates or Python runtime dependency. Windows/Linux OS-level containment, measured overhead and integration remain open. See NATIVE_SYSTEMS.md.

## v0.9.6
Hypothesis, pytest, mypy, Playwright and pip-audit configured in dedicated development manifests and CI. No new runtime dependencies; CodeQL, psutil, scientific accelerators, full locking and installer tooling remain gated by their respective phases.

## v0.9.7
psutil 7.2.2 is configured as developer-only profiling dependency, with standard-library clocks/tracemalloc and fixed fixtures. NumPy/SciPy, native acceleration, packaging/signing and full audit remain gated by measured need and later phases.

## v0.9.8
Experimental analysis-only wheel and PYZ using existing setuptools/wheel and stdlib ZIP. No additional runtime dependencies or native executable. Explicit package scope, checksum manifest, limited SBOM, install/uninstall smoke gates and CI artifacts. Signing, license review, native installer and full inventory remain open.

## v0.9.9
CodeQL v4 for Python/JavaScript and two Python version dependency audits configured. No runtime dependencies added. Remaining gates: review actual alerts, independent audit, full inventory/lock, licensing/signature, native OS containment and authorized physical validation.
