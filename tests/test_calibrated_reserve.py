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


def test_dose_bias_scales_true_dose_only():
    from radsearch.shield import predictive_fields
    cores = []
    for bias in (1.0, 2.0):
        core = RadSearchCore(EnvConfig(n_agents=3, n_particles=300, dose_bias=bias), n_envs=1, seed=1, autoreset=False)
        core.reset_all(seeds=[5])
        core.step(np.zeros((1, 3), int))
        cores.append(core)
    a, b = cores
    assert np.allclose(b.dose, 2.0 * a.dose) and np.allclose(b.exit_true, 2.0 * a.exit_true)
    sa, _ = predictive_fields(a, 8, np.random.default_rng(0))
    sb, _ = predictive_fields(b, 8, np.random.default_rng(0))
    assert np.allclose(sa, sb, equal_nan=True)          # the team's model does not know the bias


def test_success_requires_declaration_flag():
    for flag in (False, True):
        core = RadSearchCore(EnvConfig(n_agents=3, n_particles=300, success_requires_declaration=flag),
                             n_envs=1, seed=1, autoreset=False)
        core.reset_all(seeds=[5])
        core.err[0] = 0.1                               # pretend a good estimate, then end undeclared
        info = core.episode_info(0, confident=False)
        assert info["declared"] is False and info["declared_success"] is False
        assert info["success"] is (not flag)



def test_undeclared_penalty_on_immediate_withdraw():
    rets = []
    for pen in (0.0, 1.0):
        core = RadSearchCore(EnvConfig(n_agents=3, n_particles=300, success_requires_declaration=True,
                                       undeclared_penalty=pen), n_envs=1, seed=1, autoreset=False)
        core.reset_all(seeds=[5])
        out = core.step(np.full((1, 3), WITHDRAW))
        assert out["done"][0]
        rets.append(float(out["reward"][0]))
    assert abs((rets[0] - rets[1]) - 1.0) < 1e-6          # everyone left at step 1 without declaring


def _mask_run(shield, steps=8, seed=0):
    """Drive the env with random actions drawn from the shield's mask."""
    core = _core()
    rng = np.random.default_rng(seed)
    masks = []
    for _ in range(steps):
        m = shield.mask(core)
        masks.append(m)
        a = np.array([[rng.choice(np.flatnonzero(m[b, i])) for i in range(core.N)] for b in range(core.B)])
        core.step(a)
    return core, masks


def test_reserve_shield_mask_aci_scores_dosimeter_and_adapts():
    from radsearch.shield import ReserveShield
    off = ReserveShield(1.0, 0.97, seed=0)
    _mask_run(off)
    assert off.stats["n_obs"] > 0 and np.all(off.theta == 0.0)
    on = ReserveShield(1.0, 0.97, seed=0, aci_eta=0.5)
    _mask_run(on)
    assert on.stats["n_obs"] > 0
    assert not np.all(on.theta == 0.0)                # theta moved with the residuals


def test_reserve_shield_huge_inflation_masks_every_move():
    from radsearch.shield import ReserveShield
    sh = ReserveShield(1.0, 0.97, seed=0, inflate=1e9)
    core = _core()
    m = sh.mask(core)
    assert not m[..., :5].any() and m[..., WITHDRAW].all()


def test_make_shield_passes_aci_settings():
    from radsearch.algos.mappo import make_shield
    sh = make_shield(dict(shield=True, shield_type="reserve", shield_margin=1.0, shield_quantile=0.97,
                          shield_aci_eta=0.1, shield_inflate=1.25))
    assert sh.eta == 0.1 and sh.inflate == 1.25
