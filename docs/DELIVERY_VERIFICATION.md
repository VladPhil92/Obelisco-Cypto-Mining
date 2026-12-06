# RC14 — verificación de entrega de extremo a extremo

No application code or runtime dependency changes. Historical approved build e5f60b5f547a500857b1fe03c5db3b444576dd53 remains frozen. Provenance commit f9a4e9fbaaf73bdc35c575333692ef92ae068957: both native build jobs passed in run 47640866422; both attestation jobs completed successfully (146055174698 and 146055174753). Four Dependabot PRs #6–#9 have seven successful workflows each on their original base dfbaac018b8ee58052b79a5c77197b1571b96a36; initially not merged; concurrent updates subsequently advanced main. See reconciliation note.

The new reviewer-only command combines the existing exact-set checksum verifier with GitHub CLI attestation verification for all five delivery files. It requires an exact source commit and expected manifest digest, fixed original repository and signer workflow, main ref, SLSA provenance v1 and GitHub-hosted runners. It checks the verified statement's subject hash, requires successful verification of each file and compares all file hashes before/after. No extraction, no execution of delivered code, no signing keys, no changes to local artifacts. It uses an independently trusted gh installation and GitHub API connectivity/authentication as needed. It does not independently audit the CLI, prevent all local filesystem races, or verify a native OS code signature. Its JSON result does not authorize execution or distribution.

From a reviewed source checkout:
    python -m tools.verify_provenance PATH_TO_ARTIFACT_DIRECTORY --version 1.0.0rc14 --source-commit EXACT_BUILD_COMMIT --manifest-sha256 EXPECTED_MANIFEST_SHA256

Obtain exact commit and expected digest from trusted records for the intended build, not from an unreviewed download. Use a current trusted GitHub CLI with supported flags. See https://cli.github.com/manual/gh_attestation_verify. Never disable antivirus or bypass signature warnings. If any check fails, stop and investigate.

Two additional read-only CI jobs (after attestation, on main only) exercise the new verifier on the actual five-file delivery for each platform without signing permissions. CI obtains the expected manifest digest from the delivered manifest itself; this is an integration check of cryptographic attestation and consistency, not an independent human review of the expected digest. Total configured jobs on main: 28. Seven unit tests use inert files and mocked CLI responses; no real network or package execution in unit tests. CI outcomes remain pending for this change.

Hito B remains open until actual successful provenance verification and independent review, including individual CodeQL findings, licensing and authorization for analytical evaluation. Hitos C–F remain pending. No mining, native OS signing or commercial release authorization.

## Reconciliation
During publication, main advanced through externally merged Dependabot PRs. The new change preserves the current workflow and development dependencies; the open PRs at reconciliation were #9. Both platform attestation jobs of run 47640866422 completed successfully. Fresh combined-commit CI is required; no independent review inferred.
