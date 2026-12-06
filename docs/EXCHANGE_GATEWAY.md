# RC23 — Exchange Gateway: offline manual route review

No exchange API, credentials, addresses for the destination, order placement, signing, transfer, or deposit. Only arithmetic and consistency of a declared route at a declared review time. A passing report is NOT authorization or confirmation of current availability. No provider recommendation.

## Route and scope
External own Monero wallet -> operator-selected eligible conversion provider -> BTC or USDT -> Binance or other external exchange. No XMR direct to Binance: its 2024 delisting notice states deposits after 2024-02-21 03:00 UTC were not credited. Always review current account-specific rules and local requirements. Official references:
- https://www.binance.com/en/support/announcement/detail/f73b083ba6834771b07dbe5319917ae5
- https://www.binance.com/en/support/faq/detail/115003764971
- https://www.binance.com/en/support/faq/detail/115003736451

Initial network labels: BTC bitcoin_mainnet (8 decimal digits); USDT ethereum_erc20 and tron_trc20 (6 decimal digits). These are limited schema options, not assertions of live provider support. Token identity, network, actual address, fees, minima, account eligibility and required checks must be independently verified. Matching labels alone are insufficient. Do not circumvent account restrictions or compliance controls.

## Use
Source: `python -m obelisco exchange-review --example`. Analytical package: `obelisco-console exchange-review --example`.
Real review after CI and independent review: `--input exchange.local.json` with exact schema from exchange_gateway.example(). Use source operator_declared, matching minimal treasury_plan (RC19, no nested reports, standard public XMR address), explicit external converter slug (not Binance) and actual account observations. Do not commit the local file. Never supply credentials, destination address, private keys or seed. Unknown flags and amounts are null, not zero. All money amounts are nonnegative integer atomic-unit strings; quotes use ordered low/nominal/high output in destination asset units.

Source budget includes wallet fee; subtract wallet fee and converter XMR deposit fee to compute credit. Minimum credit and trade thresholds are declared in XMR atomic units. Quote input must equal credit; quote output is already net of conversion fees. Subtract declared withdrawal and destination deposit fees once. Require lower quote bound to meet gross withdrawal minimum and lower net credit to meet deposit minimum. These conservative checks do not establish how a provider actually applies its thresholds. Unknown fees/minima, exhausted budget, insufficient amounts, incompatible network, expired quote or unconfirmed declarations block the conditional destination credit. No price estimate, market feed, guaranteed quote or route ranking.

Review timestamp is declared, not system time. Quote validity window <=24h, review within [observed,expires), destination policy observed no more than 24h before declared review. These are review rules, not guarantees of freshness today. Before any actual manual action, independently recheck all live conditions; the program does not authorize it. Conversion receipts remain separately declared in RC22; never treat this review as execution or realized profit.

Synthetic example: 0.1 XMR budget, 0.0001 XMR wallet fee, 0 XMR deposit fee, 0.0999 XMR converter credit. Hypothetical net quote 14.9–15.1 USDT, withdrawal fee 1 USDT, deposit fee 0; conditional destination credit 13.9–14.1 USDT. Not current fee/price data, not real account eligibility, not a profit forecast.

## Gates
Read-only bounded JSON, exact schema, file SHA-256, no network or new dependencies. Unit and packaged smoke tests use synthetic inputs only. All independent, legal, physical and financial gates remain open. No automatic execution or operational approval.
