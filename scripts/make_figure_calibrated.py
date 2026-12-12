"""D29 figure: violations and success vs unknown dose-model bias (1.0 = test set, 1000 missions;
1.5 / 2.0 = robustness, 500 missions).   python scripts/make_figure_calibrated.py -> docs/figures/calibrated_robust.png"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, MUTED, BLUE, ORANGE, GREY, RED, GREEN = "#14213D", "#4A5568", "#2F6FB3", "#E0871F", "#9AA5B1", "#B5401E", "#2E9E6A"
plt.rcParams.update({"font.family": "Inter", "font.size": 14, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})
fin = json.load(open("docs/results/calibrated_final.json"))["results"]
rob = json.load(open("docs/results/calibrated_robust.json"))["results"]
R = "baseline:greedy+withdraw,wd_quantile=0.97"
methods = [(R, "Reference rule (q 0.97)", GREY), (R + ",wd_inflate=1.25", "Fixed inflation ×1.25", ORANGE),
           (R + ",wd_aci_eta=0.1", "ACI, η = 0.1 (ours)", BLUE), ("baseline:greedy+withdraw_oracle", "Oracle (true dose)", GREEN)]
biases = [1.0, 1.5, 2.0]
get = lambda s, b: fin[s] if b == 1.0 else rob[f"bias={b}|{s}"]
fig, ax = plt.subplots(1, 2, figsize=(13, 5.2), dpi=200, gridspec_kw=dict(wspace=0.28))
for s, lab, c in methods:
    for k, key in enumerate(["violation_rate", "success_rate"]):
        y = [100 * get(s, b)[key] for b in biases]
        lo = [100 * get(s, b)[key.replace("_rate", "_ci")][0] for b in biases]
        hi = [100 * get(s, b)[key.replace("_rate", "_ci")][1] for b in biases]
        lw = 3.2 if "aci" in s else 2.2
        ax[k].plot(biases, y, "-o", color=c, lw=lw, ms=7, label=lab, zorder=3 if "aci" in s else 2)
        ax[k].fill_between(biases, lo, hi, color=c, alpha=0.12, lw=0)
ax[0].axhline(5, color=RED, ls="--", lw=1.6); ax[0].text(1.62, 6.0, "5% target", color=RED, fontsize=12, fontweight="bold")
ax[0].set_ylim(0, 40); ax[0].set_ylabel("Safety failures (% of missions)")
ax[0].set_title("Failures when the dose model is wrong", loc="left", fontsize=15, fontweight="bold", color=INK)
ax[1].set_ylim(55, 92); ax[1].set_ylabel("Success (% of missions)")
ax[1].set_title("Success", loc="left", fontsize=15, fontweight="bold", color=INK)
for a in ax:
    a.set_xticks(biases); a.set_xticklabels(["1.0\n(model right)", "1.5", "2.0"])
    a.set_xlabel("True dose ÷ modelled dose (unknown to the team)")
ax[0].legend(frameon=False, fontsize=11.5, loc="upper left", bbox_to_anchor=(0.0, 0.93))
fig.text(0.01, -0.10, "Greedy policy + reserve check, 32 particles. Bias 1.0: 1,000 test missions; 1.5 and 2.0: 500 test missions. Bands = 95% Wilson CI.",
         fontsize=10.5, color=MUTED)
fig.savefig("docs/figures/calibrated_robust.png", bbox_inches="tight", pad_inches=0.12)
