"""Deck v10: an 8-minute final talk built from v9.

    python scripts/make_deck_v10.py docs/Safe_Cooperative_Radiation_Source_Search_v9.pptx docs/Safe_Cooperative_Radiation_Source_Search_v10.pptx

Main deck (6 slides): cover, NEW recap (problem + approach in one slide), NEW what changed since the midterm,
final results, why it works, NEW conclusion. The midterm intro slides (2-6) and the plan slide move to the backups.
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
TPL = S(10)            # v9 backup "Pilot results": light cards 5/6/7 and 11/12/13, dark 8/9/10, title 2, number 25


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
    ids = (8, 9, 10) if dark else (5, 6, 7)
    box, t, x = (copy_shape(by_id(TPL, i), slide) for i in ids)
    place(box, left, top, w, h)
    place(t, left + 0.25 * IN, top + 0.13 * IN, w - 0.5 * IN, 0.35 * IN)
    place(x, left + 0.25 * IN, top + 0.52 * IN, w - 0.5 * IN, h - 0.6 * IN)
    set_text(t, title)
    set_text(x, text)


def new_slide(title):
    s = p.slides.add_slide(LAYOUT["CONTENT"])
    for ph in list(s.placeholders):
        ph._element.getparent().remove(ph._element)
    set_text(copy_shape(by_id(TPL, 2), s), title)
    copy_shape(by_id(TPL, 25), s)
    return s


def picture(slide, path, left, top, width=None, height=None):
    iw, ih = Image.open(path).size
    if width is None:
        width = height * iw / ih
    if height is None:
        height = width * ih / iw
    return slide.shapes.add_picture(path, Emu(int(left)), Emu(int(top)), Emu(int(width)), Emu(int(height)))


def to_backup(slide):
    rel = next(r for r in slide.part.rels.values() if r.reltype.endswith("/slideLayout"))
    if rel._target is not LAYOUT["BACKUP"].part:
        rel._target = LAYOUT["BACKUP"].part
        slide.shapes[0].top = Emu(365760)
    nt = slide.notes_slide.notes_text_frame
    if not nt.text.startswith("Backup"):
        nt.text = "Backup (midterm). " + nt.text


# ------------------------------------------------------------------ 1: cover
C = S(1)
set_text(by_text(C, "MIDTERM PROGRESS PRESENTATION"), "FINAL PRESENTATION")
notes(C, "(~20 s)\n"
      "Hi everyone, I'm Nida. Last time I showed you the problem and my plan. "
      "Today I'll give a one-slide recap, then go straight to the results.")

# ------------------------------------------------------------------ 2: recap
A = new_slide("Recap: find the source, bring every robot home")
picture(A, "docs/figures/storyboard.png", 0.45 * IN, 1.25 * IN, width=12.45 * IN)
picture(A, "docs/figures/alg_overview.png", 0.40 * IN, 3.10 * IN, width=7.55 * IN)
X2, W2 = 8.10 * IN, 4.80 * IN
card(A, X2, 3.05 * IN, W2, 1.55 * IN, "The task",
     "4 robots search a 20 × 20 m building for a strong gamma source. Every robot has a 0.1 Gy budget, "
     "including the way out.")
card(A, X2, 4.75 * IN, W2, 1.80 * IN, "The safety check",
     "used + Q97%{ next step + way out } ≤ 0.1 Gy, over 32 guesses of the source. "
     "If no move passes, the robot withdraws. Target: ≤ 5% of missions lose a robot.", dark=True)
notes(A, "(~1 min 15 s)\n"
      "A quick recap. A strong radioactive source is lost in a building. Four robots search for it. "
      "The closer they get, the better they measure, but the more radiation they take. "
      "Each robot has a budget of 0.1 gray, and that includes the drive back out.\n"
      "The top strip is one real test mission: the robots start at the door, the team's guesses gather on the source, "
      "the team declares it, and robot 2 withdraws before its dose runs out.\n"
      "Every 10 seconds, three steps: a shared particle filter estimates the source, a policy picks the moves, "
      "and a safety check approves them. The check asks: dose used, plus a bad-case estimate of the next step and the way out, "
      "must stay under the budget. If no move passes, the robot goes home. "
      "My target is that at most 5% of missions lose a robot.")

# ------------------------------------------------------------------ 3: since the midterm
M = new_slide("Since the midterm: three changes")
picture(M, "docs/figures/success_radius.png", 0.45 * IN, 1.45 * IN, width=7.55 * IN)
X3, W3 = 8.30 * IN, 4.60 * IN
card(M, X3, 1.40 * IN, W3, 1.55 * IN, "1  Honest success",
     "Counts only if the team declares, and its estimate is within 1 m. Checked from 0.25 to 5 m: the ranking never changes.")
card(M, X3, 3.10 * IN, W3, 1.55 * IN, "2  Two reward loopholes closed",
     "The learned robots got the bonus without declaring, then learned to quit at step 1. Fixed, and all teams retrained.")
card(M, X3, 4.80 * IN, W3, 1.75 * IN, "3  A calibrated check (ACI)",
     "Each robot's dosimeter tells the check when it guessed too low; the margin grows or shrinks online. "
     "This is now my main method.", dark=True)
notes(M, "(~1 min)\n"
      "Three things changed since the midterm.\n"
      "One: my advisor asked me not to assume the source is found. Now a mission counts as a success only if the team declares, "
      "and its estimate is within one meter. The plot shows success for thresholds from a quarter meter to five meters. "
      "The numbers drop, but the order of the methods never changes.\n"
      "Two: the learned robots found two loopholes in the reward. They got the bonus without declaring, and then learned to quit at step one. "
      "I closed both and retrained everything.\n"
      "Three: a calibrated safety check. I'll show why I needed it on the next two slides.")

# ------------------------------------------------------------------ 4, 5: results (from v9 7 and 8)
R, K = S(7), S(8)
notes(R, "(~1 min 30 s)\n"
      "These are the final results, on the same 1,000 test missions, with the honest success measure.\n"
      "Left: success. The rule finds the source in 69% of missions. Learning does much better, up to 88%.\n"
      "Right: robot losses. Without a safety check, the learned team loses a robot in 32% of missions. "
      "With my original check it is still 10%, twice the target.\n"
      "With the calibrated check, ACI, the learned team gets 86% success and loses a robot in only 1.3% of missions. "
      "Trained from scratch with the same check, it gets 82% at 2%. So this is not a lucky warm start. "
      "It beats the rule on both success and safety. These are one training run each; more runs are queued on the cluster.")
notes(K, "(~1 min 15 s)\n"
      "Why did the original check fail? I tested it. It plans for the 97th percentile, "
      "so the true dose should be higher only 3% of the time. It was 18%. "
      "The rule was safe only because it never used its full budget. A learned team does, so the slack is gone.\n"
      "ACI fixes this. After every step, the robot's own dosimeter says whether the prediction was too low. "
      "If yes, the margin grows. If not, it slowly shrinks.\n"
      "On this plot the true dose is up to twice what the model says, and the team doesn't know. "
      "The old check falls apart: 35 to 52% losses. With ACI, both teams stay under 5%.")

# ------------------------------------------------------------------ 6: conclusion
E = new_slide("Conclusion: learning finds it, calibration keeps it safe")
cw, gap, top = 4.0 * IN, 0.22 * IN, 1.55 * IN
card(E, 0.45 * IN, top, cw, 2.05 * IN, "RQ1  Does a reserve work?",
     "Yes. It cuts robot losses from 30% to 4.2% for the rule, at almost no cost in success.")
card(E, 0.45 * IN + cw + gap, top, cw, 2.05 * IN, "RQ2  Is the check honest?",
     "No: 18% misses instead of 3%. Learning the margin from the dosimeters (ACI) brings losses to 1–2%, "
     "and under 5% even when the dose model is 2× wrong.")
card(E, 0.45 * IN + 2 * (cw + gap), top, cw, 2.05 * IN, "RQ3  Does RL beat the rule?",
     "Yes, with ACI: 86.4% success at 1.3% losses (82.4% at 2.0% from scratch), versus 68.8% at 4.2% for the rule.")
card(E, 0.45 * IN, 3.90 * IN, 12.44 * IN, 1.15 * IN, "Next",
     "More training seeds (queued) · the full study: 10 seeds, 3,000+ missions · fewer wrong declarations · "
     "unequal budgets · a real-robot test")
card(E, 0.45 * IN, 5.40 * IN, 12.44 * IN, 1.15 * IN, "Take-away",
     "Learning makes the search better; calibration makes it safe. Every robot keeps enough dose to come home.", dark=True)
notes(E, "(~1 min)\n"
      "To answer my three questions.\n"
      "One: a dose reserve works. It cuts robot losses from 30% to about 4%.\n"
      "Two: but its bad-case estimate was not honest. Learning the margin from the robots' own dosimeters fixes that, "
      "even when the dose model is twice too low.\n"
      "Three: with that check, a learned team beats the hand-written rule on both success and safety.\n"
      "Next, I confirm this with more training runs, and then move to unequal budgets and a real robot.\n"
      "Learning makes the search better; calibration makes it safe. Thank you.")

# ------------------------------------------------------------------ backups
for n in (2, 3, 4, 5, 6, 9):
    to_backup(S(n))
set_text(S(9).shapes[0], "Plan (from the midterm, updated)")
set_text(by_text(S(20), "The 13 safety-layer settings"), "The 13 safety-layer settings behind backup slide 14")

order = [S(1), A, M, R, K, E] + [S(n) for n in (2, 3, 4, 5, 6, 9)] + [S(n) for n in range(10, 21)]
lst = p.slides._sldIdLst
els = {int(el.get("id")): el for el in lst}
ids = [s.slide_id for s in order]
for el in list(lst):
    lst.remove(el)
for i in ids:
    lst.append(els[i])
p.save(OUT)
words = sum(len(s.notes_slide.notes_text_frame.text.split()) for s in order[:6])
print("saved", OUT, len(order), "slides (6 main + %d backup); main notes %d words" % (len(order) - 6, words))
