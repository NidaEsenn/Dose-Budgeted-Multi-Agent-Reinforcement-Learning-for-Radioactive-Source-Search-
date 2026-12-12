"""Calibration-aware reserve layer (D29): fixed inflation vs dosimeter-driven adaptive
conformal inference (ACI), against the reference rule and the oracle bound.

    python scripts/calibrated_reserve.py sweep --out docs/results/calibrated_sweep.json   # 300 validation missions
    python scripts/calibrated_reserve.py final --best "<spec>" --out docs/results/calibrated_final.json  # 1000 test
    python scripts/calibrated_reserve.py robust --best "<spec>" --bias 1.5 --bias 2.0 --n 500 --out docs/results/calibrated_robust.json
      (robustness: the true dose is `bias` x the modelled dose, unknown to the team)

All variants wrap the reference greedy policy (beta 1, crowd 0.5) with the q = 0.97
reserve check on 32 particles; only the calibration of that check changes.
"""
import argparse
import concurrent.futures as cf
import json
import os

from radsearch.evaluate import evaluate_policy, load_env_cfg, make_policy
from radsearch.eval.runner import TEST_SEED_BASE

VAL_BASE = 20_000_000
KEYS = ["success_rate", "success_ci", "violation_rate", "violation_ci", "stranded_rate",
        "wrong_declare_rate", "steps_mean", "team_dose_mean", "withdraw_rate"]
REF = "baseline:greedy+withdraw,wd_quantile=0.97"


def one(spec, n, base, bias=1.0):
    pol = make_policy(spec)
    cfg = load_env_cfg(None, [f"dose_bias={bias}"] if bias != 1.0 else [])
    m = evaluate_policy(pol, cfg, n, seed_base=base, keep_episodes=False)["metrics"]
    out = {k: m[k] for k in KEYS}
    s = getattr(pol, "stats", None)
    if s and s.get("n_obs"):
        out["step_miss_rate"] = s["n_miss"] / s["n_obs"]
        out["step_obs"] = s["n_obs"]
        out["theta_mean"] = s["theta_sum"] / max(s["theta_n"], 1)
    return spec, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["sweep", "final", "robust"])
    ap.add_argument("--bias", action="append", type=float, default=[])
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--best", action="append", default=[], help="final: tuned spec(s)")
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    if a.stage == "sweep":
        specs = [REF] + [f"{REF},wd_inflate={k}" for k in (1.25, 1.5, 2.0)] + \
                [f"{REF},wd_aci_eta={e}" for e in (0.02, 0.05, 0.1, 0.2)] + \
                ["baseline:greedy+withdraw_oracle"]
        n, base = 300, VAL_BASE
    else:
        specs = [REF] + a.best + ["baseline:greedy+withdraw_oracle"]
        n, base = (1000 if a.stage == "final" else a.n), TEST_SEED_BASE
    biases = a.bias if a.stage == "robust" else [1.0]
    jobs = [(s, b) for b in biases for s in specs]
    key = lambda s, b: s if a.stage != "robust" else f"bias={b}|{s}"
    res = {}
    if a.resume and os.path.exists(a.out):
        res = json.load(open(a.out))["results"]
        jobs = [(s, b) for s, b in jobs if key(s, b) not in res]
    with cf.ProcessPoolExecutor(a.workers) as ex:
        futs = {ex.submit(one, s, n, base, b): (s, b) for s, b in jobs}
        for fu in cf.as_completed(futs):
            s, b = futs[fu]
            spec, m = fu.result()
            spec = key(s, b)
            res[spec] = m
            extra = f" step-miss {m['step_miss_rate']:.3f} theta {m['theta_mean']:.2f}" if "step_miss_rate" in m else ""
            print(f"{spec:70s} succ {m['success_rate']:.3f} viol {m['violation_rate']:.3f} "
                  f"wrong {m['wrong_declare_rate']:.3f}{extra}", flush=True)
            json.dump(dict(stage=a.stage, n=n, seed_base=base, results=res), open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
