# RC13 — Workspace Reliability & Portability

RC12 commit 669c0c1490d61efa8a747140d34aaa2bf3e258cd passed 24/24 jobs in seven workflows. Native run 47609842100 measured Windows median GUI-check wall 308.4174 ms, maximum sampled process RSS 42819584 bytes, uncompressed file bytes 31017528; Ubuntu 24.04 121.712983 ms, 36712448 bytes and 65339320 bytes respectively. Three runs each. Not true peak RAM, energy, cold startup or a comparative speedup.

## Explicit local commands
From a verified analysis package, replace paths with user-selected paths:
    obelisco-console --workspace WORKSPACE history-check
    obelisco-console --workspace WORKSPACE backup BACKUP.json
    obelisco-console backup-check BACKUP.json
    obelisco-console --workspace NEW_WORKSPACE restore BACKUP.json

Equivalent PYZ or native executable commands. No GUI or web backup endpoint yet. Close the workbench and any writers before backup or restore. Read-only SQLite connection, schema v1 and quick_check, logical report validation and per-report digest/metadata checks. Restored database reconstructed from validated rows, preserving IDs and timestamps. Not raw database or WAL copy; no arbitrary SQL or imported executable files. Source files and history are not a single atomic snapshot. No migration of unsupported schemas. Version of source recorded; compatibility established only for current schema and regression evidence.

Scope: flat portable named JSON/CSV files under experiments (including modified examples; opaque bytes, not executed), optional validated desktop preferences and up to 500 logical history records. Other files, nested experiments, reports exported elsewhere, external inputs and credentials are not included. Up to 100 input files, 2 MB each, 24 MiB combined raw report/input payload, 40 MiB serialized backup. Reject matching symlinks, case collisions, invalid names, corrupted reports and unexpected schema. Backup is a JSON envelope with payload digest and each experimental file digest, not encrypted or signed; may include sensitive user-supplied research data. Store securely and verify the external SHA-256 from a trusted source if transferring. No network or automatic backup. A valid digest does not authenticate source.

Backup output is exclusive and outside original workspace; restore validates before creating an entirely new directory (parent must exist). Existing destinations never merged or overwritten. Failure during write can leave a partial file/folder; inspect manually, do not assume completed recovery. Local filesystem races, full disaster recovery, concurrent cross-file snapshots, encryption and independent security review remain open. Nine unit regressions and actual package roundtrip for PYZ, Wheel and native builds; latest RC13 CI pending. No mining or operational authorization. External release gates unchanged.

RC14: launcher center integrates explicit local operations and individual report export. Existing limits/exclusions remain. See EXECUTION_PLAN.md. CI pending.
