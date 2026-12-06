---
name: reward-reconciliation
description: Validate noncustodial reward accounting and exact atomic amounts
---
Read AGENTS.md and docs/SECURITY_READINESS.md. Keep pending snapshots separate from historical payments and current wallet balance. Reject duplicate txids and extra fields, use integer atomic amounts, preserve source labels. No private keys, live transfers, or unsupported claims of confirmation. Test offline.
