"""Poster on the official Northeastern University poster template (IMPACT Symposium, 36 x 24 in).

Keeps the template's red header with the Northeastern wordmark, its title block and its four section names
(Background, Motivation, and Goals / Process and Methods / Findings and Products / Conclusion and Next Steps),
and lays the content out in four columns. Brand colours: NU Red #C8102E, Cool Black #1E2028; font Lato.

Run: python scripts/make_poster_nu.py  ->  docs/poster/poster_NU.pptx
"""
import math
import os

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

TEMPLATE = "docs/poster/template/NU_IMPACT_Poster_Template_36x24.pptx"
FIG = "docs/figures"
RED, INK, WHITE = RGBColor(0xC8, 0x10, 0x2E), RGBColor(0x1E, 0x20, 0x28), RGBColor(0xFF, 0xFF, 0xFF)
SOFT, MUTED = RGBColor(0xF6, 0xF6, 0xF4), RGBColor(0x49, 0x49, 0x4D)
FONT = "Lato"

prs = Presentation(TEMPLATE)
s = prs.slides[0]

# keep only the title block; fill it
for sh in list(s.shapes):
    if sh.name != "TextBox 11":
        sh._element.getparent().remove(sh._element)
title = next(sh for sh in s.shapes if sh.name == "TextBox 11")
p0, p1 = title.text_frame.paragraphs[0], title.text_frame.paragraphs[1]
p0.runs[0].text = "Safe Cooperative Radiation Source Search: Every Robot Keeps Enough Dose to Come Home"
p0.runs[0].font.size = Pt(50)
p1.runs[0].text = "Nida Esen;  Mentor: Prof. Nadim Saad   ·   Northeastern University, San Jose, CA"
p1.runs[0].font.size = Pt(32)
title.left, title.top, title.width = Inches(1.0), Inches(2.45), Inches(34.0)


def rect(x, y, w, h, fill, line=None):
    sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.shadow.inherit = False
    sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line; sh.line.width = Pt(2.5)
    return sh


def est(paras, size, w, space):
    cpl = w / (0.5 * size / 72)
    h = 0.0
    for p in paras:
        n = sum(len(r[0]) for r in ([(p, {})] if isinstance(p, str) else p))
        h += math.ceil(max(n, 1) / cpl) * 1.2 * size / 72 + space / 72
    return h + 0.08


def text(x, y, w, paras, size=19, color=INK, align=PP_ALIGN.LEFT, space=6, h=None, anchor=MSO_ANCHOR.TOP):
    hh = h if h is not None else est(paras, size, w, space)
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(hh))
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.04); tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align; para.space_after = Pt(space)
        for t, st in ([(p, {})] if isinstance(p, str) else p):
            r = para.add_run(); r.text = t
            f = r.font; f.name = FONT; f.size = Pt(st.get("size", size)); f.bold = st.get("bold", False)
            f.italic = st.get("italic", False); f.color.rgb = st.get("color", color)
    return y + hh + 0.12


def section(x, y, w, title_):
    text(x, y, w, [[(title_, {"bold": True})]], size=30)
    rect(x, y + 0.62, 1.6, 0.09, RED)
    return y + 0.9


def sub(x, y, w, title_):
    return text(x, y, w, [[(title_, {"bold": True, "color": RED})]], size=22, space=2)


def figure(path, x, y, w, caption=None):
    iw, ih = Image.open(path).size
    h = w * ih / iw
    s.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))
    y += h + 0.06
    if caption:
        y = text(x, y, w, [[(caption, {"italic": True, "color": MUTED})]], size=14, space=0)
    return y + 0.08


B = lambda t: (t, {"bold": True})
N = lambda t: (t, {})
R = lambda t: (t, {"bold": True, "color": RED})

# key message banner under the title
M_ = 0.7
rect(M_, 4.3, 36 - 2 * M_, 1.0, INK)
text(1.2, 4.3, 33.6, [[("A dose reserve cuts robot losses from 30% to 4% at almost no loss in success.  ", {"bold": True, "color": WHITE}),
                        ("Learning its margin from the robots' own dosimeters keeps losses near 2% even when the dose model is 2× wrong.",
                         {"color": WHITE})]], size=24, align=PP_ALIGN.CENTER, h=1.0, anchor=MSO_ANCHOR.MIDDLE)

M, G = 0.7, 0.4
TOP, BOT = 5.6, 23.45
W = (36 - 2 * M - 3 * G) / 4
X = [M + i * (W + G) for i in range(4)]
PAD = 0.25
for x in X:
    rect(x, TOP, W, BOT - TOP, WHITE)
IW = W - 2 * PAD


def cfigure(path, y, frac, caption=None, col=None):
    """Figure at frac of the column's inner width, centred."""
    w = IW * frac
    return figure(path, col + (IW - w) / 2, y, w, caption) if caption is None else _capfig(path, col, y, w, caption)


def _capfig(path, col, y, w, caption):
    yy = figure(path, col + (IW - w) / 2, y, w)
    return text(col, yy - 0.08, IW, [[(caption, {"italic": True, "color": MUTED})]], size=14, space=0) + 0.04


# ---- column 1: background, motivation, goals ----
x, y = X[0] + PAD, TOP + 0.2
y = section(x, y, IW, "Background, Motivation, and Goals")
y = text(x, y, IW, [
    "Robots are sent into contaminated buildings so that people do not have to go. Their electronics tolerate only a limited "
    "cumulative dose, and a robot that fails inside is lost with its data and can block the way for others.",
    [B("Goal: "), N("a robot team finds a lost strong gamma source while every robot keeps enough dose to drive back out.")],
])
y = sub(x, y, IW, "The mission")
y = text(x, y, IW, [
    "• 4 robots, 20 × 20 m building with concrete walls, one door; one unknown Co-60 source (10–100 TBq).",
    "• Every 10 s: move, measure or withdraw. Readings get better near the source, and so does the dose.",
    [N("• "), B("Budget: "), N("0.1 Gy per robot, including the way out.")],
    [N("• "), B("Target: "), N("a robot over budget (in the field or stranded) in ≤ 5% of missions.")],
], space=4)
rect(x, y, IW, 2.2, RED)
text(x + 0.2, y + 0.1, IW - 0.4, [
    [("Key idea", {"bold": True, "color": WHITE, "size": 22})],
    [("A battery can be measured; radiation danger cannot. ", {"bold": True, "color": WHITE}),
     ("The dose of every move must be predicted from the team's uncertain guess of the source, the same guess it is trying to improve.",
      {"color": WHITE})],
], size=19, h=2.05)
y += 2.4
y = sub(x, y, IW, "Research questions")
y = text(x, y, IW, [
    [B("RQ1 "), N("Does an exit-reserve safety layer keep failures ≤ 5%, and at what cost in success?")],
    [B("RQ2 "), N("Is its predicted dose calibrated? If not, can the robots' dosimeters fix it online?")],
    [B("RQ3 "), N("Does multi-agent RL beat a greedy rule under the same safety layer?")],
], size=18, space=4)
y += 0.1
rect(x, y, IW, BOT - 0.25 - y, INK)
text(x + 0.2, y + 0.1, IW - 0.4, [
    [("Our contribution: a calibration-aware reserve", {"bold": True, "color": WHITE, "size": 21})],
    [("After every step each robot's dosimeter shows the dose it really received. Adaptive conformal inference "
      "(Gibbs & Candès 2021) turns that into an online safety margin:", {"color": WHITE})],
    [("θ ← θ + η(#misses − 3%·#checks)", {"bold": True, "color": WHITE})],
    [("prediction × e", {"bold": True, "color": WHITE}), ("θ", {"bold": True, "color": WHITE, "size": 13})],
    [("More surprises → bigger margin; fewer → it shrinks back. No offline data, no assumption that the dose model is right.",
      {"color": WHITE})],
], size=18, space=5, h=BOT - 0.45 - y)

# ---- column 2: process and methods (the algorithms) ----
x, y = X[1] + PAD, TOP + 0.2
y = section(x, y, IW, "Process and Methods")
y = sub(x, y, IW, "One real test mission, step by step")
y = cfigure(f"{FIG}/storyboard_col.png", y, 1.0, col=x)
y += 0.3
y = sub(x, y, IW, "① Estimate: one shared particle filter")
y = cfigure(f"{FIG}/alg_filter_poster.png", y, 1.0, col=x)
y = text(x, y, IW, [[N("All robots share one estimate. Each guess θ is weighted by how well it explains the counts, "),
                     B("w ∝ w · p(counts | θ)"), N(" (frames 1 → 2 above).")]],
         size=18)
y += 0.15
y = sub(x, y, IW, "② Decide: MAPPO, train together, act alone")
y += 0.1
y = cfigure(f"{FIG}/alg_policy_poster.png", y, 0.84, col=x)
y += 0.05
y = text(x, y, IW, [
    [B("PPO "), N("favours actions that beat the critic's estimate; "), B("MAPPO-Lagrangian "),
     N("adds a learned price λ on overdose. Baseline: greedy information-gain rule.")],
], size=18)

# ---- column 3: findings ----
x, y = X[2] + PAD, TOP + 0.2
y = sub(x, y, IW, "③ Check: keep enough dose to get home")
rect(x, y, IW, 0.72, SOFT, RED)
text(x, y, IW, [[("used + Q", {"bold": True}), ("97%", {"bold": True, "size": 14}), ("{ next step + way out } ≤ 0.1 Gy", {"bold": True})]],
     size=22, align=PP_ALIGN.CENTER, h=0.72, anchor=MSO_ANCHOR.MIDDLE)
y += 0.82
y = cfigure(f"{FIG}/alg_reserve.png", y, 0.76,
            "97th pct of 32 samples crosses the budget → withdraw.", col=x)
y += 0.15

y = section(x, y, IW, "Findings and Products")
y = sub(x, y, IW, "1. The check works (same 1,000 test missions)")
y = cfigure(f"{FIG}/p1_results_v2.png", y, 0.68, col=x, caption="Pilot runs (P1). Success and safety failures, 95% intervals; dots = training seeds; dashed line = 5% target.")
y = text(x, y, IW, [
    [N("• Greedy team without the check loses a robot in "), R("30.4%"), N(" of missions; with it "), R("4.2%"), N(" (CI 3.1–5.6) at 84.6% success.")],
    [N("• MAPPO-Lagrangian also meets the target (4.3%) with 5 points less success.")],
    [N("• A layer that "), B("knows"), N(" the true dose: 0% failures at the same success (85.2%).")],
], size=18, space=4)
y = sub(x, y, IW, "2. But the check is overconfident")
y = cfigure(f"{FIG}/calibration_dose.png", y, 0.80, col=x, caption="18,633 decisions. Right: rank of the true dose among 32 predictions; U-shape = too narrow.")
text(x, y, IW, [[N("True dose exceeds the 97th percentile in "), R("18%"), N(" of decisions, not 3%. "),
                 B("Safety comes from slack in the budget, not from the prediction.")]], size=18)

# ---- column 4: findings (cont.) + conclusion ----
x, y = X[3] + PAD, TOP + 0.2
y = sub(x, y, IW, "3. The fix holds when the dose model is wrong")
y = figure(f"{FIG}/calibrated_robust.png", x, y, IW, "True dose = 1–2 × the model's dose, unknown to the team; 500–1,000 test missions per point.")
y = text(x, y, IW, [[N("At 2× model error: uncalibrated check "), R("35%"), N(" failures, fixed 1.25× margin 26%, dosimeter-driven layer "),
                     R("2%"), N(" (success 69–81%).")]], size=18)
y = sub(x, y, IW, "4. Honest success and learned teams")
y = text(x, y, IW, [
    [N("• "), B("Strict success"), N(" (declared and within 1 m): rule 68.8%, calibrated layer 63.6%. Wrong declarations are gross errors (median 2.25 m).")],
    [N("• Learned teams found two reward loopholes (bonus without declaring; quitting at step 1). After closing both: "),
     B("MAPPO-Lagrangian "), R("72.6%"), N(" strict success at 5.7% failures (rule 68.8% / 4.2%); unconstrained MAPPO 88.4% but "),
     R("32%"), N(" failures; "), B("MAPPO + reserve"), N(" 85.6% at "), R("10%"),
     N(" failures: the uncalibrated check does not hold for a bolder learned team.")],
    [N("• "), B("MAPPO + dosimeter-driven layer: "), R("83.1%"), N(" strict success at "), R("1.7%"),
     N(" failures (2.8–4.8% at 1.5–2× dose error; reserve: 34–52%); fine-tuned with it in the loop: "),
     R("86.4%"), N(" at "), R("1.3%"), N(" (2× dose error: 74.8% at 4.0%); trained from scratch: "), R("82.4%"), N(" at "), R("2.0%"),
     N(". Better than the rule on both. One seed each.")],
], size=18, space=4)
y += 0.1
y = section(x, y, IW, "Conclusion and Next Steps")
y = text(x, y, IW, [
    "• Keep a reserved exit and plan with a high quantile, not the mean.",
    "• Check whether the safety layer is calibrated; ours was not.",
    "• Learning the margin from the robots' own dosimeters keeps the team safe when the model is wrong, at a moderate cost in success.",
    "• Learning makes the search better; calibration makes it safe: MAPPO + dosimeter-driven layer beats the rule on success and safety.",
    [B("Next: "), N("fix the filter's overconfidence · full study (10 seeds, 3,000+ missions) · unequal budgets · real robots.")],
], size=18, space=4)
text(x, BOT - 1.25, IW, [[("References: Gibbs & Candès, NeurIPS 2021 · Yu et al., NeurIPS 2022 · Gu et al., Artif. Intell. 2023 · "
                           "Proctor et al., J. Nucl. Eng. 2021 · Totten, Portland State Univ. 2023 · Abdelmeguid & Hasan, Robotics 2026",
                           {"color": MUTED})]], size=12, h=1.0)

os.makedirs("docs/poster", exist_ok=True)
prs.save("docs/poster/poster_NU.pptx")
print("saved docs/poster/poster_NU.pptx")
