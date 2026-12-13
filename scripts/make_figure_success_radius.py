"""D30 figure: success vs distance threshold, counting (a) only missions where the team declared,
(b) the final estimate whether declared or not.   -> docs/figures/success_radius.png"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, MUTED, BLUE, GREY, GREEN = "#14213D", "#4A5568", "#2F6FB3", "#9AA5B1", "#2E9E6A"
plt.rcParams.update({"font.family": "Inter", "font.size": 14, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})
d = json.load(open("docs/results/success_radius.json"))
R = d["radii"]
fig, ax = plt.subplots(1, 2, figsize=(13, 5.2), dpi=200, sharey=True, gridspec_kw=dict(wspace=0.12))
for name, c in [("Reference rule", GREY), ("ACI (eta 0.1)", BLUE), ("Oracle (true dose)", GREEN)]:
    cur = d["results"][name]["curve"]
    lab = name.replace("eta", "η")
    lw = 3.2 if "ACI" in name else 2.2
    ax[0].plot(R, [100 * cur[str(r)]["success_declared"] for r in R], "-o", color=c, lw=lw, ms=6, label=lab)
    ax[1].plot(R, [100 * cur[str(r)]["success"] for r in R], "-o", color=c, lw=lw, ms=6, label=lab)
for a, t in zip(ax, ["Team declared AND estimate within r", "Final estimate within r (declared or not)"]):
    a.axvline(1.0, color=MUTED, ls=":", lw=1.4)
    a.text(1.05, 8, "r = 1 m\n(used so far)", color=MUTED, fontsize=11)
    a.set_xscale("log"); a.set_xticks(R); a.set_xticklabels([str(r) for r in R])
    a.minorticks_off(); a.set_xlabel("Distance threshold r (m)")
    a.set_title(t, loc="left", fontsize=14.5, fontweight="bold", color=INK)
    a.set_ylim(0, 100); a.grid(axis="y", color="#E5E7EB", lw=0.8)
ax[0].set_ylabel("Success (% of 1,000 test missions)")
ax[0].legend(frameon=False, fontsize=11.5, loc="upper left")
fig.savefig("docs/figures/success_radius.png", bbox_inches="tight", pad_inches=0.12)
