"""Opt-in, bounded performance lab for fixed offline analytical fixtures.

Run as python -m quality.performance from the checkout. Never launches miners.
Measurements describe this Python process, not total PC or wall energy.
"""
import argparse
import gc
import hashlib
import http.client
import json
import platform
import statistics
import threading
import time
import tracemalloc
from pathlib import Path
from tempfile import TemporaryDirectory
import psutil
from obelisco import __version__
from obelisco.readiness import assess
from obelisco.web import LocalServer
from obelisco.workbench import execute, report_json

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = {
    "algorithms": None,
    "plan": None,
    "research": "paired_synthetic.csv",
    "twin": "twin_synthetic.json",
    "bayes": "bayes_synthetic.json",
    "predictive": "predictive_synthetic.json",
    "economics": "multi_algorithm_synthetic.json",
    "rewards": "reward_batches_synthetic.json",
    "unified": "unified_synthetic.json",
    "market": "market_synthetic.json",
    "evidence": "evidence_synthetic.json",
}

def distribution(values):
    ordered = sorted(values)
    if not ordered:
        raise ValueError("Empty sample.")
    return {"min": ordered[0], "median": statistics.median(ordered), "max": ordered[-1],
            "samples": values}

def profile_task(task, repeats, process):
    if task not in FIXTURES or type(repeats) is not int or not 1 <= repeats <= 5:
        raise ValueError("Unsupported task or repeats.")
    path = ROOT / "experiments" / FIXTURES[task] if FIXTURES[task] else None
    def run():
        report = execute(task, path)
        if report["operational_authorization"] is not False:
            raise ValueError("Unexpected authorization.")
        payload = report_json(report).encode("utf-8")
        return hashlib.sha256(payload).hexdigest(), len(payload)
    expected, size = run()  # warmup deliberately excluded
    wall, cpu, rss = [], [], []
    for _ in range(repeats):
        gc.collect()
        start_cpu = time.process_time_ns()
        start_wall = time.perf_counter_ns()
        digest, actual_size = run()
        wall.append((time.perf_counter_ns()-start_wall)/1e6)
        cpu.append((time.process_time_ns()-start_cpu)/1e6)
        rss.append(process.memory_info().rss)
        if digest != expected or actual_size != size:
            raise ValueError("Non-deterministic analytical output.")
    # A separate traced run prevents allocation instrumentation from distorting timing.
    gc.collect()
    tracemalloc.start()
    try:
        digest, actual_size = run()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    if digest != expected or actual_size != size:
        raise ValueError("Traced output differs.")
    return {"task": task, "wall_ms": distribution(wall), "cpu_ms": distribution(cpu),
            "rss_after_run_bytes": distribution(rss), "python_traced_peak_bytes": peak,
            "report_bytes": size, "output_sha256": expected, "deterministic": True}

def request_status(server):
    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
    try:
        connection.request("GET", "/api/status", headers={"X-Obelisco-Token": server.token})
        response = connection.getresponse()
        raw = response.read()
        if response.status != 200:
            raise ValueError("Status endpoint failed.")
        data = json.loads(raw)
        if data["mode"] != "local_analysis_only":
            raise ValueError("Unexpected service mode.")
        return len(raw)
    finally:
        connection.close()

def profile_backend(process, idle_seconds=2, requests=10):
    if type(idle_seconds) is not int or not 1 <= idle_seconds <= 5:
        raise ValueError("Invalid idle measurement interval.")
    if type(requests) is not int or not 1 <= requests <= 20:
        raise ValueError("Invalid request count.")
    with TemporaryDirectory(prefix="obelisco-perf-") as workspace:
        start = time.perf_counter_ns()
        with LocalServer(workspace, 0) as server:
            worker = threading.Thread(target=server.serve_forever)
            worker.start()
            try:
                size = request_status(server)
                ready = (time.perf_counter_ns()-start)/1e6
                cpu_start = time.process_time_ns()
                wall_start = time.perf_counter_ns()
                rss_before = process.memory_info().rss
                time.sleep(idle_seconds)
                elapsed = (time.perf_counter_ns()-wall_start)/1e9
                cpu_seconds = (time.process_time_ns()-cpu_start)/1e9
                rss_after = process.memory_info().rss
                samples = []
                for _ in range(requests):
                    start = time.perf_counter_ns()
                    if request_status(server) != size:
                        raise ValueError("Status response size changed.")
                    samples.append((time.perf_counter_ns()-start)/1e6)
            finally:
                server.shutdown()
                worker.join()
    return {"startup_first_status_ms": ready, "idle_window_seconds": elapsed,
            "idle_cpu_percent_one_core": 100*cpu_seconds/elapsed,
            "idle_rss_bytes": [rss_before,rss_after],
            "status_latency_ms": distribution(samples), "status_response_bytes": size}

def run_suite(repeats=3, tasks=None):
    if type(repeats) is not int or not 1 <= repeats <= 5:
        raise ValueError("Repeats must be 1–5.")
    tasks = list(FIXTURES) if tasks is None else tasks
    if not tasks or len(tasks)>len(FIXTURES) or len(set(tasks))!=len(tasks) or any(t not in FIXTURES for t in tasks):
        raise ValueError("Unsupported task selection.")
    process = psutil.Process()
    backend = profile_backend(process)
    results = [profile_task(task,repeats,process) for task in tasks]
    assets = assess()
    return {"schema":1,"version":__version__,"source":"software_measurement_synthetic_workloads",
            "environment":{"os":platform.system(),"architecture":platform.machine(),
                           "python":platform.python_version(),"logical_cpus":psutil.cpu_count(),
                           "psutil":psutil.__version__},
            "repeats":repeats,"backend":backend,"tasks":results,
            "static_assets_bytes":assets["total_web_assets_bytes"],
            "static_asset_budget_pass":assets["static_asset_budget_pass"],
            "operational_authorization":False,"mining_executed":False,"wall_energy_measured":False,
            "limitations":"Warm process timings, RSS snapshots not peak RSS; tracemalloc measures Python allocations separately. Backend includes imported modules and instrumentation, excludes browser and miner. CI timing is descriptive, not hardware or energy validation."}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats",type=int,default=3,choices=range(1,6))
    parser.add_argument("--task",action="append",choices=list(FIXTURES))
    args=parser.parse_args(argv)
    report=run_suite(args.repeats,args.task)
    print(json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2))
    return 0 if report["static_asset_budget_pass"] else 2

if __name__ == "__main__":
    raise SystemExit(main())
