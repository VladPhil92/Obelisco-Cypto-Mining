# Packaging & Distribution v0.9.8

Experimental analysis-only artifacts for internal evaluation: pure Python wheel obelisco-analysis and portable .pyz. Both require Python 3.10+ already installed; they are not native Windows EXE/MSI or Linux system installers. The original development checkout/package remains distinct. Do not install both distributions in the same Python environment (shared module namespace). No PyInstaller, Rust binary, miner, process controller, autostart, administrator requirement, network installation or wallet keys are bundled. No change to existing development execution guard. Browser UI remains loopback-only. Tkinter is optional and requires OS support. The packaged entry point only exposes init/readiness/analyze/web/desktop.

From checkout, authorized development environment:
    python -m pip install -r requirements-dev.txt
    python -m tools.build_analysis dist/analysis
    python -m tools.smoke_distribution dist/analysis

Build stages an explicit module allowlist, copies only known synthetic fixtures and static assets, verifies archive members, produces SHA256SUMS and manifest.json. Zip archive uses fixed member timestamps. Wheel build uses pinned build tools and SOURCE_DATE_EPOCH; bit-identical wheel reproducibility across systems is not yet established. SBOM is CycloneDX 1.5 limited to declared application Python dependencies (none); excludes Python runtime, OS, browser, and build tools. It is not a full supply-chain inventory. No code signing. CI uploads experimental artifacts only after smoke tests, retained for 14 days. No public GitHub Release, license grant or signing credentials configured; owner license decision and release authorization remain open.

Future usage, from an isolated Python environment, after reviewing exact artifact and checksum:
    python obelisco-analysis-0.9.8.pyz init
    python obelisco-analysis-0.9.8.pyz web
Open the local address printed by the program; Ctrl+C stops the foreground server.
Alternatively install the wheel with pip --no-index --no-deps in a fresh venv, then use obelisco-console init and obelisco-console web. Uninstall with pip uninstall obelisco-analysis. The portable archive can be deleted manually. Neither uninstall removes user data. Default user data directory is LOCALAPPDATA/ObeliscoResearch on Windows, XDG_DATA_HOME/ObeliscoResearch on Linux, or ~/.local/share/ObeliscoResearch fallback. --workspace overrides it before the command. init copies only absent examples; it does not overwrite existing user files. History remains in workspace/results/history.sqlite3. No real wallet funds are stored.

Smoke tests run outside checkout: verify artifact digests, portable launch, isolated wheel installation, package integrity, default examples, nine offline analytical modules, refusal of mine/benchmark, uninstall and preserved data. CI matrix Windows/Linux Python 3.10/3.12. Graphical interaction from packaged artifacts, native installer/signature, complete SBOM and licensing, release distribution and physical safety validation remain gates. Do not confuse build artifact upload with public release or a finished mining product.

Windows smoke regression: isolated Python ignores PYTHONUTF8 environment settings. The package CLI now emits ASCII-safe JSON (Unicode escapes preserve values), and test subprocesses explicitly request -X utf8 for diagnostics; a separate raw ASCII JSON check runs without that option. No user data encoding changes.

RC2: exact source payload checks in build and smoke tests; Chromium packaged UI checks on Python 3.12 Windows/Linux. Optional UI evidence directory argument to smoke_distribution. Screenshots are separate artifacts, not bundled resources. See RC2_ACCEPTANCE.md.

RC5: schema 2 manifest includes declared source commit and START_HERE.txt. Verify all six files with tools/verify_release.py before executing any archive. Explicit start initializes examples and opens local foreground analysis. See RELEASE_READINESS.md. No signature or native installer.
