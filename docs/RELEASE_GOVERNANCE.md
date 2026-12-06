# RC10 — Release Governance

RC9 commit b1e055350d75126815d4bbaf93d9dc2cf522f1ff passed all seven workflows (24 jobs); native delivery run 47607769613 succeeded. RC10 is an internal analysis-only candidate with no new runtime dependencies or operational modules.

Native builds produce release-governance.json from actual build tool distribution metadata and actual generated bundle inventory. The report records Python/OS/architecture, installed build tool versions, declared license expressions/text/classifiers, metadata notice paths, and candidate binary/notice filenames in the bundle. Build tool presence does not establish redistribution or bundle membership. Filename candidates do not establish component identity, version, license or complete notices. No complete SBOM or legal clearance is claimed. Report stays outside executable archive, is hashed in the native manifest, and is included in SHA256SUMS.

Run from reviewed source checkout, without extracting or executing the downloaded native archive:
    python -m tools.release_governance PATH_TO_ARTIFACT --version 1.0.0rc10 --source-commit EXPECTED_COMMIT

Optionally pass --manifest-sha256 from an independently trusted channel. Exact file set, archive byte count and SHA-256, metadata hashes, inventory totals, declared scope/commit, acceptance flags and checksum index must match. No signature verification or authenticated provenance. Self-consistent untrusted artifacts can still be malicious; do not execute on checksum alone. Native CI checks this before upload, alongside existing runtime and install/remove smoke. Seven inert regressions.

## Review register — all pending
| Gate | Required independent evidence |
|---|---|
| Owner license decision | Written owner approval of terms and distribution rights |
| Bundled license review | Identify every distributed component and required notices/terms |
| Complete component SBOM | Versions and provenance for actual bundled binaries, Python, Tcl/Tk and libraries |
| Independent security review | Scope, report, finding remediation and reviewer approval |
| CodeQL alert review | Exact commit and reviewed alerts, not merely successful scan |
| Authenticated provenance | Trusted signed build provenance independently verified |
| Digital signature | Verified signing identity and artifact signature |
| Clean machine validation | Supported Windows/Linux systems without Python installed |
| Physical validation | Separately approved local experiment and independent evidence |

The generated report deliberately cannot mark these gates approved or authorize a public release. Record actual external evidence separately for human review. No LICENSE file found in RC9; no license chosen on owner's behalf. Native GUI installer, original application icon, desktop shortcuts and broader OS acceptance remain pending. No mining performed. Do not infer physical efficiency or commercial profitability from CI. RC10 validation pending.

RC14 hito B: attestation de procedencia de compilación y verificación GitHub CLI configuradas para cinco archivos de cada candidato en main. Ver PROVENANCE_ACCEPTANCE.md. El manifiesto conserva signed=false (sin firma nativa del ejecutable) y no autoriza publicación. La verificación de procedencia es adicional al verificador local.

RC30 signing readiness: see RC30_SIGNING_READINESS.md. Separate reviewer-only signature screening, no certificate/provisioning, no signed archive builder, no change to existing unsigned schema. Require independently trusted publisher and exact new artifact evidence; frozen RC30 remains unsigned.
Owner private-use scope: public distribution and commercial signing gates deferred, not passed. For immediate private evaluation follow PERSONAL_ACCEPTANCE.md; retain exact provenance, applicable internal-use terms, independent review and OS protections. No signed or public release authorized.
