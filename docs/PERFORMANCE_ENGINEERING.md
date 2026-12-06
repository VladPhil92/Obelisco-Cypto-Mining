# Performance Engineering v0.9.7

Developer-only performance laboratory for nine fixed offline analytical workloads. No mining, real financial transactions, external requests, arbitrary executables or automatically applied profiles. Uses perf_counter_ns, process_time_ns, psutil 7.2.2 (BSD-3-Clause), tracemalloc and statistics. Base application remains without external runtime dependencies. All data fixtures come from checkout. Optional dependencies only in requirements-performance.txt. Audit includes this manifest.

Run from checkout in an isolated development environment:
    python -m pip install -r requirements-performance.txt
    python -m unittest discover -s quality -p test_performance.py -v
    python -m quality.performance --repeats 3
    python -m quality.performance --task unified --repeats 3

The lab warms each task once, records up to five wall and CPU time samples and RSS snapshots, then uses a separate traced run for Python allocation peak. Validates identical report SHA-256 and serialized length across runs. Measures startup-to-first-status latency, two-second idle CPU fraction of one core, RSS snapshots, ten authenticated loopback status requests, static assets size. Backend measurements include instrumented Python process and imports, not browser or miner. No total-system power or peak RSS measurement. No timing thresholds in shared CI because noisy hardware makes them unreliable; existing static asset budget remains a gate. CI logs provide raw samples and environment; no physical PC measurements implied. Fixed synthetic tasks include no hardware diagnostic to avoid environment-dependent reports.

Next compare same commit and fixtures on same physical machine using cold-start separate process measurements, browser process-tree memory, idle CPU over longer windows, repeated paired runs and a wall meter. Do not attribute speedups to algorithm changes without comparable evidence. NumPy/SciPy and new native computational paths remain proposals until profiling demonstrates a concrete bottleneck and a numerical equivalence test. No GPU or miner optimization in this laboratory.

Security remediation: quality audit run 47598025993 reported five vulnerabilities across pytest, setuptools and wheel. Pins updated to the fixed versions reported by the audit in commit 6d6282f9f2cd1dcacd219da6c645e34112d49acc, with build manifest synchronized. Rerun audit; no suppressions. 
