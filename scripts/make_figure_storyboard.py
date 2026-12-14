"""Poster storyboard strip: one real test mission in three frames (start / search / end).

    python scripts/make_figure_storyboard.py  ->  docs/figures/storyboard.png

Same mission and rule as make_figures_algorithms.py (greedy + reserve withdraw, q = 0.97, 32 samples).
"""
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle

from radsearch.baselines import make_baseline
from radsearch.env import RadSearchCore
from radsearch.evaluate import load_env_cfg
from radsearch.render import dose_rate_map
from radsearch.shield import candidate_cells, predictive_fields
from radsearch.world import N_ACTIONS, WITHDRAW

SEED, Q, J = 10000034, 0.97, 32
INK, RED, GREEN, ORANGE, MUTED = "#1E2028", "#C8102E", "#2E9E6A", "#E0871F", "#4A5568"
ROBOT = ["#4FC3F7", "#FFFFFF", "#B39DDB", "#A5D6A7"]
plt.rcParams.update({"font.family": "Inter", "font.size": 15})
cfg = load_env_cfg(None)


def run():
    core = RadSearchCore(cfg, 1, autoreset=False)
    core.reset_env(0, seed=SEED)
    base = make_baseline("greedy")
    log, k = [], 0
    while True:
        rec = dict(t=int(core.t[0]), dose=core.dose[0].copy(), cells=core.cells[0].copy(),
                   active=core.active[0].copy(), parts=core.pf.subsample(0, 400, np.random.default_rng(7)),
                   mean=core.pf.estimate()[0][0].copy(), psig=float(core.pf.position_sigma()[0]))
        step, exitc = predictive_fields(core, J, np.random.default_rng(1000 + k))
        tot = (step + exitc)[0]
        cand = candidate_cells(core)[0]
        act = np.asarray(base.act(core)).copy()
        cell = cand[np.arange(core.N), np.minimum(act[0], N_ACTIONS - 1)]
        samp = tot[:, cell[:, 0], cell[:, 1]].T
        with np.errstate(invalid="ignore"):
            qv = np.quantile(samp, Q, axis=-1)
        over = core.active[0] & (core.dose[0] + np.nan_to_num(qv, nan=np.inf) > core.budget[0])
        act[0, over] = WITHDRAW
        rec["over"] = over
        log.append(rec)
        out = core.step(act)
        k += 1
        if out["done"][0]:
            fin = dict(t=int(core.t[0]), dose=core.dose[0].copy(), cells=core.cells[0].copy(),
                       active=core.active[0].copy(), parts=core.pf.subsample(0, 400, np.random.default_rng(7)),
                       mean=core.pf.estimate()[0][0].copy(), psig=float(core.pf.position_sigma()[0]), over=over * 0)
            log.append(fin)
            return core, log, out["episodes"][0]


core, log, ep = run()
print("steps", ep["steps"], "success", ep["success"], "violation", ep["any_violation"], "dose", np.round(ep["dose"], 4))
B = float(core.budget[0, 0])
c = cfg.cell
Wm, Hm = cfg.width * c, cfg.height * c
_, _, rate = dose_rate_map(core, 0, 0.1)
dx, dy = core.layouts[0].door
src = core.src[0]
wd = [k for k, r in enumerate(log) if r["over"].any()]
kw = wd[0]
rw = int(np.flatnonzero(log[kw]["over"])[0])
ks = max(2, kw - 3)                                    # search frame: a few steps before the withdraw
frames = [(0, "1  Start",
           "Robots enter at the door.\nGuesses of the source\n(blue dots) are everywhere.\nStar = true source."),
          (ks, "2  Guesses converge",
           "Gamma counts re-weight\nthe guesses; they gather\non the source. Robots\nnear it gain dose (bars)."),
          (len(log) - 1, "3  Declare, come home",
           f"The team declares the\nsource. Robot {rw + 1} left early:\nworst case + way out\nreached 0.1 Gy. None lost.")]
traj = np.array([(r["cells"] + 0.5) * c for r in log])          # (T,N,2)
dd = core.door_dist[0]


def way_out(cell):
    x, y = int(cell[0]), int(cell[1])
    path = [(x, y)]
    while dd[x, y] > 0:
        x, y = min(((x + a, y + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))
                    if 0 <= x + a < cfg.width and 0 <= y + b < cfg.height and dd[x + a, y + b] == dd[x, y] - 1),
                   key=lambda p: abs(p[1] - dy))
        path.append((x, y))
    return (np.array(path) + 0.5) * c


def robot(ax, x, y, col, label, faded=False, s=1.3, fs=12):
    a = 0.45 if faded else 1.0
    for wy in (-s * 0.62, s * 0.62):
        ax.add_patch(Rectangle((x - s * 0.55, y + wy - 0.09), s * 1.1, 0.18, color=INK, alpha=a, zorder=9))
    ax.add_patch(FancyBboxPatch((x - s / 2, y - s / 2), s, s, boxstyle="round,pad=0.02,rounding_size=0.12",
                                fc=col, ec=INK, lw=1.6, alpha=a, zorder=10))
    ax.text(x, y, label, ha="center", va="center", fontsize=fs, fontweight="bold", color=INK, alpha=a, zorder=11)


fig = plt.figure(figsize=(34.4, 4.0), dpi=150)
gs = fig.add_gridspec(1, 11, width_ratios=[3.25, 1.9, 4.75, 0.95] * 2 + [3.25, 1.9, 4.75], wspace=0.09,
                      left=0.0, right=1.0, top=0.88, bottom=0.12)
for j, (k, title, cap) in enumerate(frames):
    r = log[k]
    ax = fig.add_subplot(gs[4 * j])
    ax.imshow(rate.T, origin="lower", extent=(0, Wm, 0, Hm), cmap="magma",
              norm=LogNorm(rate.max() * 1e-5, rate.max()), alpha=0.9)
    for (x0, y0, x1, y1) in core.layouts[0].rects:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, color="#9AA5B1", ec=INK, lw=1, zorder=3))
    ax.add_patch(Rectangle((dx * c, dy * c), c, c, color="#3FD18A", zorder=4))
    ax.text(Wm - 0.3, (dy + .5) * c + 3.2, "door", ha="right", color="#3FD18A", fontsize=12, fontweight="bold", zorder=4)
    p = r["parts"]
    ax.scatter(p[:, 0], p[:, 1], s=9, color="#7FE3FF", alpha=0.75, lw=0, zorder=5)
    ax.scatter(*src, marker="*", s=420, color="#FFD23F", ec=INK, lw=1.2, zorder=7)
    for i in range(core.N):
        gone = i == rw and k > kw
        path = traj[:(kw + 1 if gone else k + 1), i]
        if k > 0:
            ax.plot(path[:, 0], path[:, 1], color=ROBOT[i], lw=2.2, alpha=0.85, zorder=6)
        if gone:
            wo = way_out(log[kw]["cells"][i])
            ax.plot(wo[:, 0], wo[:, 1] + 0.35, color="white", lw=3, ls=(0, (2, 1.5)), zorder=6)
            robot(ax, *wo[-1] + np.array([-1.3, 1.4]), ROBOT[i], str(i + 1))
        else:
            same = [q for q in range(i) if np.allclose(traj[k, q], traj[k, i]) and not (q == rw and k > kw)]
            robot(ax, *(traj[k, i] + 0.55 * len(same) * np.array([0.9, -0.9])), ROBOT[i], str(i + 1))
    if j == 2:
        m = r["mean"]
        ax.add_patch(Circle(m[:2], 0.3 * 2, fill=False, ec="#FFD23F", lw=2.6, ls="--", zorder=8))
        ax.text(m[0] - 0.9, m[1] + 1.0, "declared", color="#FFD23F", fontsize=13, fontweight="bold", ha="right", zorder=8)
        wo = way_out(log[kw]["cells"][rw])
        mid = wo[len(wo) // 2]
        ax.annotate("way out", xy=mid, xytext=(mid[0], mid[1] + 5.0), color="white",
                    fontsize=13, fontweight="bold", ha="center",
                    arrowprops=dict(arrowstyle="-|>", color="white", lw=2), zorder=12)
    ax.set_xlim(0, Wm); ax.set_ylim(0, Hm); ax.set_xticks([]); ax.set_yticks([])
    for s_ in ax.spines.values():
        s_.set_color(INK); s_.set_linewidth(2)
    mins, secs = divmod(r["t"] * int(cfg.step_time), 60)
    ax.set_title(f"{title}  ·  t = {mins}:{secs:02d}", loc="left", fontsize=20, fontweight="bold", color=INK, pad=6)
    tx = fig.add_subplot(gs[4 * j + 2]); tx.axis("off")
    tx.text(0.1, 0.9, cap, transform=tx.transAxes, ha="left", va="top", fontsize=22, color=INK, linespacing=1.3)
    # dose bars
    b = fig.add_subplot(gs[4 * j + 1])
    d = r["dose"]
    cols = [GREEN if v < 0.5 * B else ORANGE if v < 0.85 * B else RED for v in d]
    b.bar(np.arange(core.N), d, color=cols, ec=INK, lw=1.2, width=0.7)
    b.axhline(B, color=RED, ls="--", lw=2.2)
    b.text(core.N - 0.5, B * 1.03, "budget", ha="right", va="bottom", color=RED, fontsize=11, fontweight="bold")
    b.set_ylim(0, B * 1.3); b.set_xlim(-0.6, core.N - 0.4)
    b.set_xticks(np.arange(core.N), [str(i + 1) for i in range(core.N)], fontsize=11)
    b.set_yticks([0, .05, .1], ["0", ".05", ".1"], fontsize=11)
    b.set_xlabel("dose (Gy)", fontsize=12)
    for s_ in ("top", "right"):
        b.spines[s_].set_visible(False)
    if j < 2:
        ar = fig.add_subplot(gs[4 * j + 3]); ar.axis("off"); ar.set_xlim(0, 1); ar.set_ylim(0, 1)
        ar.add_patch(FancyArrowPatch((0.1, 0.5), (0.9, 0.5), arrowstyle="-|>", mutation_scale=34, color=RED, lw=4))
fig.savefig("docs/figures/storyboard.png", bbox_inches="tight", pad_inches=0.08)
print("frames", [f[0] for f in frames], "withdraw robot", rw + 1, "at step", kw)


# ------------------------------------------------------------------ column version (poster "Process and Methods")
FS = 10
fig = plt.figure(figsize=(7.9, 5.1), dpi=220)
gs = fig.add_gridspec(3, 5, width_ratios=[1, .12, 1, .12, 1], height_ratios=[1, .42, .2],
                      wspace=0.04, hspace=0.22, left=0.01, right=0.99, top=0.93, bottom=0.01)
caps = ["Robots enter at the door;\nguesses (dots) everywhere.",
        "Counts re-weight guesses;\nthey gather on the source.",
        f"Team declares. Robot {rw + 1} left when\nworst case + way out hit 0.1 Gy."]
for j, (k, title, _) in enumerate(frames):
    r = log[k]
    ax = fig.add_subplot(gs[0, 2 * j])
    ax.imshow(rate.T, origin="lower", extent=(0, Wm, 0, Hm), cmap="magma", norm=LogNorm(rate.max() * 1e-5, rate.max()), alpha=0.9)
    for (x0, y0, x1, y1) in core.layouts[0].rects:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, color="#9AA5B1", ec=INK, lw=.6, zorder=3))
    ax.add_patch(Rectangle((dx * c, dy * c), c, c, color="#3FD18A", zorder=4))
    p = r["parts"]
    ax.scatter(p[:, 0], p[:, 1], s=2.5, color="#7FE3FF", alpha=0.8, lw=0, zorder=5)
    ax.scatter(*src, marker="*", s=110, color="#FFD23F", ec=INK, lw=.7, zorder=7)
    for i in range(core.N):
        gone = i == rw and k > kw
        path = traj[:(kw + 1 if gone else k + 1), i]
        if k > 0:
            ax.plot(path[:, 0], path[:, 1], color=ROBOT[i], lw=1.2, alpha=0.9, zorder=6)
        if gone:
            wo = way_out(log[kw]["cells"][i])
            ax.plot(wo[:, 0], wo[:, 1] + 0.35, color="white", lw=1.6, ls=(0, (2, 1.5)), zorder=6)
            robot(ax, *wo[-1] + np.array([-1.4, 1.5]), ROBOT[i], str(i + 1), s=1.35, fs=6)
        else:
            same = [q for q in range(i) if np.allclose(traj[k, q], traj[k, i]) and not (q == rw and k > kw)]
            robot(ax, *(traj[k, i] + 0.75 * len(same) * np.array([0.9, -0.9])), ROBOT[i], str(i + 1), s=1.35, fs=6)
    if j == 2:
        m = r["mean"]
        ax.add_patch(Circle(m[:2], 0.9, fill=False, ec="#FFD23F", lw=1.4, ls="--", zorder=8))
        ax.text(m[0], m[1] + 2.0, "declared", color="#FFD23F", fontsize=8, fontweight="bold", ha="center", zorder=8)
        wo = way_out(log[kw]["cells"][rw]); mid = wo[len(wo) // 2]
        ax.annotate("way out", xy=mid, xytext=(mid[0], mid[1] + 5.5), color="white", fontsize=8, fontweight="bold",
                    ha="center", arrowprops=dict(arrowstyle="-|>", color="white", lw=1.2), zorder=12)
    ax.set_xlim(0, Wm); ax.set_ylim(0, Hm); ax.set_xticks([]); ax.set_yticks([])
    for s_ in ax.spines.values():
        s_.set_color(INK); s_.set_linewidth(1.2)
    mins, secs = divmod(r["t"] * int(cfg.step_time), 60)
    ax.set_title(f"{title}  ({mins}:{secs:02d})", loc="left", fontsize=FS + 1, fontweight="bold", color=INK, pad=3)
    b = fig.add_subplot(gs[1, 2 * j])
    d = r["dose"]
    cols = [GREEN if v < 0.5 * B else ORANGE if v < 0.85 * B else RED for v in d]
    yy = np.arange(core.N)[::-1]
    b.barh(yy, np.maximum(d, B * 0.004), color=cols, ec=INK, lw=.6, height=0.62)
    b.axvline(B, color=RED, ls="--", lw=1.3)
    for i in range(core.N):
        b.text(d[i] + B * 0.02, yy[i], f"{d[i]:.3f}" if d[i] > 0 else "0", va="center", ha="left", fontsize=7.5, color=INK)
    b.set_xlim(0, B * 1.12); b.set_ylim(-0.6, core.N - 0.4)
    b.set_yticks(yy, [f"R{i + 1}" for i in range(core.N)], fontsize=8.5, fontweight="bold")
    for tl, i in zip(b.get_yticklabels(), range(core.N)):
        tl.set_color(INK)
    b.set_xticks([0, .05, .1], ["0", "0.05", "0.1"], fontsize=8)
    b.tick_params(length=2, pad=1.5)
    b.grid(axis="x", color="#D5D8DE", lw=.5, zorder=0); b.set_axisbelow(True)
    for s_ in ("top", "right"):
        b.spines[s_].set_visible(False)
    b.set_title("Dose received (Gy)", loc="left", fontsize=8.5, color=INK, pad=2, fontweight="bold")
    b.text(B, core.N - 0.35, "budget", color=RED, fontsize=8, ha="center", va="bottom", fontweight="bold", clip_on=False)
    tx = fig.add_subplot(gs[2, 2 * j]); tx.axis("off")
    tx.text(0.0, 0.92, caps[j], transform=tx.transAxes, ha="left", va="top", fontsize=FS, color=INK, linespacing=1.25)
    if j < 2:
        ar = fig.add_subplot(gs[0, 2 * j + 1]); ar.axis("off"); ar.set_xlim(0, 1); ar.set_ylim(0, 1)
        ar.add_patch(FancyArrowPatch((0.0, 0.5), (1.0, 0.5), arrowstyle="-|>", mutation_scale=14, color=RED, lw=2))
fig.savefig("docs/figures/storyboard_col.png", bbox_inches="tight", pad_inches=0.03)
