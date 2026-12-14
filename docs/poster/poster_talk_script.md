# Poster talk script (about 10 minutes)

*Safe Cooperative Radiation Source Search: Every Robot Keeps Enough Dose to Come Home*

About 1,350 words, which is about 10 minutes at a calm pace. Each part says where to point on the poster. Lines in **bold** are the ones to stress. If you are short on time, skip the parts marked *(optional)*.

---

## 0. Opening (about 30 s) — point at the title and the dark banner

Hi, I'm Nida. This project is about sending a team of robots into a building with a radioactive source, finding the source, and making sure **every robot can still drive back out**.

The one-sentence result is on this dark banner: a simple dose reserve cuts robot losses from 30% to about 4%, at almost no loss in success. And if the robots learn their safety margin from their own dosimeters, losses stay near 2% even when our dose model is wrong by a factor of two.

## 1. Motivation (about 1 min) — column 1, top

We send robots into contaminated buildings so that people don't have to go in. But robot electronics only tolerate a limited total dose. A robot that fails inside is lost, together with its data, and it can even block the way for the others.

So the goal is two things at once: a team of robots should **find a lost, strong gamma source**, and **every robot should keep enough dose budget to get back out**.

## 2. The mission (about 45 s) — "The mission"

Our test setting is a simulated building, 20 by 20 metres, with concrete walls and one door. Somewhere inside there is a cobalt-60 source; we don't know where it is or how strong it is.

Four robots start at the door. Every 10 seconds each robot can move, measure, or withdraw toward the door. Each robot has a budget of 0.1 gray, and that budget includes the dose it will receive on the way out. Our target is that a robot goes over budget in at most 5% of missions.

## 3. Why this is hard (about 45 s) — red "Key idea" box

Here's the key difficulty. **A battery can be measured; radiation danger cannot.** With a battery, you read the charge and you know how far you can go. With radiation, the dose of the next step depends on where the source is — and that is exactly what the team is still trying to find out.

So the safety decision has to be made from the team's own uncertain guess of the source. That leads to our three research questions: does a reserve-based safety layer keep failures under 5%? Is its predicted dose actually calibrated? And can learning beat a hand-written rule under the same safety layer?

## 4. One mission, step by step (about 1 min) — column 2, the three map frames

This strip is a real test mission. The colour is the radiation field, the star is the true source, the numbered squares are the robots, and the blue dots are the team's guesses of where the source is.

In frame 1, the robots enter and the guesses are spread everywhere. In frame 2, after two minutes of measurements, the guesses have gathered on the source. In frame 3, the team declares the source. Notice robot 2: its worst-case dose plus the dose of the way out reached the budget, so it **withdrew** along this dashed path. The bars underneath show each robot's dose against the 0.1-gray line — nobody crosses it.

## 5. The three algorithms (about 2 min) — column 2, ① and ②, then column 3, ③

The system has three parts: estimate, decide, check.

**① Estimate.** All robots share one particle filter: 2,000 guesses of the source's position and strength. Every 10 seconds the robots count gamma rays, each guess is re-weighted by how well it explains those counts, and unlikely guesses are replaced by likely ones. When the guesses lie within 0.3 metres, the team declares.

**② Decide.** We compare a greedy rule that goes where it expects to learn the most, with multi-agent reinforcement learning, MAPPO. In MAPPO all robots share one policy, and during training a critic that can see the whole state tells them how well the team is doing. That's "train together, act alone". We also tried MAPPO-Lagrangian, which puts a learned price on overdose.

**③ Check** — this is the safety layer, at the top of column 3. Before any move, the robot asks: the dose I've already received, plus the 97th percentile of *next step plus way out*, computed over 32 guesses of the source — is that still under 0.1 gray? If yes, the move is allowed. If not, the robot withdraws. In this example the same robot is checked twice: early on it's well under budget; 20 seconds later, closer to the source, the percentile crosses the budget and it withdraws.

## 6. Results: the check works (about 1 min) — column 3, "1. The check works"

All results are on the same 1,000 test missions. Without the check, the greedy team loses a robot in **30%** of missions. With the check, **4.2%**, and success barely changes, about 85%. A layer that knew the true dose — which we can't have in reality — gives 0% failures at the same success. So the remaining room is in safety, not in success.

## 7. But the check is overconfident (about 1 min) — "2. But the check is overconfident"

Then we asked: is the 97th percentile really a 97th percentile? It isn't. The true dose exceeds it in **18%** of decisions, not 3%. The histogram on the right has a U-shape, which means the predictions are too narrow.

So the honest conclusion is: **the system is safe because there is slack in the budget, not because the prediction is right.** And that would break as soon as the dose model is wrong, or the team becomes bolder.

## 8. The fix (about 1 min) — column 1 dark box, then column 4, "3. The fix holds"

Our fix is in the dark box in column 1. After every step, each robot's dosimeter shows the dose it really received. We use adaptive conformal inference to turn those surprises into a margin: more surprises, the margin grows; fewer, it shrinks back. No offline data, and no assumption that the dose model is correct.

In column 4 we make the true dose 1.5 or 2 times what the model says, and the team doesn't know. At 2×, the uncalibrated check fails in **35%** of missions, and a fixed 1.25× margin still fails in 26%. The dosimeter-driven layer stays at **2%**.

## 9. Honest success and learned teams (about 1 min 15 s) — "4. Honest success and learned teams"

Two things we learned along the way. First, we use **strict success**: the team must declare, and be within one metre. That's 68.8% for the rule.

Second, the learning agents found **two loopholes** in our reward — getting credit without declaring, and quitting at step one. After we closed both, learning clearly searches better: MAPPO with the plain reserve reaches 85.6% strict success, but **10% failures** — the uncalibrated check isn't enough for a bolder team.

With the dosimeter-driven layer, and fine-tuned with it in the loop, the learned team reaches **86.4% strict success at 1.3% failures** — better than the rule on both. Even with the dose twice the model, it's 74.8% success at 4%. This is one training seed so far; multi-seed runs are in progress.

## 10. Conclusion (about 45 s) — "Conclusion and Next Steps"

So, three takeaways. Keep a reserved exit and plan with a high quantile, not the mean. Check whether your safety layer is calibrated — ours wasn't. And **learning makes the search better; calibration makes it safe.**

Next, we want to fix the filter's overconfidence at the source, run the full study with ten seeds and more missions, look at unequal budgets, and test on real robots.

Thank you — happy to take questions.

---

## Likely questions (short answers)

- **Why not just use a bigger fixed margin?** A fixed margin can't know how wrong the model is: at 2× error, 1.25× still fails in 26% of missions, and a 2× margin costs about 8 points of success even when the model is right.
- **Is ACI a guarantee?** Its guarantee is on the long-run miss rate of one sequence. Our missions are short and the margin resets each mission, so we report it as an empirical result, not a formal guarantee.
- **Why only one seed for the learned teams?** Training takes hours on CPU; three-seed runs are queued on the university cluster.
- **Why a 97th percentile?** It matches the 3% per-check miss rate that keeps total failures near the 5% target; ACI then adjusts the margin so the real miss rate matches it.
- **What do the robots observe?** Their own position, counts, remaining budget, the team's estimate and their teammates; only the critic sees the true source, and only during training.
