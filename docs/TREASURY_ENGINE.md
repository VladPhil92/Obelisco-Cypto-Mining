# RC19 — Obelisco Treasury Engine (foundation)

Review-only, noncustodial. The external XMR pool would pay the operator's own Monero wallet, not Obelisco. The packaged console remains analysis-only and cannot start XMRig. A destination is an intent, not an account connection.

## Local use
From a reviewed source checkout: `python -m obelisco treasury --example`.
From a reviewed analysis package: `obelisco-console treasury --example` (or the portable/native executable with the same arguments). No workspace is created.

To review a real plan, create a local file named `treasury.local.json` (ignored by Git):
```json
{
  "schema": 1,
  "source": "operator_declared",
  "wallet_scope": "personal",
  "payout_address": null,
  "destination": {"provider": "binance", "asset": "USDT"},
  "reward_batches": null,
  "cost_study": null
}
```
Replace null payout_address with YOUR standard mainnet public XMR address copied from your own wallet; leave it null until you have one. Verify ownership and the exact address independently in your wallet. Never use a documentation or test address. Run `python -m obelisco treasury --input treasury.local.json` in the checkout or `obelisco-console treasury --input treasury.local.json` in the installed package. Do not commit or share the local file, seed, private keys or API credentials. The report contains a correlatable address SHA-256 fingerprint instead of the full address, not proof of ownership. This review does not change config.local.json or start a miner.

Only Monero standard mainnet addresses are accepted, matching the current source engine's scope. Decode Monero Base58 blocks, require byte 18, and check the first four bytes of original Keccak-256 over the 65-byte payload (not SHA3-256). Checksum does not validate elliptic-curve keys, ownership or provider support. Independent review required before any live use; use the official wallet to cross-check.
References: https://docs.getmonero.org/public-address/standard-address/ and https://docs.getmonero.org/cryptography/base58/.

Destination choices: self_custody/XMR, binance/BTC or USDT, external_exchange/BTC or USDT. These express intentions only. No direct XMR-to-Binance route, deposit address or network is inferred. Before any conversion, verify provider eligibility, asset/network, fees, minimum deposit and policy in the actual accounts. No automated exchange or transfer.

Optional reward_batches accepts the existing schema-2 object in REWARDS_CENTER.md; scope_label must equal wallet_scope and provenance must match. Optional cost_study accepts the existing object in COST_STUDY.md with matching provenance. Both are reviewed separately with existing engines; no join, no aggregation of historical reports, no live balance or verified profit. Missing inputs remain null. Report output stays in the invoking terminal unless the operator explicitly redirects it. Do not use real records in synthetic examples.

## Gates and sequence
- RC19: offline address checksum and destination intent, reuse rewards/cost reports; CLI only, package smoke, no credentials, no live APIs.
- Next: choose an actual pool and verify documented read-only payout export/API, minimum payout, commission, timestamps and provenance.
- Then: import operator wallet observations with documented scope and verify payments independently; no private keys in Obelisco.
- Then: align actual receipts and covered cost intervals, independent physical and financial acceptance; no extrapolation or promised profit.
- Exchange integration: manual, separately authorized conversion via eligible provider, verify exact asset/network and destination outside Obelisco. No automatic orders or transfers.
- Treasury dashboard: show separate pending, historic, verified and unknown values only after provenance and UI tests. No fabricated balance.
All previous independent, physical, legal and release gates remain open. No mining or transfers in CI. RC19 is not a stable or operational release.
