"""Measure the trusted generated native GUI-check process; no mining."""
import json
import os
import statistics
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryFile

def summarize(samples):
    if not isinstance(samples,list) or len(samples)!=3:
        raise ValueError("Three fixed diagnostic runs required.")
    times=[s["wall_ms"] for s in samples]
    rss=[s["max_sampled_rss_bytes"] for s in samples if s["max_sampled_rss_bytes"] is not None]
    return {"scope":"native_gui_check_process_only","runs":samples,
            "median_wall_ms":statistics.median(times),
            "max_sampled_rss_bytes":max(rss) if rss else None,
            "rss_sampled_runs":len(rss),"sampling_interval_ms":20,
            "physical_energy_measured":False,"mining_performed":False}

def profile(exe,workspace,cwd):
    """Run only gui-check on the just-built candidate, with a fixed deadline."""
    import psutil
    exe=Path(exe).resolve()
    samples=[]
    env={k:v for k,v in os.environ.items() if k not in ("PYTHONPATH","PYTHONHOME")}
    for _ in range(3):
        with TemporaryFile() as out, TemporaryFile() as err:
            begin=time.perf_counter()
            p=subprocess.Popen([str(exe),"--workspace",str(workspace),"gui-check"],
                               cwd=cwd,env=env,stdout=out,stderr=err)
            maximum=None
            count=0
            try:
                process=psutil.Process(p.pid)
                while p.poll() is None:
                    if time.perf_counter()-begin>30:
                        raise TimeoutError("Native GUI diagnostic exceeded deadline.")
                    try:
                        value=process.memory_info().rss
                    except (psutil.NoSuchProcess,psutil.AccessDenied):
                        pass
                    else:
                        maximum=value if maximum is None else max(maximum,value)
                        count+=1
                    time.sleep(.02)
                elapsed=(time.perf_counter()-begin)*1000
                out.seek(0)
                err.seek(0)
                if p.returncode!=0:
                    raise RuntimeError("Native GUI diagnostic failed: "+err.read(4096).decode("utf-8","replace"))
                result=json.loads(out.read(65536))
                if result.get("gui_available") is not True or result.get("operational_authorization") is not False:
                    raise ValueError("Unexpected GUI diagnostic result.")
            finally:
                if p.poll() is None:
                    p.kill()
                p.wait(timeout=10)
            if Path(workspace).exists():
                raise ValueError("GUI diagnostic unexpectedly initialized workspace.")
            samples.append({"wall_ms":elapsed,"max_sampled_rss_bytes":maximum,"rss_samples":count})
    return summarize(samples)
