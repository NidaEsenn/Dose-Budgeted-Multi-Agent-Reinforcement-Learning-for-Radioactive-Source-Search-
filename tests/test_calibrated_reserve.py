"""D29: calibration-aware reserve layer (fixed inflation, dosimeter-driven ACI)."""
import numpy as np

from radsearch.baselines import make_baseline
from radsearch.env import EnvConfig, RadSearchCore
from radsearch.world import WITHDRAW


def _core():
    cfg = EnvConfig(n_agents=3, n_particles=300)
    core = RadSearchCore(cfg, n_envs=2, seed=1, autoreset=False)
    core.reset_all(seeds=[5, 6])
    return core


def _run(pol, steps=6):
    core = _core()
    for b in range(core.B):
        pol.reset(core, b)
    acts = []
    for _ in range(steps):
        a = pol.act(core)
        acts.append(a)
        core.step(a)
    return core, acts


def test_default_has_no_inflation_and_records_step_residuals():
    pol = make_baseline("greedy+withdraw", wd_quantile=0.97)
    _run(pol)
    assert pol.inflate == 1.0 and pol.eta == 0.0
    assert np.all(pol.theta == 0.0)                   # no adaptation without eta
    assert pol.stats["n_obs"] > 0                     # dosimeter residuals are still scored


def test_huge_inflation_withdraws_everyone_at_once():
    pol = make_baseline("greedy+withdraw", wd_quantile=0.97, wd_inflate=1e9)
    core, acts = _run(pol, steps=1)
    assert np.all(acts[0][core.withdrawn | (acts[0] == WITHDRAW)] == WITHDRAW)
    assert np.all(acts[0] == WITHDRAW)


def test_aci_theta_moves_with_misses_and_resets():
    pol = make_baseline("greedy+withdraw", wd_quantile=0.97, wd_aci_eta=0.1)
    core, _ = _run(pol)
    s = pol.stats
    expected = 0.1 * (s["n_miss"] - 0.03 * s["n_obs"])
    assert np.isclose(pol.theta.sum(), expected)      # theta = eta * (misses - alpha * observations)
    pol.reset(core, 0)
    assert pol.theta[0] == 0.0 and not pol._prev[2][0].any()
