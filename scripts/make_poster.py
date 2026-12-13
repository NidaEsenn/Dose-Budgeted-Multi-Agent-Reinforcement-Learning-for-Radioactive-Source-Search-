"""Conference poster, 48 x 36 in landscape, three columns -> docs/poster/poster.pptx.

Run: python scripts/make_poster.py   (then render with LibreOffice to check)
Numbers come from docs/results/*.json and docs/DESIGN_DECISIONS.md (D27-D32).
"""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from PIL import Image
import os

NAVY, BLUE, ORANGE = RGBColor(0x14, 0x21, 0x3D), RGBColor(0x2F, 0x6F, 0xB3), RGBColor(0xE0, 0x87, 0x1F)
GREY, LIGHT, WHITE = RGBColor(0x33, 0x33, 0x33), RGBColor(0xEE, 0xF3, 0xF9), RGBColor(0xFF, 0xFF, 0xFF)
FIG = "docs/figures"
FONT = "Calibri"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(48), Inches(36)
s = prs.slides.add_slide(prs.slide_layouts[6])


def box(x, y, w, h, fill=None, line=None):
    sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.shadow.inherit = False
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line; sh.line.width = Pt(3)
    return sh


def text(x, y, w, h, paras, size=24, color=GREY, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, space=8):
    """paras: list of str or list of runs [(text, {bold, color, size, italic})]; '• ' prefix = bullet."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05); tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align; para.space_after = Pt(space)
        runs = [(p, {})] if isinstance(p, str) else p
        for t, st in runs:
            r = para.add_run(); r.text = t
            f = r.font; f.name = FONT; f.size = Pt(st.get("size", size)); f.bold = st.get("bold", False)
            f.italic = st.get("italic", False); f.color.rgb = st.get("color", color)
    return tb


def est(paras, size=24, w=14.9, space=8):
    """Rough text height in inches (Calibri: ~0.48 em average character width)."""
    import math
    cpl = w / (0.48 * size / 72)
    h = 0
    for p in paras:
        runs = [(p, {})] if isinstance(p, str) else p
        n = sum(len(r[0]) for r in runs)
        h += math.ceil(max(n, 1) / cpl) * 1.2 * size / 72 + space / 72
    return h + 0.1


def para(x, y, w, paras, size=26, **kw):
    text(x, y, w, est(paras, size, w, kw.get("space", 8)) + 0.2, paras, size=size, **kw)
    return y + est(paras, size, w, kw.get("space", 8)) + 0.25


def heading(x, y, w, num, title):
    box(x, y, w, 0.75, fill=NAVY)
    text(x + 0.2, y, w - 0.4, 0.75, [[(f"{num}  ", {"color": ORANGE, "bold": True}), (title, {"color": WHITE, "bold": True})]],
         size=34, anchor=MSO_ANCHOR.MIDDLE)
    return y + 0.95


def figure(path, x, y, w, caption=None, cap_size=18):
    iw, ih = Image.open(path).size
    h = w * ih / iw
    s.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))
    y += h + 0.1
    if caption:
        text(x, y, w, 0.8, [[(caption, {"italic": True})]], size=cap_size, color=RGBColor(0x55, 0x55, 0x55))
        y += 0.75
    return y + 0.15


B = lambda t: (t, {"bold": True})
N = lambda t: (t, {})
O = lambda t: (t, {"bold": True, "color": ORANGE})

# ---------- header ----------
box(0, 0, 48, 6.3, fill=NAVY)
text(1, 0.45, 46, 1.6, ["Safe Cooperative Radiation Source Search: Every Robot Keeps Enough Dose to Come Home"],
     size=74, color=WHITE, align=PP_ALIGN.CENTER)
text(1, 2.05, 46, 0.8, [[("Nida Esen", {"bold": True, "color": WHITE}), ("   ·   Advisor: Prof. Nadim Saad   ·   Northeastern University, San Jose, CA",
                                                                       {"color": WHITE})]], size=34, align=PP_ALIGN.CENTER)
box(4, 3.25, 40, 2.6, fill=ORANGE)
text(4.3, 3.3, 39.4, 2.5, [[("A dose reserve cuts robot losses from 30% to 4% at almost no loss in success. ", {"bold": True, "color": WHITE}),
                            ("Learning its safety margin from the robots' own dosimeters keeps losses near 2% even when the dose model is 2× wrong.",
                             {"color": WHITE})]], size=40, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

M, G, TOP = 1.0, 0.6, 6.9
W = (48 - 2 * M - 2 * G) / 3
X = [M, M + W + G, M + 2 * (W + G)]

# ---------- column 1: why and what ----------
x, y = X[0], TOP
y = heading(x, y, W, "1", "Why: robots die from radiation too")
y = text(x, y, W, 3.6, [
    "Robots are sent into contaminated buildings so that people do not have to go. But their electronics tolerate only a "
    "limited cumulative dose, and a robot that breaks down inside is lost with its data and can block the way for others.",
    [B("Goal: "), N("find a lost strong gamma source with a robot team, while every robot keeps enough dose budget to drive back out.")],
], size=25) and y + 3.7

y = heading(x, y, W, "2", "The problem: information and danger are in the same place")
y = text(x, y, W, 4.2, [
    "• 4 robots enter a 20 × 20 m building with concrete walls through one door; one unknown Co-60 source (10–100 TBq).",
    "• Every 10 s each robot moves, measures or withdraws. Counts grow near the source, and so does the dose.",
    [N("• "), B("Budget: "), N("0.1 Gy per robot, including the dose of the way out.")],
    [N("• "), B("Safety target: "), N("a robot over budget (in the field or stranded) in ≤ 5% of missions.")],
], size=24, space=6) and y + 4.35
y = figure(f"{FIG}/particles.png", x, y, W,
           "The team's shared belief: 2,000 guesses of (x, y, strength) shrink onto the source as readings arrive.")

box(x, y, W, 3.9, fill=NAVY)
text(x + 0.3, y + 0.15, W - 0.6, 3.6, [
    [O("Key idea")],
    [("A battery can be measured. Radiation danger cannot: ", {"bold": True, "color": WHITE}),
     ("the dose of every move must be predicted from the team's uncertain guess of the source, the same guess it is trying to improve.",
      {"color": WHITE})],
], size=27)
y += 4.2

y = heading(x, y, W, "3", "How it works: estimate → decide → check")
y = figure(f"{FIG}/alg_overview.png", x, y, W)
text(x, y, W, 4.5, [
    [B("Estimate: "), N("particle filter shared by the team; declare when the spread is under 0.3 m.")],
    [B("Decide: "), N("greedy information-gain rule, MAPPO (shared policy, centralised critic in training) or MAPPO-Lagrangian (a learned price on going over budget).")],
    [B("Check: "), N("the exit-reserve layer (next column). Withdraw is always allowed.")],
], size=24, space=6)

# ---------- column 2: the safety layer ----------
x, y = X[1], TOP
y = heading(x, y, W, "4", "The safety check: keep enough dose to get home")
box(x, y, W, 1.3, fill=LIGHT, line=BLUE)
text(x, y, W, 1.3, [[("used  +  Q", {"bold": True, "color": NAVY}), ("97%", {"bold": True, "color": NAVY, "size": 22}),
                     ("{ next step + way out }  ≤  0.1 Gy", {"bold": True, "color": NAVY})]],
     size=38, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
y += 1.5
y = figure(f"{FIG}/alg_reserve.png", x, y, W,
           "One robot, 20 s apart. The 97th percentile over 32 sampled sources is first far below the budget (move allowed), "
           "then crosses it near the source: the robot withdraws.")
y = text(x, y, W, 1.6, ["Plan for a bad case, not the average: planning with the posterior mean still loses robots in 14.7% of missions."],
         size=24) and y + 1.3

y = heading(x, y, W, "5", "Is the check honest? No: it is overconfident")
y = figure(f"{FIG}/calibration_dose.png", x, y, W,
           "18,633 robot decisions. Left: how often the true dose exceeds each predicted quantile. Right: rank of the truth among 32 predictions (U-shape = too narrow).")
y = text(x, y, W, 2.6, [
    [N("The true dose exceeds the predicted 97th percentile in "), O("18%"), N(" of decisions, not 3%, and more often later in a mission (13% → 21%). "),
     B("The rule is safe only because of slack in the budget.")],
], size=24) and y + 2.3

box(x, y, W, 35.2 - y, fill=NAVY)
text(x + 0.3, y + 0.15, W - 0.6, 35.0 - y, [
    [O("Our fix: a calibration-aware reserve")],
    [("After every step each robot's dosimeter shows the dose it really received. We use that as an online check "
      "(adaptive conformal inference, Gibbs & Candès 2021):", {"color": WHITE})],
    [("θ ← θ + η ( #misses − 3% · #checks ),     prediction × e", {"color": WHITE, "bold": True}),
     ("θ", {"color": WHITE, "bold": True, "size": 18})],
    [("Too many surprises → bigger margin; few surprises → the margin shrinks back. No offline calibration data, "
      "no assumption that the dose model is right.", {"color": WHITE})],
], size=25, space=10)

# ---------- column 3: results ----------
x, y = X[2], TOP
y = heading(x, y, W, "6", "Results: same 1,000 test missions")
y = figure(f"{FIG}/p1_results.png", x + 1.3, y, W - 2.6,
           "Success and safety failures, 95% intervals; dots = training seeds; dashed = 5% target.")
y = text(x, y, W, 3.4, [
    [N("• Without the check, the greedy team loses a robot in "), O("30.4%"), N(" of missions; with it "), O("4.2%"), N(" (CI 3.1–5.6) at 84.6% success.")],
    [N("• MAPPO-Lagrangian also meets the target (4.3%), but with 5 points less success.")],
    [N("• Headroom: a layer that "), B("knows"), N(" the true dose reaches 0% failures at the same success (85.2%).")],
], size=23, space=5) and y + 3.35

y = heading(x, y, W, "7", "When the dose model is wrong")
y = figure(f"{FIG}/calibrated_robust.png", x, y, W,
           "True dose = 1–2 × the model's dose, unknown to the team. 500–1,000 test missions per point.")
y = text(x, y, W, 2.5, [
    [N("At 2× model error the uncalibrated check fails in "), O("35%"), N(" of missions and a fixed 1.25× margin in 26%; "
     "the dosimeter-driven layer stays at "), O("2%"), N(" (success 69–81%).")],
], size=23) and y + 1.75

y = heading(x, y, W, "8", "Learned teams and honest success")
y = text(x, y, W, 4.4, [
    [N("• "), B("Strict success"), N(" = team "), B("declared"), N(" and within 1 m: rule 68.8%, calibrated layer 63.6%; wrong declarations are gross errors (median 2.25 m).")],
    [N("• The learned teams found two reward loopholes: success paid without a declaration, then quitting at step 1. "
       "Both are closed. Retrained teams under the same check: "), ("[results pending]", {"bold": True, "color": ORANGE})],
], size=23, space=5) and y + 4.2

box(x, y, W, 35.2 - y, fill=LIGHT, line=BLUE)
text(x + 0.25, y + 0.1, W - 0.5, 35.0 - y, [
    [B("Takeaways")],
    "• Keep a reserved exit, and plan with a high quantile, not the mean.",
    "• Check whether the safety layer is calibrated; ours was not. Learning the margin from the robots' own dosimeters keeps it safe when the model is wrong.",
    [N("Next: "), N("fix the filter's overconfidence · full study (10 seeds, 3,000+ missions) · unequal budgets · real robots.")],
    [("Refs: Gibbs & Candès, NeurIPS 2021 · Yu et al., NeurIPS 2022 (MAPPO) · Gu et al., Artif. Intell. 2023 (MAPPO-L) · "
      "Proctor et al., J. Nucl. Eng. 2021 · Totten, PSU 2023 (RAD-TEAM) · Abdelmeguid & Hasan, Robotics 2026", {"size": 16})],
], size=22, space=5)

os.makedirs("docs/poster", exist_ok=True)
prs.save("docs/poster/poster.pptx")
print("saved docs/poster/poster.pptx")
