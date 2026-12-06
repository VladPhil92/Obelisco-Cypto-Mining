# Digital Twin v0.4 — RC thermal and energy simulator

## Scope

Offline model, explicitly synthetic and uncalibrated. No mining process, network, hardware access, or configuration application. Each profile describes hypothetical constant hashrate, measured-at-wall-equivalent power and CPU heat; these are three different model inputs, not claims about an actual CPU. Whole-system energy and CPU heat must not be conflated.

## Model

A first-order lumped thermal RC model uses ambient Ta, initial temperature T0, thermal resistance R (K/W), effective thermal capacitance C (J/K) and CPU heat Q (W).

C*dT/dt = Q - (T-Ta)/R
T(t) = Ta + R*Q + (T0-Ta-R*Q)*exp(-t/(R*C))

The simulator solves the threshold crossing analytically using log1p, not a coarse Euler step. If initial temperature or wall power is at/above the limit, zero work is simulated. If thermal crossing occurs before or at the horizon, the run is truncated. Energy E=Pwall*t, hashes H=rate*t, efficiency H/E, electrical cost = E/3.6e6*COP_per_kWh. These are modeled hashes, not actual valid shares or revenue. No idle/cooldown energy beyond the modeled run is included. There is no restart or throttling model.

## Sensitivity analysis

Seeded uniform perturbations are drawn within user-defined synthetic ranges: ambient, R, C, wall power, heat and hashrate. All profiles share the same draws for paired comparison; CPU heat is capped at wall power. Initial temperature shifts with ambient. The adverse corner raises ambient, R, heat and power while lowering C and hashrate; it is an explicit stress case, not a guarantee of global worst case. Inputs are assumptions, not fitted distributions. A scenario stop fraction is not a real probability of failure. Quantiles are empirical, with efficiency/rate conditional on completion. Peak temperatures for stopped runs are censored at the modeled threshold.

A profile is scenario-eligible only when nominal, every random scenario, and the adverse corner complete. The Pareto frontier maximizes fifth-percentile modeled efficiency and throughput among eligible profiles. The report also gives the efficiency-maximizing candidate within this simulation. No hardware recommendation is ever issued. Selection is not a real safety certification.

## Reproducibility

    python -m obelisco simulate experiments/twin_synthetic.json --scenarios 128 --seed 2026 --trace-step 60

Input SHA-256 of canonical JSON, model version, seed, scenario count, limits, sensitivity and trace interval are embedded in output. Trace includes exact last simulated time and is bounded. JSON example is deliberately fabricated. See experiments/twin_synthetic.json for all fields.

## Calibration gate (future)

Fit R and C on measured heating AND cooling curves with synchronized power/temperature, identify CPU heat separately from wall power, quantify residuals and sensor uncertainty, validate on independent loads, compare with multi-node thermal model when justified. Incorporate startup cost, throttling, fans, variable ambient and workloads only when measured data support them. A model must remain advisory until physically tested; existing thermal guards are independent. No synthetic scenario may bypass preflight.

## Acceptance

Analytical response, exact threshold crossing, energy balance, invalid-input handling, deterministic scenario draws, Pareto filtering, and bounded output tested in unit tests; no miner is invoked in CI. Hardware validation remains pending.
