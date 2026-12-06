# RC8 — Final acceptance of the internal analysis candidate

RC7 exact commit c8f942a0467f4ef1ea484004b2b69fcbe50b7824: 22/24 configured jobs passed. Both native builds failed before compilation because PyInstaller interpreted relative data paths from the spec directory. Logs: run 47606983335. Fixed in facc3d7b38e1418d67caa930b0d5e874cee0c401 using absolute staged paths. RC8 current CI pending.

Native build changes: explicit exact resource names; generated file inventory includes hashes, sizes and internal links; pack first and extract the generated archive into a disposable directory; require equality to the original generated inventory before running the existing relocated executable smoke. Windows ZIP exact entry checks; Linux TAR uses Python 3.12 data extraction filter and checks names, types, declared link targets and sizes against the trusted generated bundle. This is a build-side roundtrip, not an arbitrary archive extractor for end users. Linux build runner pinned to Ubuntu 24.04 to avoid accidental newer base OS changes; actual supported distributions remain untested. Native manifest records archive size, uncompressed regular-file bytes, count, inventory SHA-256 and time to launch the readiness command and exit. This is not cold GUI launch latency, power or mining performance. The checksum index covers the archive, manifest and inventory. Three new inert archive regressions.

## Acceptance status
- Existing Wheel/PYZ and graphical workbench: RC7 regression passed; RC8 rerun required.
- Native Windows/Linux compile, exact archive, all analytical modules, GUI and removal: RC8 evidence pending.
- Clean computer without Python, wider OS compatibility, manual usability, installer and original application icon: pending.
- Inventory of generated files is not a complete dependency/license SBOM. Full interpreter, Tcl/Tk, binary and third-party notice review remains pending.
- Owner license decision, signing, independently authenticated provenance and independent audit: pending.
- Physical hardware calibration, energy measurement, process containment, scientific and economic evidence: not performed.

Internal analysis-only build; no operational modules or mining in CI. No public stable release or user installation authorization inferred. Do not mark final acceptance complete until applicable evidence has been reviewed. Do not convert an analysis-only candidate into a mining distribution by changing its allowlist.

RC8 all 24 jobs passed at commit 8538e56d2e7cfed18e05a6fc9aacb163d2c4b261; native builds both successful. RC9 adds explicit verified delivery from trusted checkout. Remaining gates and scope in PRODUCT_DELIVERY.md.
