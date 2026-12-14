"""Poster version of the MAPPO / CTDE schematic: taller boxes and larger text so it reads at column width.

Run: python scripts/make_figure_policy_poster.py  ->  docs/figures/alg_policy_poster.png
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

INK, MUTED, BLUE, ORANGE, GREY = "#14213D", "#4A5568", "#2F6FB3", "#E0871F", "#9AA5B1"
LIGHT = "#F3F4F6"
plt.rcParams.update({"font.family": "Inter"})

fig, ax = plt.subplots(figsize=(10, 7.2), dpi=220)
ax.axis("off"); ax.set_xlim(0, 20); ax.set_ylim(0, 14.4)


def box(x, y, w, h, text, col, fc=LIGHT, fs=13, bold=True):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.3", fc=fc, ec=col, lw=2.6))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=INK,
            fontweight="bold" if bold else "normal", linespacing=1.3)


def arrow(a0, a1, col=MUTED, ls="-"):
    ax.add_patch(FancyArrowPatch(a0, a1, arrowstyle="-|>", mutation_scale=20, color=col, lw=2.3, linestyle=ls))


ys = [10.9, 7.3, 3.7]
for i, y in enumerate(ys):
    box(0.1, y, 5.4, 3.0, f"Robot {i + 1} sees:\nown position, counts,\nbudget left, team\nestimate, teammates",
        BLUE, fs=13, bold=False)
    arrow((5.5, y + 1.5), (6.6, 8.8 + (1 - i) * 0.7))
box(6.6, 6.9, 3.7, 3.8, "Shared\npolicy\n(actor)", BLUE, fc="#DCE8F6", fs=19)
box(12.1, 6.9, 3.4, 3.8, "Safety\nlayer\n(mask)", ORANGE, fc="#FBE7CF", fs=19)
arrow((10.3, 8.8), (12.1, 8.8))
ax.text(11.2, 9.1, "action\nprobs", ha="center", va="bottom", fontsize=12, color=MUTED)
box(16.7, 6.9, 3.2, 3.8, "move\n↑ ↓ ← →\nstay\nwithdraw", INK, fs=16)
arrow((15.5, 8.8), (16.7, 8.8))
box(6.6, 0.6, 13.3, 3.2, "Critic (training only): sees the full state,\nincluding the true source, and scores\nhow well the team is doing",
    GREY, fc="#EEF0F3", fs=14.5, bold=False)
arrow((8.45, 3.8), (8.45, 6.9), col=GREY, ls="--")
ax.text(8.75, 5.35, "PPO update", fontsize=13.5, color=MUTED, va="center")
fig.savefig("docs/figures/alg_policy_poster.png", bbox_inches="tight", pad_inches=0.08)
print("saved docs/figures/alg_policy_poster.png")
