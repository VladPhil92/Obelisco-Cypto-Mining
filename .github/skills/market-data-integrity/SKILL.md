---
name: market-data-integrity
description: Validate offline crypto market and blockchain data provenance
---
Read docs/MARKET_NETWORK.md. Check source, currency, UTC dates, consecutive observations, bounds and descriptive metrics. Never infer real-time prices, verified balances, trades or profit from declared imports. No external calls in CI. Compare network data only within the same algorithm. Review provider terms and evidence before adding a read-only adapter.
