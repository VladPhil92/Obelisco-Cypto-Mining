# RC30 — Code signing and release governance (preparation)

No certificate, signing keys, trusted signer identity, paid service or production release has been provisioned. Do not create or trust a self-signed certificate to bypass SmartScreen. Preserve unsigned RC30 delivery (commit ab13ff885ec85e46a36d16a509e1da14cfc6bcd5, Windows run 47663744486, artifact 15993228671). The separate source-only remediation commit 1163ad60e2874854e60f9d83ea3e7a56e4ba509c is not the downloaded build.

## Observed acceptance evidence (operator screenshots, 2026-12-06)
- Frozen Windows RC30: five SHA-256 matches; five successful local gh attestation checks; Authenticode NotSigned. Defender custom examination reported 0 threats in 2,349 files; exact scan scope not independently confirmed.
- CodeQL #1 High fixed on main via PR #23; all seven workflows succeeded on PR and merge. Dependabot enabled and UI displayed zero open alerts; Secret scanning UI zero open alerts. These are point-in-time observations, not independent security certification or complete SBOM.
- The vulnerable source engine was excluded from frozen analysis package; source patch does not retroactively change it. No actual mining, local app execution or financial result.

## Gate S1 — owner identity and signing provider (blocked)
Owner chooses individual or legally registered organization publisher, confirms legal ownership/redistribution and obtains a publicly trusted code-signing certificate or eligible managed signing service. Verify country and identity eligibility directly with provider; no purchase or account creation by developer. Use nonexportable key in approved hardware or managed service, explicit signing authorization and separate signer/reviewer roles. Never place keys, tokens or PFX passwords in repository, chat or CI logs. See Microsoft SignTool documentation and Artifact Signing trust models:
- https://learn.microsoft.com/en-us/windows/win32/seccrypto/signtool
- https://learn.microsoft.com/en-us/azure/artifact-signing/concept-trust-models

## Gate S2 — controlled signed build (not implemented/provisioned)
Use a separately reviewed source commit and immutable input digest. Before any key access, approve the exact executable and review independent security and redistribution rights. Use isolated signing stage with least privilege, approved signer and RFC 3161 timestamp using SHA-256 file and timestamp digests. No signing on PR/untrusted input, no arbitrary uploaded executable signing. Preserve unsigned reference; never sign the downloaded original in place. Validate actual PE payload equivalence independently, ensure other files match and review every bundled native component. The existing five-file verifier intentionally requires unsigned manifest; do not flip signed=true or reuse original hashes. A new signed-package schema, fresh inventory, archive, checksum index, provenance binding the signing event and source build, and fresh native acceptance will be required before distributing a signed candidate. No automated signing job until identity and authorization are resolved.

## Gate S3 — reviewer-only signature screening (implemented, tests pending)
From a trusted reviewed checkout, with the verified unsigned reference inventory, independently recorded expected signed launcher SHA-256 and expected signer certificate DER SHA-256, and independently trusted Windows SDK SignTool:
    python -m tools.verify_signed_candidate SIGNED_PROGRAM_DIRECTORY --reference-inventory VERIFIED_REFERENCE_INVENTORY --reference-inventory-sha256 EXPECTED_REFERENCE_HASH --signed-exe-sha256 EXPECTED_SIGNED_HASH --publisher-certificate-sha256 EXPECTED_CERT_HASH --signtool ABSOLUTE_TRUSTED_SDK_PATH

This read-only screening checks exact file set, all non-launcher file hashes, changed launcher digest, Windows Authenticode Valid, exact certificate fingerprint and timestamp certificate present, SignTool /pa /all /tw exit zero (warnings rejected), then rereads inventory. It does not sign, launch the candidate, install trust roots or change Windows settings. It is not PE payload equivalence, independently authenticated signed package provenance, independent review or complete signature coverage of every binary. Certificate rotation requires new trusted fingerprint; never obtain expected hashes solely from the candidate. Windows trust policy is local and the reviewer must independently confirm trust chain and revocation policy. Mocked/inert tests only; no positive real signing test yet.

## Gate S4 — acceptance (pending)
Independent security reviewer, complete bundled SBOM/licenses, owner authorization and trusted signed delivery remain open. Reverify newly signed artifact and run clean-system analytical acceptance only after these gates. SmartScreen reputation is separate from signature validation; never disable protections. No new version number or executable changes in this phase.
