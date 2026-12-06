# Obelisco Research Engine v0.3

## Scientific objective

Maximize verified hashes / joules of electricity at the wall subject to thermal and throughput constraints. No modification to RandomX consensus, no prediction of valid hashes. Obelisco v0.3 is an offline experimental planner and decision engine, not a closed-loop mining controller. XMRig remains a separate execution backend.

## Experimental protocol

Use the same computer, XMRig binary hash, algorithm, memory mode, operating system, power plan, ambient conditions, and meter. Record these in a lab notebook. A single dataset represents one machine and experiment only. Compare one-hilo baseline and candidate profiles in randomized blocks. Execute only on explicitly authorized physical hardware later; do not mine in CI. Ensure candidate threads are within local policy. Warm up to steady state, use identical measurement windows, cool to comparable starting conditions. Record actual completed hashes and integrated wall energy over the same interval; not advertised hashrate, package power or nominal TDP. Repeat at least five blocks and retain all failures, including thermal stops. If miner has no trustworthy count over the interval, do not label it measured. Average watts in this analysis are not peak watts; live thermal/power guard is separate.

CSV header: block,threads,seconds,hashes,wall_joules,peak_temp_c,status,source

One row per block/profile. Status ok, safety_stop, failed. Non-ok rows may leave numeric fields blank. Source measured or synthetic, never mixed. Provenance is operator-declared, not independently authenticated. The included synthetic example is fabricated specifically to test software decisions.

## Algorithm

1. Require complete matched blocks and a valid baseline, reject duplicate trials.
2. Exclude any profile with a failed run, temperature at/above threshold, average wall power at/above threshold, or measurement window difference greater than 5%.
3. Compute paired efficiency gain and throughput ratio in each valid block.
4. Require at least five valid pairs by default, every observed gain >= 5% for candidates and throughput >= 90% of baseline for every pair. Baseline remains fallback if eligible.
5. Select the eligible profile with largest median paired gain; prefer fewer threads on ties.
6. Return median efficiency, power, rate, worst observed gain, reasons for rejection and electricity cost in COP/million hashes. The minimum observed is not a population confidence interval. A winner is exploratory only, not validated improvement.
7. Confirm winner against baseline using independent, preregistered randomized blocks before any deployment.

Energy per million hashes = 1,000,000 / efficiency (joules); COP cost = energy / 3,600,000 * tariff.
The engine never starts mining or applies the winning profile. Real hardware recommendations are null on synthetic inputs. Do not mistake synthetic output for actual efficiency or earnings.

## Next research milestones

- Add authenticated provenance manifest, meter calibration, uncertainty propagation and immutable input digests.
- Build synchronized capture of actual hash counters with meter integration, warmup and cooldown gates.
- Add independent holdout confirmation and effect-size uncertainty analysis; evaluate thermal noise and order effects.
- Compare XMRig default vs tuned profiles under equal safety limits and whole-system power; retain negative results.
- Develop optional safe local experiment runner only after physical integration tests.
- Investigate memory locality, affinity and CPU microarchitecture through controlled comparisons; no disabling security controls.
