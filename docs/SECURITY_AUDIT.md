# Security & Reliability Audit v0.9.9 — scoped internal review

Scope: local analysis console, report persistence, distribution integrity, CI dependency checks and static analysis. No penetration test of external services, no operational mining in CI. Public GitHub repository supports CodeQL advanced setup; Python and JavaScript/TypeScript default queries run on push/PR. Scan completion does not imply zero findings: review alerts separately. Rust remains separately checked by Clippy and inert tests; no CodeQL Rust coverage claimed. Dependency audit now covers resolved development environments on Linux Python 3.10/3.12. No transitive lock or interpreter/OS/browser vulnerability inventory.

| Finding | Mitigation | Residual risk |
|---|---|---|
| Ambiguous HTTP content type and browser context | Reject duplicate content type and nonlocal Sec-Fetch-Site; keep Host, Origin, token and loopback checks | Compromised local account and socket exhaustion not eliminated |
| Stored reports with oversized payload or mismatched metadata | Limit byte length before transferring from SQLite; validate schema on insert/read; compare source/task and digest; trusted_schema OFF | SQLite file itself can be altered by local account; digest is not authentication |
| Unexpected archive contents | Exact member allowlist, duplicate/case checks, symlink/encryption and uncompressed-size limits, manifest expected names, digest and smoke test | Unsigned artifacts, no independent provenance |
| Dependency exposure | pip-audit in two Python versions, CodeQL for Python/JS, existing tests | No full dependency lock, no Rust/browser/OS CVE audit |
| External engine and orphan processes | Existing experimental consent, checksum, sensor gates and persistent marker retained | Check/use race, OS process-tree containment, actual physical sensor validation unresolved; no engine in distributed package |

No license grant inferred: repository has no LICENSE at time of review. Owner must select terms and review redistribution rights before public stable distribution. No code signing credentials used; checksums are integrity checks, not publisher identity. No public GitHub Release. No automatic actions or background mining. Independent audit, hardware comparison and native installer remain open. See PHASE_GATES.md for exact CI evidence.

Verified v0.9.9: 20/22 CI jobs passed; JS CodeQL extraction failed (47599319385) and 3.10 dependency audit found 44 advisories in scanner transitive filelock 4.1.0 (47599319386). Python CodeQL completed but alerts API inaccessible. Remediation: isolate scanner on Python 3.12 with filelock 4.3.0 and audit scanner plus exact resolved target inventories separately. Improve source layout of condensed JS without changing logic; extraction cause not confirmed. Require new CI, no suppressed findings.
