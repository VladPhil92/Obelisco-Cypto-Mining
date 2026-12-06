# RC22 — Payout-cohort profitability review

Offline conditional accounting, not verified mining profitability. Reuses RC21 payment review and RC18 energy/cost arithmetic. Period [start,end) in UTC is based on pool-reported payout date, which is not production, receipt or sale time. Never attribute historical payouts to the actual mining performed in that period without separate production evidence.

## Use
Source checkout: `python -m obelisco profitability --example`.
Analytical package: `obelisco-console profitability --example`.
Synthetic only. Real local input: `--input profitability.local.json` (ignored by Git). Use exact schema from profitability.example(); source operator_imported, payment_evidence an actual RC21 input (not derived report), measurement actual operator_declared_external_meter RC17 input. The measurement must cover the exact nominal period without gaps/overlap to enable comparisons. No extrapolation. Set declarations true only when supported by actual records: wallet payout scope complete, dedicated hardware, cost scope complete. These are not verified.

Tariff and expense ranges use existing RC18 COP decimal strings. Expenses: other_operating_cop (maintenance, connectivity, etc., excluding energy/depreciation/taxes), depreciation_cop (declared allocation, no assumed life), taxes_cop (declared allocation, not tax calculation). Null unknown; explicit zero only when justified. Pool payout amount already reflects whatever pool deducted; do not deduct pool fees again. Conversion net_proceeds_cop is after conversion fees; do not include those fees again in operating costs. Capital basis optional positive COP amount, no automatic depreciation or annualization.

Valuation optional: as_of_utc must equal period end, source_label, cop_per_xmr range. This is a declared mark-to-price of eligible payout cohort, not cash. Optional conversions are explicit records with txid, converted_atomic, converted_at_utc, net_proceeds_cop. Each must represent the entire eligible payout, converted during same period, one record per TXID. No partial-lot attribution; absent/incomplete conversions leave net conversion measures null. No exchange connection, trading or transfer. Neither conversion nor receipt is independently verified.

## Gates
Require pool capture at/after end, a consistent chronological first page with count/aggregate equality or full page extending strictly before start; no claim of authenticated completeness. Require no unresolved payout in cohort, full nominal energy coverage, declared complete scopes and known costs. Otherwise comparison_blockers and null surplus, while diagnostics remain. No pending rewards counted. Separate marked surplus, conversion cash surplus (excludes depreciation), conversion accounting surplus (includes depreciation), simple period accounting surplus/capital percentage. These are retrospective cohort comparisons, not full-account cash flow, verified realized profit or a production-efficiency measure. Outward rounded cost envelopes, not confidence intervals.

Synthetic example: 0.0005 XMR; 5 Wh; nominal tariff 1000 COP/kWh, electrical cost 5 COP; declared operating 3, depreciation 2, taxes 0; total 10 COP. End quote 1,000,000 COP/XMR gives marked value 500 and marked surplus 490 COP. No conversion or verified profit. A declared complete conversion at 480 COP would yield cash surplus 472, accounting surplus 470; not evidence of a real conversion.

No new runtime dependencies, no mining, wallet RPC, exchange connection, credentials or file writes. Existing independent security, physical, legal and financial gates remain open.
