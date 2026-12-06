# Bayesian Optimization v0.5

## Objective and scope

Finite discrete synthetic search over declared thread counts. The oracle is v0.4 Digital Twin, called only at selected profiles during each search. Objective: fifth percentile of modeled H/J conditional on completed scenarios (zero if none complete). Feasibility requires nominal, all random scenarios and adverse corner complete. A rejected profile cannot become the incumbent. All results are synthetic, not physical safety or financial advice.

## Gaussian processes

Normalize thread count to [0,1]. RBF kernel k(x,x') = exp(-0.5*((x-x')/l)^2), l=0.2, noise standard deviation 0.03, zero mean and unit prior variance. Cholesky factorization and triangular solves avoid matrix inversion; diagonal jitter 1e-10. Objective targets divided by max(1,max observed objective). A separate GP regresses observed feasibility labels +/-1, not a true probabilistic classifier. Its Gaussian positive-tail score is a heuristic, not a calibrated probability. Objective and feasibility surrogates treated independently for acquisition only. Hyperparameters fixed, not learned.

After shared initial design (lowest, highest and nearest midpoint thread counts), select unevaluated point by constrained expected improvement EI * P_surrogate(feasible), exploration offset 0.01 in normalized units. Without feasible incumbent, select largest feasibility mean + latent SD. Deterministic ties favor larger objective SD then lower thread count. No repeated evaluations, no access to unobserved outcomes while searching. Latent SD is not predictive uncertainty about actual hardware.

## Fair comparison

All strategies start with the same three candidates and have identical oracle budget. Uniform random search samples remaining candidates without replacement over configurable seeds. Exhaustive oracle is evaluated only after budgeted decisions finish; report best observed feasible value, simple regret (exhaustive optimum minus best observed), optimum hit and query counts. No feasible incumbent => null regret, not zero. Cache reused between methods for runtime only, not information. Full benchmark evaluates entire space, so reduced query count is a per-strategy comparison, not total compute saved. Scenario seeds are identical across profiles and strategies to reduce comparison noise. A single synthetic case cannot establish superiority; do not tune and validate on the same fixture.

## Reproducibility

    python -m obelisco optimize experiments/bayes_synthetic.json --budget 6 --scenarios 128 --seed 2026 --random-repeats 8

JSON includes input digest, seeds, budget, acquisition trace, oracle observations, random repetitions, exhaustive reference, and null hardware recommendation. All candidate data in the fixture are fabricated. No execution backend is called.

## Limits / future research

One-dimensional discrete domain, fixed hyperparameters, no calibrated predictive distributions, conditional completion quantile, no noisy repeated physical observations. Add independent synthetic landscapes and held-out physical calibration; assess regret distributions, feasibility reliability, repeated observations, calibration errors and multiple objectives. Do not permit learned model to override live safety guard or start a process. Physical validation, real sensor capture and actual efficiency improvement remain pending.
