"""Poster version of the particle-filter loop: one row of four steps with the loop back, for column width.

Run: python scripts/make_figure_filter_poster.py  ->  docs/figures/alg_filter_poster.png
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

INK, MUTED, BLUE, ORANGE, GREEN = "#14213D", "#4A5568", "#2F6FB3", "#E0871F", "#2E9E6A"
LIGHT = "#F3F4F6"
plt.rcParams.update({"font.family": "Inter"})

fig, ax = plt.subplots(figsize=(10, 2.75), dpi=220)
ax.axis("off"); ax.set_xlim(-0.1, 20.3); ax.set_ylim(0, 5.5)
steps = [("1  Guess", "2,000 possible\nsources (x, y,\nstrength)", BLUE),
         ("2  Measure", "each robot\ncounts gamma\nrays for 10 s", INK),
         ("3  Re-weight", "guesses that\nexplain the counts\ngain weight", ORANGE),
         ("4  Resample", "keep likely\nguesses, drop\nthe rest", GREEN)]
w, gap, y0, h = 4.45, 0.7, 1.35, 3.95
for i, (t, sub, c) in enumerate(steps):
    x = 0.1 + i * (w + gap)
    ax.add_patch(FancyBboxPatch((x, y0), w, h, boxstyle="round,pad=0.04,rounding_size=0.3", fc=LIGHT, ec=c, lw=2.6))
    ax.text(x + w / 2, y0 + h - 0.7, t, ha="center", va="center", fontsize=16, fontweight="bold", color=c)
    ax.text(x + w / 2, y0 + 1.45, sub, ha="center", va="center", fontsize=12, color=INK, linespacing=1.3)
    if i < 3:
        ax.add_patch(FancyArrowPatch((x + w + 0.05, y0 + h / 2), (x + w + gap - 0.05, y0 + h / 2),
                                     arrowstyle="-|>", mutation_scale=20, color=MUTED, lw=2.3))
xa, xb = 0.1 + 3 * (w + gap) + w / 2, 0.1 + w / 2
yl = 0.55
ax.plot([xa, xa, xb], [y0 - 0.05, yl, yl], color=MUTED, lw=2.0, ls="--")
ax.add_patch(FancyArrowPatch((xb, yl), (xb, y0 - 0.05), arrowstyle="-|>", mutation_scale=20, color=MUTED, lw=2.0))
ax.text((xa + xb) / 2, yl, "repeat every 10 s;  declare when the guesses lie within 0.3 m",
        ha="center", va="center", fontsize=12.5, color=MUTED, fontweight="bold", bbox=dict(fc="white", ec="none", pad=2))
fig.savefig("docs/figures/alg_filter_poster.png", bbox_inches="tight", pad_inches=0.06)
print("saved docs/figures/alg_filter_poster.png")
