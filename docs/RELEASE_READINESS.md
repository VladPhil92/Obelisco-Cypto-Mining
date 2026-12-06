# RC5 — Release Readiness

Experimental analysis-only distribution, unsigned. Prior RC4 exact commit 2ab223a7c69e17372a221f79a569295ceeda31a6 passed all six workflows (22 jobs). RC5 CI pending. No new runtime dependencies. No public release, license grant, physical validation or mining engine in the distributed package.

## Before execution
Download the exact artifact from a successful distribution workflow into an empty directory. Retain all six files: PYZ, wheel, scoped CycloneDX SBOM, START_HERE.txt, manifest.json and SHA256SUMS. Use a reviewed copy of tools/verify_release.py from the trusted source checkout, never a verifier supplied by an untrusted download.

    python -m tools.verify_release PATH_TO_DOWNLOAD --version 1.0.0rc5

Optionally supply --manifest-sha256 with a digest obtained independently from a trusted channel and --source-commit with the exact expected commit. A matching declared commit is not an attestation. The verifier reads bounded regular files, rejects unexpected/duplicate names and validates sizes, hashes, exact checksum index and manifest scope. It never executes the archives. Local filesystem races remain outside its assurance scope. Checksums do not establish publisher authenticity or code safety. Do not execute files unless their origin and review are satisfactory.

## Start
    python obelisco-analysis-1.0.0rc5.pyz start
Open the printed 127.0.0.1 address; Ctrl+C stops the foreground server. The explicit command checks static resources, initializes missing examples without replacing existing data, and starts the local analysis web console. No automatic browser launch, autostart, networking beyond loopback or mining. For separate diagnosis use doctor, first-run and web. Wheel users install offline in a fresh venv and run obelisco-console start. Python 3.10+ already installed is required. No native installer. Data remains in the existing user workspace.

## Gates
Distribution checks now verify downloads before execution, verify exact checkout member contents, exercise start in packaged Chromium and test uninstall/data preservation. Windows/Linux matrix remains. CodeQL scan completion is not review of individual alerts. Independent audit, license decision, signing, full SBOM, native installer, physical calibration, process containment and real economic evidence remain open. RC5 is not a stable mining release.
