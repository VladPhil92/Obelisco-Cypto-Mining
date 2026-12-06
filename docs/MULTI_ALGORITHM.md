# Multi-Algorithm Architecture v0.7

## Execution vs analysis

A static registry defines RandomX/XMR (CPU), KawPoW/RVN (GPU), Autolykos v2/ERG (GPU), SHA-256d/BTC (ASIC-oriented). The device designation is a practical target, not a claim that an algorithm cannot be computed on other devices. Only the existing local XMRig/RandomX CPU backend is executable, experimental and unvalidated on physical hardware. The other entries are analytical descriptors, not implemented miners or adapters. No dynamic plugins, executable downloads, remote workers, hidden sessions or automatic switching. Legacy configuration defaults to randomx/xmrig/cpu. Direct engine and dispatcher reject unsupported combinations. All existing consent, binary integrity, thermal and timeout checks remain.

## Compatibility

Static screen only. A 4 GiB CPU memory floor is a conservative project assumption, not an official RandomX requirement. GPU memory requirements must be supplied for the current epoch and engine; VRAM alone is insufficient, so driver/backend compatibility remains unknown. ASIC firmware and device are unverified. A candidate is not a certification. Reference sources are upstream repositories in the registry; the registry is not a live network status feed.

## Common economics

Each alternative is a mutually exclusive deployment, not simultaneous mining. Inputs: local and network hashrate in the same algorithm-specific H/s, expected block interval and reward, COP price, accepted share fraction, pool/miner fee fraction, uptime fraction, measured or hypothetical whole-system active watts, tariff and declared other costs for the entire horizon. All inputs are supplied offline; no assertion of current chain rewards, prices or difficulty. Source label applies to dataset and is not authenticated. A measured_inputs dataset still contains economic assumptions.

Expected coins = (local H/s / network H/s) * active seconds / block interval * reward * accepted fraction * (1-fee).
Energy kWh = wall watts * active hours / 1000.
Net modeled COP = expected coins * COP price - electricity - other declared costs.
Break-even tariff = (revenue - other costs) / energy; negative means no positive tariff breaks even. If energy zero, ratios are null.
Scenario factors vary price, network hashrate and tariff; no assigned probability. Compare net COP over the same horizon, or net COP/kWh, not raw H/s across different algorithms. Worst-case means minimum over supplied scenarios, not global downside bound.

The report ranks only screened CPU candidates with positive margin in every supplied scenario by worst modeled net COP. Unknown GPU/ASIC compatibility is deliberately not promoted to eligible. Negative or unknown cases never force a selection. All reports preserve raw results for review; no operational authorization and no hardware recommendation. Inactive electricity, capital depreciation, taxes and fees not declared are excluded; coin reward may omit other fees. No payment guarantee, investment decision, or live trading.

## Usage (offline, no mining)

    python -m obelisco algorithms
    python -m obelisco compare experiments/multi_algorithm_synthetic.json

Synthetic example values are fabricated to exercise formulas and are not current market values or validated performance. Read config.example.json for execution identifiers. Digital twin, Bayesian and predictive modules remain offline and algorithm-neutral in their math; this release does not automatically couple them to the catalog. Future adapters need dedicated device-specific sensors, binary verification, real benchmark validation and consent before execution. No GPU mining is enabled.
