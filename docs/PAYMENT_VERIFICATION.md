# RC21 — Payment Verification (offline evidence review)

Compare the bounded first page of MoneroOcean payments with a separately observed local Monero wallet. This is not an authenticated wallet or daemon connection, cryptographic proof, or independent blockchain verification. References: https://docs.getmonero.org/rpc-library/wallet-rpc/ (get_transfers / get_transfer_by_txid) and https://docs.getmonero.org/interacting/monero-wallet-cli-reference/.

## Usage

`python -m obelisco payment-review --example` in the source checkout, or `obelisco-console payment-review --example` in the analytical package. Synthetic example only. No disk writes, network or mining.

For a real review after CI and independent acceptance, save a local `payment.local.json` with:
- schema 1, source operator_imported, minimum_confirmations (operator policy, example 10).
- pool_capture: copy the sanitized evidence_capture object from a prior pool-report or explicitly authorized source-only pool-query. A captured live response is deliberately downgraded to operator_imported on reimport. Never treat a copied report as authenticated. Preserve scope, fingerprint and observation time.
- wallet_observation: wallet_scope and wallet_fingerprint matching the pool capture, observed_utc (UTC seconds, at or after pool capture), transfers (up to 2000). Each transfer must have txid (64 lowercase hex), amount (positive atomic units as decimal string), type "in", confirmations (integer), locked and double_spend_seen (booleans). Copy these fields only from actual incoming observations in the independently synchronized local wallet. Do not guess missing fields or include keys, seeds, passwords, raw private RPC exports, or notes. A local file is ignored by Git; protect it and its report as sensitive financial metadata.

Run `python -m obelisco payment-review --input payment.local.json` or `obelisco-console payment-review --input payment.local.json`. No wallet RPC server is launched or queried. If wallet software cannot supply the required fields, leave the payment unreviewed until evidence is available. No fake records or use of test TXIDs for real funds.

## Semantics
Exact TXID and atomic amount, no reported double spend, enough declared confirmations, and unlocked status produce wallet_observed_eligible. Other mutually exclusive statuses: wallet_not_observed, amount_conflict, double_spend_reported, insufficient_confirmations, locked_reported. Amounts by status are pool amounts, not current wallet value. Duplicate TXIDs rejected; unrelated wallet transfers excluded from totals. Absence may mean incomplete/stale wallet export, not impago. If pool aggregate/page check is inconsistent, suppress eligible total and derived reward reconciliation; individual comparisons remain diagnostic. No cross-snapshot cumulative totals, wallet balance, verified profit or automatic approval. Reorgs, wallet ownership, sync state and provider authenticity are not established by imported records.

The existing reward engine marks only eligible matching records wallet_observed_by_operator, never verified_on_chain. Maintain source separation and explicit unknowns. No automatic storage. Independent wallet verification and real authorized payout evidence remain open. All prior physical, legal and security gates remain open.
