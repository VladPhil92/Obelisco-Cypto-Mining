# RC29 — Internal security, scientific integrity and release audit

Reviewed RC28 candidate 86af4e5cdf788cfde723aa2d42196a46524f7c99. RC29 is stacked on RC28 because RC28 CI was still in progress when this audit was prepared (native build and inert lifecycle success, five workflows pending). No release, signing, operational deployment or independent approval. Exact combined CI must pass; merge RC28 first and revalidate RC29 against main.

## Findings and remediation
| ID | Priority | Observation | RC29 mitigation / remaining work |
|---|---|---|---|
| A29-01 | High (scientific integrity) | RC27 withheld aggregate statistics if a valid complete dataset missed performance targets; RC28 withheld costs too. This can hide unfavorable findings. | Separate evidence/safety blockers from target failures; show statistics and cost comparison for otherwise valid complete data even if negative, retain failed criteria and no authorization. Invalid/unsafe/incomplete data still suppress aggregates. Regression tests. |
| A29-02 | Medium (distribution integrity) | Analysis wheel verification checked names, payload, CRC and limits but did not validate console-script entry point or dependency/tag metadata. | Strict expected entry point, metadata name/version/Python range, no runtime dependencies/extras and pure universal wheel tag. Tests with altered metadata. No cryptographic publisher or RECORD authenticity claim. |
| A29-03 | Medium (evidence integrity) | Passive baseline records following an explicit safety concern did not get a distinct blocker. | Mark any later non-not_run record as post-safety concern. Retain diagnostic records; no physical authorization. Regression. |
| A29-04 | High (release governance) | Source project pyproject packages source CLI and experimental operational code; analysis wheel is generated through separate stage/allowlist. | Document this distinction. Do not install source as a substitute for analysis-only build; keep all public operational packaging out of scope. |
| A29-05 | High (external assurance) | CodeQL, Dependabot and secret-scanning individual alert endpoints not accessible through current connector. Completed workflows alone are not proof of zero findings. | Owner/independent reviewer must review Security tab alerts for exact commit, record disposition. Do not waive or suppress checks. |
| A29-06 | High (redistribution) | Reviewed tree has no LICENSE/NOTICE root file; no published GitHub Release returned. Generated Python SBOM excludes interpreter/native libraries, OS and build tooling. | Owner license decision and independent redistribution/complete component inventory review outstanding. No license selected here. |
| A29-07 | High (native execution) | Source engine checksum/preflight and marker do not prove OS containment, check/use race protection, live sensor validity or signed binaries; prior audit already notes these residual risks. | Remains open. No new operational engine changes; native analysis delivery only, independent safety and containment review before any future experiment. |

This is a scoped developer review of retrieved files, not a complete independent penetration test or full supply-chain audit. Existing pip-audit resolves target/scanner environments; CodeQL covers Python and JS; Rust inert lifecycle separate. Workflows use major-version action tags, not immutable commit pins, and target OS images can change. Immutable dependency/action provenance, native component SBOM and OS signature remain external release requirements. No claim of no vulnerabilities.

## Acceptance matrix
- A: exact combined RC29 CI, inspect every required job including CodeQL and package smoke. Pending.
- B: native main five-file provenance verified independently, individual alerts, complete SBOM/licenses, owner decision, code signature and independent audit. Pending.
- C: verified delivery and local integrated acceptance, manual UI and clean Windows/Linux system evidence. Pending.
- D: independently reviewed physical meter baseline and supervised comparative evidence. NOT_RUN.
- E: actual independently reconciled wallet receipts. NOT_RUN.
- F: attributable production/cost and actual realized profitability review. NOT_RUN.

No stable release or operational authorization. Freeze feature expansion; any failed test or open high finding goes to remediation and revalidation, not a version bump. Next task is exact artifact verification and local evidence, not automatic v1.0. See RELEASE_GOVERNANCE.md, DELIVERY_VERIFICATION.md and INTEGRATED_ACCEPTANCE.md.
