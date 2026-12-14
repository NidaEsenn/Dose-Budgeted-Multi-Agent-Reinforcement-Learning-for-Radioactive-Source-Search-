# Poster talk script (about 8–9 minutes)

*Safe Cooperative Radiation Source Search: Every Robot Keeps Enough Dose to Come Home*

About 1,080 words, which is about 8–9 minutes at a calm pace and leaves time for questions in a 10-minute slot. Each part says where to point on the poster; **bold** marks what to stress.

---

## 0. Opening (about 25 s) — point at the title and the dark banner

Hi, I'm Nida. This project is about sending a team of robots into a building with a radioactive source, finding the source, and making sure **every robot can still drive back out**.

The result in one sentence is on this banner: a simple dose reserve cuts robot losses from 30% to about 4%, at almost no loss in success. And if the robots learn their safety margin from their own dosimeters, losses stay near 2% even when our dose model is wrong by a factor of two.

## 1. Motivation (about 45 s) — column 1, top

We send robots into contaminated buildings so that people don't have to go in. But their electronics only tolerate a limited total dose. A robot that fails inside is lost with its data, and it can block the way for the others.

So the goal is two things at once: **find a lost, strong gamma source**, and **keep every robot within a dose budget that still gets it back out**.

## 2. The mission (about 35 s) — "The mission"

We simulate a 20-by-20-metre building with concrete walls and one door, and a cobalt-60 source of unknown position and strength. Four robots start at the door. Every 10 seconds each robot moves, measures, or withdraws. Each has a budget of 0.1 gray, including the way out, and our target is a robot over budget in at most 5% of missions.

## 3. Why this is hard (about 40 s) — red "Key idea" box

The key difficulty: **a battery can be measured; radiation danger cannot.** The dose of the next step depends on where the source is, which is exactly what the team is still trying to find out. So the safety decision has to be made from the team's own uncertain guess.

That gives our three questions: does a reserve-based safety layer keep failures under 5%? Is its predicted dose calibrated? And can learning beat a hand-written rule under the same layer?

## 4. One mission, step by step (about 50 s) — column 2, the three map frames

This strip is a real test mission. Colour is the radiation field, the star is the source, the numbered squares are robots, and the blue dots are the team's guesses.

In frame 1 the guesses are everywhere. In frame 2, after two minutes, they have gathered on the source. In frame 3 the team declares. Robot 2's worst-case dose plus its way out reached the budget, so it **withdrew** along this dashed path. The bars show each robot's dose against the 0.1-gray line — nobody crosses it.

## 5. The three algorithms (about 1 min 40 s) — column 2, ① and ②, then column 3, ③

The system has three parts: estimate, decide, check.

**① Estimate.** The robots share one particle filter: 2,000 guesses of the source's position and strength. Every 10 seconds each guess is re-weighted by how well it explains the counts, and unlikely guesses are replaced. When the guesses lie within 0.3 metres, the team declares.

**② Decide.** We compare a greedy rule that goes where it expects to learn the most with multi-agent reinforcement learning, MAPPO. All robots share one policy, and during training a critic that sees the whole state scores the team — "train together, act alone". MAPPO-Lagrangian adds a learned price on overdose.

**③ Check** — top of column 3. Before any move the robot asks: dose received so far, plus the 97th percentile of *next step plus way out* over 32 guesses — is that under 0.1 gray? If yes, it moves; if not, it withdraws. Here the same robot is checked twice: first well under budget, then, 20 seconds later and closer to the source, over it — so it withdraws.

## 6. Results: the check works (about 45 s) — column 3, "1. The check works"

On the same 1,000 test missions, the greedy team without the check loses a robot in **30%** of missions; with it, **4.2%**, at about the same success. A layer that knew the true dose — impossible in reality — gives 0% failures at the same success. So the remaining room is in safety, not in success.

## 7. But the check is overconfident (about 45 s) — "2. But the check is overconfident"

Is the 97th percentile really a 97th percentile? No: the true dose exceeds it in **18%** of decisions, not 3%. The U-shaped histogram means the predictions are too narrow.

So **the system is safe because of slack in the budget, not because the prediction is right** — and that breaks when the dose model is wrong or the team gets bolder.

## 8. The fix (about 50 s) — column 1 dark box, then column 4, "3. The fix holds"

Our fix is in this dark box. After every step each robot's dosimeter shows the dose it really received. Adaptive conformal inference turns those surprises into a margin: more surprises, a bigger margin; fewer, it shrinks back. No offline data, and no assumption that the dose model is right.

In column 4 the true dose is 1.5 or 2 times the model, unknown to the team. At 2×, the uncalibrated check fails in **35%** of missions and a fixed 1.25× margin in 26%; the dosimeter-driven layer stays at **2%**.

## 9. Honest success and learned teams (about 1 min) — "4. Honest success and learned teams"

We report **strict success**: the team must declare, within one metre. That's 68.8% for the rule.

The learning agents found **two loopholes** in our reward — credit without declaring, and quitting at step one. After we closed both, MAPPO with the plain reserve reaches 85.6% strict success but **10% failures**: the uncalibrated check isn't enough for a bolder team.

With the dosimeter-driven layer, fine-tuned with it in the loop, the learned team reaches **86.4% strict success at 1.3% failures** — better than the rule on both — and still 74.8% at 4% when the dose is twice the model. That's one training seed; multi-seed runs are in progress.

## 10. Conclusion (about 35 s) — "Conclusion and Next Steps"

Three takeaways: keep a reserved exit and plan with a high quantile, not the mean; check whether your safety layer is calibrated — ours wasn't; and **learning makes the search better, calibration makes it safe.**

Next: fix the filter's overconfidence, a full study with ten seeds, unequal budgets, and real robots. Thank you — happy to take questions.

---

## Likely questions (short answers)

- **Why not just use a bigger fixed margin?** A fixed margin can't know how wrong the model is: at 2× error, 1.25× still fails in 26% of missions, and a 2× margin costs about 8 points of success even when the model is right.
- **Is ACI a guarantee?** Its guarantee is on the long-run miss rate of one sequence. Our missions are short and the margin resets each mission, so we report it as an empirical result, not a formal guarantee.
- **Why only one seed for the learned teams?** Training takes hours on CPU; three-seed runs are queued on the university cluster.
- **Why a 97th percentile?** It matches the 3% per-check miss rate that keeps total failures near the 5% target; ACI then adjusts the margin so the real miss rate matches it.
- **What do the robots observe?** Their own position, counts, remaining budget, the team's estimate and their teammates; only the critic sees the true source, and only during training.
