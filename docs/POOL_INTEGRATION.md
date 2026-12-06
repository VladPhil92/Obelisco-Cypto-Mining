# RC20 — MoneroOcean pool integration

First provider-specific read-only adapter. Public API contract reviewed against https://github.com/MoneroOcean/nodejs-pool/blob/master/lib/api/public.js and https://moneroocean.stream/. Endpoints: GET /miner/{address}/stats, /miner/{address}/payments?limit=15&page=0, /config at api.moneroocean.stream. Amounts are integer XMR atomic units; one XMR = 10^12 atomic units. First page is intentionally bounded, never assumed complete; separate aggregate and payment page may differ in time. Fee and minimum are pool-declared policy, not individual payout threshold or verified costs. Unknown shares/hashrate remain null. No balance or on-chain verification.

## Offline (source and analytical packages)
`python -m obelisco pool-report --example` or `obelisco-console pool-report --example`.
Use `--input pool.local.json` to import an operator-declared envelope matching pool_import.example() with source operator_imported, wallet_scope, SHA-256 fingerprint of the public address, UTC observation time, stats, payments, and policy objects from the respective API responses. The SHA-256 input digest refers to exact local bytes. No network, file writes, mining or transfers. Import cannot claim a live source. Keep data local.

## Explicit source-only consultation
After review and CI acceptance, an operator who has independently chosen MoneroOcean may run:
`python -m obelisco pool-query --treasury treasury.local.json --confirm-share-address`
The command sends the operator's validated public XMR address and exposes the source IP to the selected provider for two address GETs, followed by GET /config. It requires explicit consent, standard mainnet checksum, fixed HTTPS host and certificate verification, bounded response and socket timeout, no redirects, no arbitrary URL, no credentials or background polling. Never share seed or private keys. Results go to stdout; no automatic storage. The address is not echoed; fingerprint and transaction records remain sensitive correlatable metadata. No private wallet lookup or transfer. Source-only module is excluded from analysis package. Tests mock all connections. Provider schema and availability remain to be verified on a real authorized wallet. Do not query documentation addresses. This is not selection of a mining configuration; no operational authorization.

## Gates
RC19 distribution mismatch corrected separately. RC20 is stacked on corrected RC19 pending CI. Keep all physical, independent, legal and commercial gates open. No mining, network query or transfers in CI; packaged mode stays offline. Next phase: wallet observation and verified payment evidence.
