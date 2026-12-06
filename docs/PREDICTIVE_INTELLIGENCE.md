# Predictive Intelligence v0.6

## Scope
Offline identification of thermal resistance R and time constant tau from interval series. The resulting C=tau/R is an effective capacitance, not a direct physical measurement. No mining, sensors, process launch, network, live control or automatic authorization. The synthetic fixture uses R=.72 K/W and tau=145 s plus deterministic sinusoidal sensor perturbations. This is a verification fixture, not independent evidence about physical CPUs.

## Schema and provenance
JSON schema 1 with a single declared source (synthetic or measured), sessions each containing unique id, split (train/calibration/test) and points. Points have elapsed_s, ambient_c, cpu_heat_w, wall_w, hashrate_hs, temperature_c. Inputs at t_i apply to [t_i,t_i+1); the last point is an endpoint. Intervals .1–120 s, starting at zero. Use the same computer/cooling/power policy and synchronized, calibrated instruments. CPU heat is not whole-system wall power; do not substitute TDP. Hashrate integration is an estimate, not a verified count. Keep separate acquisition provenance and calibration certificates. Exact duplicate series rejected; independence and source labels are operator-declared and cannot be authenticated by this module.

## Identification
Piecewise-constant analytic RC update: T_next = T_eq + (T_prev-T_eq) exp(-dt/tau), T_eq = ambient + R*heat.
Fit minimizes equal-session-weighted mean squared free-run residuals on train only, using 4 deterministic log-grid passes (13x13 per pass), bounded R=.03–3 K/W and tau=5–3600 s. Heating and cooling transitions required; a boundary solution is flagged. These tests do not prove identifiability. Predictions start from first observed temperature only; subsequent observations never feed back. Future loads must be known or supplied as scenarios, not inferred. Compare held-out predictions with initial-temperature persistence; report MAE, RMSE, bias and maximum error.

## Calibration and validation
Fit on train only. For each separate calibration session use maximum absolute free-run residual (excluding initial point) as a score. Split conformal rank ceil((n+1)*(1-alpha)); return null if rank exceeds n. The symmetric band covers entire future sessions under exchangeability assumptions, not arbitrary correlated time points. Default alpha=.2 with minimum five calibration sessions. No claims of guaranteed coverage under drift, new loads, or shared acquisition conditions. Test sessions are not used to tune fit or bands. Report whole-session empirical coverage and flags when observations lie outside band. This is residual anomaly detection, not a diagnosis of hardware faults. Upper-band thermal warning is advisory; no overrides of real safety guards.

Exploratory gates: fit not on boundary, finite band, test RMSE below configurable threshold and better than persistence, observed test session coverage at least target. Few test sessions provide weak evidence; pass does not authorize operation. If the test set is used to revise the model, collect a new independent test set.

## Energy
Integrate provided interval wall watts and hashrate, compute H/J and electricity cost. These are derived from known inputs, not a learned power or hashrate forecast. Models for future power, rate and ambient remain research items.

## Reproducibility
    python -m obelisco predict experiments/predictive_synthetic.json --alpha 0.2 --max-rmse 3

Report includes model version, canonical input SHA-256, split sizes, fit parameters, calibration scores, traces, baseline comparison, anomaly flags and null hardware recommendation. Tests use synthetic series and do not mine.

## Next steps
Physical acquisition adapter with synchronized hash counts and meter integration; evaluate on independent heat/cool sessions and workload conditions, quantify drift and instrument errors, compare multi-node RC against RC1; only integrate calibrated advisory predictions with Digital Twin/optimizer after independent physical validation. No learned model replaces safety checks.
