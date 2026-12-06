# v0.9 — Security and reliability, initial gate

This release adds noncustodial offline reward reconciliation and read-only package readiness. It is NOT a completed security audit.

Threats: hostile input, spoofed local HTTP origin, unintended mining, stale sensors, binary substitution, disk failures, misleading synthetic data, duplicate reward records, accidental secret exposure. Current controls: strict task allowlist; bounded input; loopback Host/Origin/token/CSP; explicit local consent, verified binary digest and bounded supervisor; SQLite parameterization; exact atomic units and deduplication; explicit data provenance. Local malicious processes and compromised user accounts are outside loopback protection. A digest is not a signature. No custody or signing.
Outstanding: independently review parser budgets, local filesystem permissions, process lifecycle including parent crash, sensor failure and real peak temperature, dependencies and licenses, packaging signature, update rollback and UI tests. No public deployment. Document findings and test evidence before production.
Rewards CLI:
    python -m obelisco rewards experiments/rewards_synthetic.json
    python -m obelisco readiness
Snapshot pending values kept per pool at latest timestamp. Payments partitioned by operator-declared status, never added to pending, duplicate TXID rejected. Imported payment state is not verified on-chain, and no spend/current balance is inferred. XMR amounts are exact integer atomic units. No wallet address or keys in ledger. No live API. Future reconciliation must validate provider identity, payout rules and confirmation provenance, with manual review.
