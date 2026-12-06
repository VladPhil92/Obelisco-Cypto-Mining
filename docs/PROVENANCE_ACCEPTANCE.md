# RC14 — procedencia criptográfica de distribución (hito B)

No changes to application code, version or frozen baseline e5f60b5f547a500857b1fe03c5db3b444576dd53 (24/24 CI). This workflow change creates a separate future candidate build, with different source commit and digests. Do not overwrite historical evidence in ACCEPTED_CANDIDATE.md or reuse earlier hashes. The documentation commit dfbaac018b8ee58052b79a5c77197b1571b96a36 also passed seven workflows.

The native build workflow now has a separate attestation job for each platform. It runs only after both native build jobs pass, on a push to main in the original repository. Pull requests do not receive signing permissions. The attestation job has no source checkout, never extracts inner archives or runs delivered executables. It downloads the two original CI artifacts separately using the same workflow run, checks the exact five-file set and recomputes the four checksums. It signs build-provenance statements for the inner archive, native manifest, inventory, governance report and checksum index with GitHub OIDC/Sigstore, using a pinned actions/attest v4.2.2 action. It verifies each subject using GitHub CLI with repository, signer workflow, source commit and GitHub-hosted runner constraints. Existing build jobs retain read-only permissions. No private signing key is stored. This is build provenance, not an Authenticode or other OS code signature, not a comprehensive component SBOM and not independent security review. Attestations are public repository metadata, no user workspace data is included.

Expected validation: two additional jobs on main, for a total of 26 jobs across seven workflows. Pending until actual logs confirm both attestation creation and verification. No retrospective attestation of older artifacts. No public release, mining or commercial authorization.

## Independent review procedure

Use the approved run of the updated native workflow, not the previous RC14 artifact links. Obtain the exact source SHA and artifact from the authenticated repository and verify with a trusted recent GitHub CLI (authenticated where required). For each of the five files in the downloaded outer artifact, run:

    gh attestation verify PATH_TO_FILE --repo VladPhil92/Obelisco-Cypto-Mining --signer-workflow VladPhil92/Obelisco-Cypto-Mining/.github/workflows/native-distribution.yml --source-digest EXACT_BUILD_COMMIT --deny-self-hosted-runners

Do not substitute a different commit or silently ignore failed verification. Follow the existing read-only tools.release_governance verifier and compare inventory after extraction from a trusted source. The automated provenance assertion links bytes to the repository/workflow/commit, but does not establish safe code, license clearance, personal identity of the publisher or commercial acceptance. Independent reviewer must verify source and workflow, review actual CodeQL alerts, build dependencies and applicable redistribution rights, and record decision before local execution. No disabling system security.

References:
- https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations
- https://cli.github.com/manual/gh_attestation_verify
- https://github.com/actions/attest

Four new Dependabot PRs (6 upload-artifact, 7 mypy, 8 pip-audit, 9 hypothesis) are kept separate from frozen code pending review and regression; not merged here. If later accepted, record fresh exact-commit evidence. B remains pending until independent review and internal-use decision; C–F remain pending.

Follow-up: DELIVERY_VERIFICATION.md adds a reviewer-side verifier and two separate read-only integration jobs. These are additional checks, not independent approval. New CI pending.
