"""Success at different distance thresholds (advisor's request, D30).

The team never "knows" it found the source: a mission ends when the estimate is tight
(spread < 0.3 m), all robots have withdrawn, or time runs out, and we then measure the
distance between the team's final estimate and the true source. "Success" is only a
threshold on that distance, so for rule-based policies (whose behaviour does not depend on
the threshold) every threshold can be read off the SAME 1,000 test missions.

    python scripts/success_radius.py --out docs/results/success_radius.json
"""
import argparse
import concurrent.futures as cf
import json

import numpy as np

from radsearch.eval.metrics import wilson_interval
from radsearch.evaluate import evaluate_policy, load_env_cfg, make_policy
from radsearch.eval.runner import TEST_SEED_BASE

SPECS = {
    "Reference rule": "baseline:greedy+withdraw,wd_quantile=0.97",
    "ACI (eta 0.1)": "baseline:greedy+withdraw,wd_quantile=0.97,wd_aci_eta=0.1",
    "Oracle (true dose)": "baseline:greedy+withdraw_oracle",
}
RADII = [0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 5.0]


def one(name, n):
    out = evaluate_policy(make_policy(SPECS[name]), load_env_cfg(None), n, seed_base=TEST_SEED_BASE)
    eps = out["episodes"]
    return name, [dict(err=float(e["error"]), confident=bool(e["confident"]), violation=bool(e["any_violation"]),
                       truncated=bool(e.get("truncated", False))) for e in eps]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/results/success_radius.json")
    ap.add_argument("--n", type=int, default=1000)
    a = ap.parse_args()
    res = {}
    with cf.ProcessPoolExecutor(3) as ex:
        for name, eps in ex.map(one, list(SPECS), [a.n] * len(SPECS)):
            err = np.array([e["err"] for e in eps]); conf = np.array([e["confident"] for e in eps])
            curve = {}
            for r in RADII:
                k = int((err < r).sum())
                kc = int(((err < r) & conf).sum())
                curve[str(r)] = dict(success=k / len(err), ci=wilson_interval(k, len(err)),
                                     success_declared=kc / len(err))
            res[name] = dict(spec=SPECS[name], n=len(err), declared_rate=float(conf.mean()),
                             error_median=float(np.median(err)), error_p90=float(np.percentile(err, 90)),
                             curve=curve, errors=err.round(3).tolist(), confident=conf.tolist())
            print(name, {r: round(curve[str(r)]["success"], 3) for r in RADII}, "median err",
                  round(float(np.median(err)), 2), flush=True)
            json.dump(dict(n=a.n, seed_base=TEST_SEED_BASE, radii=RADII, results=res), open(a.out, "w"))


if __name__ == "__main__":
    main()
