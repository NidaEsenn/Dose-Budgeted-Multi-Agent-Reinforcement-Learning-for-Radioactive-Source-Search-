"""Deck v9: v8 plus the final results (P3 retraining, MAPPO + calibration-aware layer, dose-model error).

    python scripts/make_deck_v9.py docs/Safe_Cooperative_Radiation_Source_Search_v8.pptx docs/Safe_Cooperative_Radiation_Source_Search_v9.pptx

Main deck (9 slides): 1-6 unchanged, 7 NEW final results, 8 NEW why it works (calibration + dose-model error),
9 plan (updated). The pilot results and the rule trade-off slide move to the backups.
"""
import copy
import sys

from PIL import Image
from pptx import Presentation
from pptx.util import Emu

SRC, OUT = sys.argv[1], sys.argv[2]
p = Presentation(SRC)
V = list(p.slides)
S = lambda n: V[n - 1]
by_id = lambda s, sid: next(sh for sh in s.shapes if sh.shape_id == sid)
by_text = lambda s, t: next(sh for sh in s.shapes if sh.has_text_frame and sh.text_frame.text.startswith(t))
LAYOUT = {l.name: l for l in p.slide_layouts}
IN = 914400


def set_text(shape, text):
    para = shape.text_frame.paragraphs[0]
    if not para.runs:
        para.add_run()
    para.runs[0].text = text
    for r in para.runs[1:]:
        r._r.getparent().remove(r._r)
    for extra in shape.text_frame.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)


def notes(slide, text):
    ns = slide.notes_slide
    if ns.notes_placeholder is None:
        body = next(ph for ph in V[0].notes_slide.placeholders if ph.placeholder_format.type == 2)
        ns.shapes._spTree.append(copy.deepcopy(body._element))
    ns.notes_text_frame.text = text


def copy_shape(src_shape, dst_slide):
    el = copy.deepcopy(src_shape._element)
    used = [int(x) for x in dst_slide.shapes._spTree.xpath(".//p:cNvPr/@id")]
    el.xpath(".//p:cNvPr")[0].set("id", str(max(used + [1]) + 1))
    dst_slide.shapes._spTree.append(el)
    return dst_slide.shapes[-1]


def place(sh, left, top, width, height):
    sh.left, sh.top, sh.width, sh.height = (Emu(int(v)) for v in (left, top, width, height))


def card(slide, left, top, w, h, title, text, dark=False):
    ids = (8, 9, 10) if dark else (5, 6, 7)       # slide 7 of v8: light cards 5/6/7 and 11/12/13, dark 8/9/10
    box, t, x = (copy_shape(by_id(S(7), i), slide) for i in ids)
    place(box, left, top, w, h)
    place(t, left + 0.25 * IN, top + 0.13 * IN, w - 0.5 * IN, 0.35 * IN)
    place(x, left + 0.25 * IN, top + 0.52 * IN, w - 0.5 * IN, h - 0.6 * IN)
    set_text(t, title)
    set_text(x, text)


def new_slide(title):
    s = p.slides.add_slide(LAYOUT["CONTENT"])
    for ph in list(s.placeholders):
        ph._element.getparent().remove(ph._element)
    set_text(copy_shape(by_id(S(7), 2), s), title)
    copy_shape(by_id(S(7), 25), s)                 # slide number
    return s


def picture(slide, path, left, top, width=None, height=None):
    iw, ih = Image.open(path).size
    if width is None:
        width = height * iw / ih
    if height is None:
        height = width * ih / iw
    return slide.shapes.add_picture(path, Emu(int(left)), Emu(int(top)), Emu(int(width)), Emu(int(height)))


def to_backup(slide, title):
    rel = next(r for r in slide.part.rels.values() if r.reltype.endswith("/slideLayout"))
    rel._target = LAYOUT["BACKUP"].part
    slide.shapes[0].top = Emu(365760)
    set_text(slide.shapes[0], title)


# ------------------------------------------------------------------ NEW 7: final results
R = new_slide("Final results: better and safer than the rule")
picture(R, "docs/figures/final_results.png", 0.45 * IN, 1.35 * IN, width=8.35 * IN)
X, W = 8.95 * IN, 3.85 * IN
card(R, X, 1.40 * IN, W, 1.45 * IN, "Two reward loopholes, fixed",
     "Robots earned the bonus without declaring, then quit at step 1. Fixed: success needs a declaration; quitting costs −1.")
card(R, X, 3.00 * IN, W, 1.45 * IN, "Old check fails for a bold team",
     "MAPPO + reserve finds the source 86% of the time but loses a robot in 10% of missions (rule: 4.2%).")
card(R, X, 4.60 * IN, W, 1.60 * IN, "MAPPO + ACI: better and safer",
     "86.4% success at 1.3% losses (fine-tuned); 82.4% at 2.0% trained from scratch. Rule: 68.8% at 4.2%. One seed each.", dark=True)
notes(R, "(~1 min 15 s)\n"
      "These are the final results, same 1,000 test missions. I now count a success only if the team actually names the source within one meter.\n"
      "First, learning had two reward loopholes: robots got the bonus without declaring, and then learned to quit at step one. I closed both and retrained.\n"
      "Left: learning finds the source much more often than the rule, up to 88%. Right: but without a good safety check it loses robots: 32% with no layer, and still 10% with my original reserve check.\n"
      "With the calibrated check, ACI, the learned team gets 86% success and loses a robot in only 1.3% of missions. "
      "Trained from scratch with the same check, it gets 82% at 2%, so it is not a lucky warm start. "
      "That's better than the rule on both axes. It's one training seed each so far; more runs are queued.")

# ------------------------------------------------------------------ NEW 8: why it works
K = new_slide("Why it works: the dosimeter fixes the check")
picture(K, "docs/figures/final_robust.png", 0.55 * IN, 1.35 * IN, height=4.95 * IN)
card(K, X - 0.25 * IN, 1.40 * IN, W + 0.25 * IN, 1.55 * IN, "The old check was overconfident",
     "True dose exceeded its 97th-percentile prediction 18% of the time, not 3%. The rule was safe only thanks to slack.")
card(K, X - 0.25 * IN, 3.10 * IN, W + 0.25 * IN, 1.45 * IN, "ACI: learn the margin online",
     "After each step the robot's dosimeter checks the prediction. Missed → bigger margin; fine → shrink it.")
card(K, X - 0.25 * IN, 4.70 * IN, W + 0.25 * IN, 1.50 * IN, "Holds when the model is wrong",
     "True dose 2× the model: old check loses robots in 35–52% of missions, ACI in 2–4%.", dark=True)
notes(K, "(~1 min)\n"
      "Why does this work? I tested whether my original check is honest. It plans for the 97th percentile, so the true dose should be above it only 3% of the time. It was 18%. The rule was safe only because it kept slack.\n"
      "A learned team uses its budget fully, so that slack disappears. That's the 10%.\n"
      "My fix, ACI: after every step the robot's own dosimeter tells it whether the prediction was too low. If yes, the margin grows; if not, it slowly shrinks. No extra data, no assumption that the dose model is right.\n"
      "On this plot the true dose is up to twice what the model says, and the team doesn't know. The old check falls apart: 35% for the rule, 52% for the learned team. With ACI both stay under 5%.")

# ------------------------------------------------------------------ 9: plan, updated
P = S(9)
set_text(P.shapes[0], "Plan: confirm it, then scale up")
set_text(by_text(P, "2 of 3 methods done"), "All methods done, with strict success")
set_text(by_text(P, "2  Calibration-aware"), "2  Calibration-aware safety layer ✓")
set_text(by_text(P, "Make the bad case honest"), "MAPPO + ACI: 86.4% success, 1.3% losses")
set_text(by_text(P, "main method"), "main method ✓")
today_line = by_text(P, "today")
for sh in P.shapes:
    if sh.shape_type == 1 and sh.name == "Rectangle 36":
        sh.left = Emu(int(6.62 * IN))
today_line.left = Emu(int(6.66 * IN))
notes(P, "(~1 min)\n"
      "Where I am. The pilot is done and the main method works: with the calibrated check, a learned team beats the rule and stays safe.\n"
      "Next, I confirm this with more training runs: three seeds are queued on the cluster, then the full study with 10 runs per method and over 3,000 test missions.\n"
      "Then robots with different budgets, a real-robot test, and writing.\n"
      "To close: learning makes the search better; calibration makes it safe. Every robot keeps enough dose to come home. Thank you.")

# ------------------------------------------------------------------ old 7 and 8 become backups
to_backup(S(7), "Pilot results (P1, loose success)")
set_text(by_text(S(7), "All methods: current rules"),
         "Pilot (P1): same 1,000 test missions, loose success (estimate within 1 m, declaration not required). Learned: 3 training runs pooled.")
notes(S(7), "Backup. Pilot runs with the original reward and the loose success metric. The withdraw action fixed the timid "
      "MAPPO-Lagrangian (10% → 80%). Loose success overstated localization; the main results slide uses the strict metric.")
to_backup(S(8), "Rule trade-off: safer settings find the source less often")
nt = S(8).notes_slide.notes_text_frame
nt.text = "Backup. " + nt.text
set_text(by_text(S(18), "The 13 safety-layer settings"), "The 13 safety-layer settings behind backup slide 11")

order = [S(1), S(2), S(3), S(4), S(5), S(6), R, K, S(9), S(7), S(8)] + [S(n) for n in range(10, 19)]
lst = p.slides._sldIdLst
els = {int(el.get("id")): el for el in lst}
ids = [s.slide_id for s in order]
for el in list(lst):
    lst.remove(el)
for i in ids:
    lst.append(els[i])
p.save(OUT)
print("saved", OUT, len(order), "slides (9 main + 11 backup)")
