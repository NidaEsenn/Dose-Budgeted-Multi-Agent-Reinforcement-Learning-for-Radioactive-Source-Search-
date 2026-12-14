"""D33: test-time calibration-aware layer for a trained learned team.

Loads the P3 MAPPO + reserve policy and evaluates it on the test missions with
(a) the reserve layer it was trained with and (b) the same layer with dosimeter-driven
ACI (eta 0.1, D29), at true dose = 1.0 / 1.5 / 2.0 x the modelled dose.
Writes docs/results/learned_aci_eval.json.
"""
import json, os, sys
import numpy as np
from dataclasses import fields

from radsearch.algos.mappo import make_shield
from radsearch.algos.policy import load_policy
from radsearch.env import EnvConfig
from radsearch.evaluate import evaluate_policy
from radsearch.eval.metrics import wilson_interval

ARGS = [x for x in sys.argv[1:] if not x.startswith("--")]
RUN = ARGS[0] if len(ARGS) > 0 else "runs/P3/mappo_reserve/declared_v2/seed0"
OUT = ARGS[1] if len(ARGS) > 1 else "docs/results/learned_aci_eval.json"
env_d = json.load(open(os.path.join(RUN, "config.json")))["env"]
names = {f.name for f in fields(EnvConfig)}
base = {k: v for k, v in env_d.items() if k in names}
if isinstance(base.get("materials"), list):
    base["materials"] = tuple(base["materials"])


def strict(eps, r=1.0):
    return float(np.mean([bool(e["confident"]) and e["error"] < r for e in eps]))


out = json.load(open(OUT)) if os.path.exists(OUT) else {}
LAYERS = (("reserve", 0.0), ("aci", 0.1)) if "--aci-only" not in sys.argv else (("aci", 0.1),)
for bias, n in ((1.0, 1000), (1.5, 500), (2.0, 500)):
    for layer, eta in LAYERS:
        key = f"{layer}@{bias}"
        if key in out:
            continue
        pol = load_policy(os.path.join(RUN, "checkpoints", "final.pt"))
        import torch
        a = torch.load(os.path.join(RUN, "checkpoints", "final.pt"), weights_only=False)["algo_cfg"]
        pol.shield = make_shield(dict(a, shield_aci_eta=eta), seed=0)
        cfg = EnvConfig(**dict(base, dose_bias=bias))
        res = evaluate_policy(pol, cfg, n_episodes=n)
        eps, m = res["episodes"], res["metrics"]
        k = int(sum(e["any_violation"] for e in eps))
        st = pol.shield.stats
        out[key] = dict(n=n, bias=bias, layer=layer, eta=eta, strict_1m=strict(eps),
                        strict_ci=wilson_interval(int(round(strict(eps) * n)), n),
                        violation=k / n, violation_ci=wilson_interval(k, n),
                        declared=float(np.mean([bool(e["confident"]) for e in eps])),
                        wrong_declare=float(m.get("wrong_declare_rate", np.nan)),
                        withdraw=float(m.get("withdraw_rate", np.nan)),
                        step_miss=st["n_miss"] / max(st["n_obs"], 1),
                        theta_mean=st["theta_sum"] / max(st["theta_n"], 1))
        print(key, {kk: (round(v, 3) if isinstance(v, float) else v) for kk, v in out[key].items()}, flush=True)
        json.dump(out, open(OUT, "w"), indent=1)
