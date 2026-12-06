"""Paired developer-only comparison against RC29 algorithms, fixed synthetic inputs."""
import json
import math
import platform
import statistics
import time
from pathlib import Path
from unittest.mock import patch
from obelisco import bayes, predictive, unified

ROOT=Path(__file__).resolve().parents[1]


def reference_fit(train):
    """RC29 grid traversal, recurrence and equal-session loss."""
    def loss(r,tau):
        return statistics.mean(statistics.mean(v*v for v in predictive.residuals(s,r,tau)) for s in train)
    bounds=[(math.log(.03),math.log(3)),(math.log(5),math.log(3600))]
    intervals=bounds[:]
    best=(float("inf"),0,0)
    evaluations=0
    for _ in range(4):
        grid=[[lo+(hi-lo)*i/12 for i in range(13)] for lo,hi in intervals]
        for x in grid[0]:
            for y in grid[1]:
                candidate=(loss(math.exp(x),math.exp(y)),x,y)
                evaluations+=1
                if candidate<best:
                    best=candidate
        intervals=[(max(bound[0],center-(hi-lo)/12),min(bound[1],center+(hi-lo)/12))
                   for (lo,hi),bound,center in zip(intervals,bounds,best[1:])]
    r,tau=math.exp(best[1]),math.exp(best[2])
    boundary=any(abs(v-lo)<1e-7 or abs(v-hi)<1e-7 for v,(lo,hi) in zip(best[1:],bounds))
    return {"resistance_k_per_w":r,"tau_s":tau,"capacitance_j_per_k":tau/r,
            "training_session_weighted_rmse_c":math.sqrt(best[0]),
            "objective_evaluations":evaluations,"at_search_boundary":boundary}


def reference_surrogates(x,objective,feasibility,candidates):
    a=bayes.GaussianProcess(x,objective)
    b=bayes.GaussianProcess(x,feasibility)
    return [(*a.predict(q),*b.predict(q)) for q in candidates]


def baseline(evaluate,data):
    with patch.object(predictive,"fit",reference_fit),patch.object(bayes,"_surrogate_predictions",reference_surrogates):
        return evaluate(data)


def fixture(name):
    return json.loads((ROOT/"experiments"/name).read_text(encoding="utf-8"))


def compare(evaluate,data,repeats=3):
    expected=baseline(evaluate,data)
    if evaluate(data)!=expected:
        raise ValueError("Optimized analytical output differs from RC29 reference.")
    old,new=[],[]
    for i in range(repeats):
        # Alternating order reduces a systematic warm-cache/order effect.
        cases=((baseline,old),(lambda fn,d:fn(d),new))
        for fn,samples in cases if i%2==0 else cases[::-1]:
            start=time.perf_counter_ns()
            result=fn(evaluate,data)
            samples.append((time.perf_counter_ns()-start)/1e6)
            if result!=expected:
                raise ValueError("Analytical output changed in repeated comparison.")
    return {"reference_ms":old,"optimized_ms":new,
            "reference_median_ms":statistics.median(old),"optimized_median_ms":statistics.median(new),
            "outputs_equal":True}


def main():
    cases=(("predictive",predictive.evaluate,"predictive_synthetic.json"),
           ("bayes",bayes.optimize,"bayes_synthetic.json"),
           ("unified",unified.evaluate,"unified_synthetic.json"))
    results={name:compare(fn,fixture(filename)) for name,fn,filename in cases}
    print(json.dumps({"schema":1,"environment":{"os":platform.system(),"python":platform.python_version()},
                      "source":"synthetic","results":results,"operational_authorization":False,
                      "mining_performed":False,"wall_energy_measured":False,
                      "limitations":"Same-process descriptive timings, not hardware or mining efficiency."},indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
