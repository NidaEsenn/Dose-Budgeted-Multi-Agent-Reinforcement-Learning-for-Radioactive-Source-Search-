# Poster talk script (about 5 minutes)

*Safe Cooperative Radiation Source Search: Every Robot Keeps Enough Dose to Come Home*

About 550 words, about 4–5 minutes at a calm pace. Each part says where to point on the poster; **bold** marks what to stress.

---

## 1. Opening (about 30 s) — title and the dark strip under it

Hi, I'm Nida. We send robots into contaminated buildings so people don't have to go in. But robot electronics only survive a limited dose, and a robot that fails inside is lost. So our goal is: **find the radioactive source, and make sure every robot can still drive back out.**

**Our main result is written here at the top:** a dose reserve cuts robot losses from **30% to about 4%**, at almost no loss in success.

## 2. The problem (about 40 s) — column 1, "The mission" and red box

Four robots search a 20-by-20-metre building for a cobalt-60 source. Each robot has a budget of 0.1 gray, including the way out, and we want a robot over budget in at most 5% of missions.

The hard part is in this red box: **a battery can be measured; radiation danger cannot.** The dose of the next step depends on where the source is — which is exactly what the team is still trying to find.

## 3. One mission (about 40 s) — column 2, the three map frames

This is a real test mission. The blue dots are the team's guesses of the source. In frame 1 they're everywhere; in frame 2 they gather on the source; in frame 3 the team declares. Robot 2 got close to its budget, so it **withdrew** along this dashed path. The bars show nobody crossed the 0.1-gray line.

## 4. How it works (about 1 min) — ① ② in column 2, ③ in column 3

Three steps: estimate, decide, check.

**Estimate:** the robots share a particle filter — 2,000 guesses of the source, re-weighted every 10 seconds by the gamma counts.

**Decide:** either a greedy rule or multi-agent reinforcement learning, MAPPO — one shared policy, trained with a critic that sees the whole state.

**Check:** before every move, the robot asks: dose so far, plus the 97th percentile of *next step plus way out* — is that under the budget? If not, it withdraws.

## 5. Results (about 1 min) — column 3

Without the check, the team loses a robot in **30%** of missions; with it, **4.2%**, at the same success.

But the check is overconfident: the true dose exceeds its 97th percentile in **18%** of decisions, not 3%. So it's safe only because there's slack in the budget.

## 6. Our fix (about 40 s) — column 1 dark box, column 4 top

Our fix: after every step, each robot's dosimeter shows the dose it really got. If it's more than predicted, the safety margin grows; if not, it shrinks back.

When the true dose is **twice** what the model says, the old check fails in **35%** of missions — ours stays at **2%**.

## 7. Learned teams (about 40 s) — column 4, "4. Honest success"

We count success only if the team declares within one metre. The rule gets 68.8%.

Learning searches better, but with the old check it loses robots in 10% of missions. With our dosimeter-based layer, the learned team reaches **86.4% success at 1.3% losses** — better than the rule on both. Even trained from scratch with this layer, it gets 82% at 2%.

## 8. Conclusion (about 20 s) — "Conclusion and Next Steps"

So: **learning makes the search better; calibration makes it safe.** Next we want more seeds, unequal budgets, and real robots. Thank you!

---

## Likely questions (short answers)

- **Why not just use a bigger fixed margin?** It can't know how wrong the model is: at 2× error a 1.25× margin still fails in 26% of missions, and a 2× margin costs about 8 points of success when the model is right.
- **Is this a guarantee?** No, it's an empirical result; the method's guarantee is for long sequences, and our missions are short.
- **Why one seed for the learned teams?** Training takes hours on CPU; more seeds are queued on the university cluster.
- **Is 86.4% just a lucky warm start?** No: that team was fine-tuned from an earlier policy, but a team trained from scratch with the same layer gets 82.4% success at 2.0% losses — also better than the rule on both.
- **What do the robots observe?** Their position, counts, remaining budget, the team's estimate and teammates. Only the critic sees the true source, and only in training.
- **Did the learning agents cheat?** They found two reward loopholes (credit without declaring, quitting at step one); we closed both before these results.
