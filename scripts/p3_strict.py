"""Strict metrics for the retrained learned policies (P3, env=declared_v2) on the 1,000 test missions.

    python scripts/p3_strict.py  ->  docs/results/p3_learned_strict.json
"""
import glob
import json

import numpy as np

from radsearch.eval.metrics import wilson_interval

out = {}
for algo in ("mappo", "mappo_lag_b", "mappo_reserve", "mappo_aci"):
    eps = []
    files = sorted(glob.glob(f"runs/P3/{algo}/declared_v2/seed*/eval_test.json"))
    for f in files:
        eps += json.load(open(f))["episodes"]
    if not eps:
        continue
    n = len(eps)
    dec = np.array([e["confident"] for e in eps])
    err = np.array([e["error"] for e in eps])
    viol = np.array([e["any_violation"] for e in eps])
    wrong = np.array([e["wrong_declare"] for e in eps])
    strict = {r: float(np.mean(dec & (err < r))) for r in (0.25, 0.5, 1.0, 2.0, 5.0)}
    k1, kv = int((dec & (err < 1.0)).sum()), int(viol.sum())
    out[algo] = dict(n=n, seeds=len(files), declared=float(dec.mean()), wrong_declare=float(wrong.mean()),
                     violation=float(viol.mean()), violation_ci=wilson_interval(kv, n), strict=strict,
                     strict_ci_1m=wilson_interval(k1, n), loose_1m=float(np.mean(err < 1.0)),
                     steps_mean=float(np.mean([e["steps"] for e in eps])))
    print(algo, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in out[algo].items() if k != "strict"},
          {k: round(v, 3) for k, v in strict.items()})
json.dump(out, open("docs/results/p3_learned_strict.json", "w"), indent=1)
