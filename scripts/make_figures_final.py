"""Final-results figures for the deck (v9) and poster.

    python scripts/make_figures_final.py

docs/figures/final_results.png   strict success and violations, all methods (1,000 test missions)
docs/figures/final_robust.png    violations vs dose-model error, rule and learned team, reserve vs ACI
Numbers: docs/results/{success_radius,p3_learned_strict,learned_aci_eval,learned_aci_ft_eval,calibrated_robust}.json
(copied below so the figure is self-contained; see paper Tables 6-8 and 5).
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from radsearch.eval.metrics import wilson_interval

plt.rcParams.update({"font.family": "Inter", "font.size": 13, "axes.spines.top": False, "axes.spines.right": False})
INK, GREY, BLUE, ORANGE, RED = "#14213D", "#9AA5B1", "#2F6FB3", "#E0871F", "#C8102E"

# name, strict success, violations, n, highlight
M = [("Rule\n+ reserve", .688, .042, 1000, "rule"),
     ("Rule\n+ ACI", .636, .014, 1000, "rule"),
     ("MAPPO\nno layer", .884, .322, 1000, "rl"),
     ("MAPPO-\nLagrangian", .726, .057, 1000, "rl"),
     ("MAPPO\n+ reserve", .856, .100, 1000, "rl"),
     ("MAPPO\n+ ACI\n(fine-tuned)", .864, .013, 1000, "best"),
     ("MAPPO\n+ ACI\n(scratch)", .824, .020, 1000, "best")]
fig, axs = plt.subplots(1, 2, figsize=(13, 6.6))
x = np.arange(len(M))
for ax, k, title, col in ((axs[0], 1, "Strict success (%)  ↑", BLUE), (axs[1], 2, "Robots lost (% of missions)  ↓", ORANGE)):
    vals = np.array([m[k] for m in M]) * 100
    ci = np.array([wilson_interval(int(round(m[k] * m[3])), m[3]) for m in M]) * 100
    cols = [col if m[4] == "best" else (GREY if m[4] == "rule" else col) for m in M]
    alph = [1.0 if m[4] == "best" else (0.55 if m[4] == "rl" else 1.0) for m in M]
    for i in range(len(M)):
        ax.bar(i, vals[i], 0.66, color=cols[i], alpha=alph[i],
               edgecolor=INK if M[i][4] == "best" else "none", linewidth=2.2)
        ax.errorbar(i, vals[i], yerr=[[vals[i] - ci[i, 0]], [ci[i, 1] - vals[i]]], color=INK, lw=1.2, capsize=3)
        ax.text(i, ci[i, 1] + (1.2 if k == 1 else 0.8), f"{vals[i]:.1f}", ha="center", va="bottom",
                fontsize=13, fontweight="bold" if M[i][4] == "best" else "normal", color=INK)
    ax.set_xticks(x, [m[0] for m in M], fontsize=10.5)
    ax.set_title(title, loc="left", fontsize=15, color=INK, fontweight="bold")
    ax.tick_params(colors=INK)
    if k == 2:
        ax.axhline(5, color=RED, ls="--", lw=1.4)
        ax.text(1.5, 5.6, "5% target", color=RED, ha="center", fontsize=11)
        ax.set_ylim(0, 40)
    else:
        ax.set_ylim(0, 100)
fig.text(0.01, 0.005, "Same 1,000 test missions · strict = team declared and within 1 m · bars = 95% Wilson CI · "
         "learned: one training seed each; MAPPO + ACI = trained with the ACI layer in the loop", fontsize=10.5, color="#4A5568")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig("docs/figures/final_results.png", dpi=200)

# robustness: violations vs dose-model error
B = [1.0, 1.5, 2.0]
R = {"Rule + reserve": ([4.2, 19.0, 35.0], GREY, "--", "o"),
     "Rule + ACI": ([1.4, 2.2, 2.0], GREY, "-", "s"),
     "MAPPO + reserve": ([10.0, 33.6, 52.0], ORANGE, "--", "o"),
     "MAPPO + ACI": ([1.3, 2.6, 4.0], BLUE, "-", "s")}
fig, ax = plt.subplots(figsize=(7.4, 5.2))
for name, (v, c, ls, mk) in R.items():
    ax.plot(B, v, ls=ls, marker=mk, color=c, lw=2.6 if "ACI" in name else 2.0, ms=8, label=name)
    dy = {"MAPPO + ACI": 1.3, "Rule + ACI": -1.0}.get(name, 0.0)
    ax.text(2.04, v[-1] + dy, f"{v[-1]:.0f}%" if v[-1] >= 10 else f"{v[-1]:.1f}%", va="center", fontsize=12,
            color=c if c != GREY else INK)
ax.axhline(5, color=RED, ls=":", lw=1.4)
ax.text(1.27, 6.3, "5% target", color=RED, fontsize=11)
ax.set_xticks(B, ["1.0\n(model right)", "1.5×", "2×"])
ax.set_xlim(0.92, 2.22)
ax.set_xlabel("True dose ÷ modelled dose (unknown to the team)", color=INK)
ax.set_ylabel("Robots lost (% of missions)", color=INK)
ax.set_ylim(0, 56)
ax.legend(frameon=False, loc="upper left", fontsize=12)
ax.tick_params(colors=INK)
fig.tight_layout()
fig.savefig("docs/figures/final_robust.png", dpi=200)
print("saved")
