# Obelisco 1.0.0rc2 — Security & Distribution Closure

RC2 is an analysis-only candidate, not a mining release. The preceding branded RC1 commit 2ed488e1c86bcccdf9d00b88e711cbb4a1853246 passed all 22 jobs across six workflows. Scans completed; individual CodeQL alert review is still not established.

## Changes
- Verify every packaged source module, web asset, fixture and generated entry point byte-for-byte against the build checkout, in addition to exact archive names and manifest hashes.
- Readiness reports SHA-256 for all static web assets, not an authentication or signature claim.
- Explicit web --port 0 selects an available loopback port. Default remains 8765.
- Windows/Linux Python 3.12 distribution jobs execute real Chromium against PYZ and freshly installed wheel, outside checkout. Validate logo hash, dark palette, modules, synthetic rewards, export, history, responsive layout, no external requests or JS errors. Screenshots are separate CI artifacts; no token or real hardware data intentionally displayed. Test server is terminated after each run; this is not miner containment validation.
- Python 3.10 distribution retains isolated CLI smoke tests. No new runtime dependencies.

## Gate status
All new CI evidence pending at publication. Independent audit, CodeQL alert review, license selection, code signing, full supply-chain inventory, actual Tk GUI review, native installer, native process containment and authorized physical measurements remain open. Original brand master files/PDF remain outside repo; optimized references are tracked. No public release or operational authorization.

Next RC3: prepare physical validation protocol and independently reviewed evidence collection; no physical validation can be inferred from CI or synthetic examples.
