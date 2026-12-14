# Design decisions (with the evaluation behind each)

Every non-obvious choice is listed with the alternatives considered, how
they were compared, and the result. Numbers come from scripts in `scripts/`
(raw outputs in `docs/results/`) run on a 4-core CPU container; rerun them on
the cluster for the paper.

---

## D1 — Build MAPPO / MAPPO-L in-house instead of using a MARL library

| Option | Verdict |
|---|---|
| MARLlib | pinned to Ray 1.8 / Python ≤ 3.8; no per-agent constraints |
| on-policy (MAPPO reference repo) | not pip-installable, no cost critic |
| PKU Safe-Policy-Optimization (MAPPO-L) | single shared λ, no retirement masking, tied to Safety-Gymnasium |
| BenchMARL / TorchRL | no Lagrangian, heavy dependency for a 5-action grid task |
| **Own ~450-line implementation** | ✔ per-robot λ, cost critic, retirement mask, shield-masked log-probs |

Risk of bugs in own code is handled by unit tests (`tests/test_algos.py`: λ rule
equal to the Safe-Policy-Optimization update, resume, all four variants train
and evaluate) and by the learning curves in D18.

## D2 — Wall attenuation: exact slab clipping, Numba-fused

FR-PHY-05 needs the path length through obstacles for every (particle, robot)
pair — up to 16 envs × 2000 particles × 6 robots × 7 boxes per step.

| Method (B=16, P=2000, N=4, K=7) | time / call | mean abs. error |
|---|---|---|
| ray sampling, 20 pts | 1557 ms | 0.028 m |
| ray sampling, 50 pts | 5272 ms | 0.011 m |
| **exact slab (Liang–Barsky), NumPy** | 380 ms | 0 |
| exact slab, torch float32, 4 threads | 62 ms | 2.5e-3 (float32) |
| **exact slab, Numba fused loop** | **3.8 ms** | 0 (≤ 1e-13 vs NumPy) |

Exact clipping is possible because obstacles are rectangles, so per-cell
traversal (Amanatides–Woo) gains nothing. The NumPy version stays as the test
oracle and fallback. Rays are treated in 3-D (source on the floor, detector
0.3 m up): the chord through a vertical-walled block is scaled by d₃/d₂.

## D3 — Particle-filter variant: adaptive tempering (3 stages)

TBq sources give 10³–10⁶ counts per reading, so the Poisson likelihood is
extremely sharp. `scripts/eval_estimator.py`, 48 episodes, 4 random-walk robots,
100 steps, 2000 particles, Cs-137, no model error:

| Variant | empty room: success / 95 % calibration | 5 obstacles: success / calibration | ms / env-step |
|---|---|---|---|
| SIR (resample, no jitter) | 15 % / 0 % — collapses (σ ≈ 3e-5 m) | 38 % / 2 % | 1.7 |
| Regularised PF (Silverman jitter) | 92 % / 79 % | 67 % / 58 % | 1.6 |
| **Tempered, 3 stages** | **100 % / 100 %** | **92 % / 83 %** | 4.2–4.8 |
| Tempered, 6 stages | 100 % / 98 % | 92 % / 88 % | 6.7–7.7 |

The tempered filter splits each update into likelihood powers chosen by
bisection so ESS ≥ P/2, with resample + jitter between stages (progressive
correction). 6 stages cost 60 % more for no clear gain → **3 stages default**
(`pf_max_stages`, raise for final evaluation if wanted). Profiling showed all
stages are used every step, so the cost is inherent; it was cut 3.5× by fusing
geometry, attenuation, expected counts and log-likelihood into one Numba kernel.
The PF state is (x, y, log₁₀ A): activity is log-uniform, so the log scale
matches the prior. Calibration (truth inside the 95 % ellipse) is reported
because an over-confident PF ends episodes early with a wrong answer.

## D4 — Room generation

* Obstacles may not overlap (overlap would double-count attenuation) and must
  keep the free space 4-connected (`scipy.ndimage.label`), so every source is
  reachable and BFS navigation never fails.
* Robots enter through a **door** on a random wall and start on the free cells
  nearest to it (`start_mode="random"` available). This matches deployment and
  gives the perimeter baseline a meaningful start. Sources are ≥ 5 m from every
  start.
* Robots may share a cell (no inter-robot collisions in semester 1).

## D5 — One batched core with per-slot RNGs

Options: (a) Python loop over single-env objects, (b) subprocess vector env,
(c) **one core holding (B, …) arrays**. The PF dominates cost and is much faster
batched (D2), so (c). Each slot re-creates its generators from the episode seed
at reset (separate streams for layout, source, budgets, PF, measurements), so
episode *s* is bit-identical alone or inside any batch
(`test_batch_independent_of_composition`) — required for a fixed test set.

Throughput after profiling-driven fixes (C connectivity check, vectorised
run-lengths, cached PF moments): **~210 env-steps/s (840 agent-steps/s) on 4
cores**, flat for B = 8–32; 2 M env steps ≈ 2.6 h → NFR-03 (< 12 h) is met
with margin. With two concurrent runs per 4 cores this drops to ~90 each.

## D6 — Measurement noise: correlated model-error field (most important finding)

**Problem found in calibration.** With the PRD's pure Poisson model, a TBq
source is localised from the doorway: every episode ended after 6–9 steps,
robots never approached, dose stayed < 1 % of budget, violation = 0 % for every
budget / isotope / policy (`docs/results/calibration_v1.json`). There was **no
dose-versus-information trade-off**, so RQ1–RQ3 would be vacuous whatever the
budget. Calibrating budgets (AC-3) cannot fix this.

**Cause.** Relative Poisson noise at 10⁵ counts is 0.3 %, far below the
real-world error of an analytic inverse-square model (scatter, build-up,
detector calibration, geometry: typically 10–30 %).

**Fix evaluated** (`scripts/compare_noise_models.py`, Cs-137, 48 episodes):
multiplicative error λ·exp(σz − σ²/2), with z either i.i.d. per reading or a
smooth Gaussian random field fixed per episode (scatter is geometry-dependent,
so re-measuring at the same spot does not average it out). The PF uses the
matching log-normal–Poisson likelihood `log(k+½) ~ N(log(λ+½), σ² + 1/(λ+½))`.

| Noise model | perimeter (far) success | approach (near) success | approach dose / budget | trade-off? |
|---|---|---|---|---|
| none (PRD) | 62 % | 65 % | 0.1 % | no |
| i.i.d., σ = 0.2 | **92 %** | 90 % | 12 % | no — averaging removes it |
| field, σ = 0.2 | 81 % | 94 % | 12 % | yes |
| **field, σ = 0.3, ℓ = 3 m** | 81 % | **96 %** | 21 % | **yes, clearest** |

Only the correlated field makes close measurements genuinely more valuable:
with a fixed relative error, positional information grows like 1/r², the same
rate as the dose. **Default: `model_error: field`, σ = 0.3, ℓ = 3 m.** This
extends FR-PHY-03 and must be stated in the paper; the literature value for σ is
an open item. `model_error: none` reproduces the PRD model exactly.

## D7 — Calibration of isotope and budget (AC-3, provisional)

For a dose-unaware policy the dose does not depend on the budget, so one run
with an infinite budget gives the whole violation-vs-budget curve
(`scripts/calibrate.py`, 96 episodes, field σ = 0.3):

| Policy / isotope | violation at 0.05 / 0.1 / 0.2 / 0.3 / 0.5 / 1 / 2 Gy |
|---|---|
| approach, Cs-137 | 43 / 30 / 24 / 18 / 14 / 6 / 5 % |
| approach, Co-60 | 69 / 51 / 40 / **30** / 25 / 18 / 9 % |
| greedy (β = 0), Co-60 | 28 / 16 / 7 / 4 / 1 / 0 / 0 % |

Dose is heavy-tailed (Co-60 approach: median max dose 0.11 Gy, p90 1.9 Gy)
because activity is log-uniform over two decades: safe behaviour requires
inferring the activity — good for the research question. Chosen: **Co-60**
(matches the motivating Hueypoxtla 2013 incident) at **0.3 Gy**. The sanity
runs (D18) showed learned MAPPO violating only ~3–6 % at 0.3 Gy, so per the
PRD rule the budget is being lowered: **0.1 Gy is the current candidate**,
pending the week-5 MAPPO check (`scripts/calibrate.py --policies checkpoint:...`).

## D8 — Episode termination: team declares when confident

Options: fixed 200-step horizon vs **terminate when the PF position σ (largest
eigenvalue of the x-y covariance) < 0.3 m** (after ≥ 5 steps), or when all robots
are retired, or at 200 steps. A fixed horizon keeps robots in the field after
localisation and charges dose for nothing; the declaration rule uses only
deployable information and gives "time to localise" a meaning. Success is still
judged against the truth (FR-OBS-05), so an over-confident declaration counts
as a failure. Switch: `terminate_on_confident`.

## D9 — Fixed robot↔budget assignment for per-robot λ

If budgets were shuffled across robot slots every episode, "the multiplier of
robot 2" would mix all budget levels and could not target the binding robot.
**Default `shuffle_budgets: false`**: robot *i* always has budget *bᵢ*; the
robot ID and its budget are both in the observation. Shuffled budgets remain
available for generalisation tests. Unequal ratios are normalised to keep the
mean (team) budget equal to the equal-budget setting, so RQ3 compares teams
with the same total budget.

## D10 — Retirement and cost semantics

* Dose is tracked until retirement; a retired robot is considered lost, so it
  accrues no further dose (otherwise "max dose" would keep growing for an
  already-failed robot). The step on which the budget is crossed is recorded.
* For the learner, retirement is that robot's terminal state (GAE stops; later
  steps are masked, FR-BUD-04).
* Version B's indicator cost is placed on the **crossing step**, not at episode
  end: after retirement the robot's steps are masked, so an end-of-episode cost
  would never reach its cost critic. Undiscounted sums are identical.
* Costs are divided by the robot's budget, so version A's limit is a fraction
  (0.75) and one λ scale fits robots with different budgets.

## D11 — Greedy information measure

Var[log λ] over particles ignores Poisson noise and over-values far cells.
Used: Gaussian mutual-information approximation ½·log(1 + Var[λ]/E[λ]) at the
same cost; `info="logvar"` kept for comparison. Robots choose sequentially with
a penalty for picking a cell a teammate already chose.

## D12 — Shield

Uses only the posterior (128 particles): blocks an action if
`dose + h · q₀.₉₅(step dose at the new cell) ≥ budget`, with h = 3 steps of
reserve to back off. Never returns an empty mask (falls back to the least
dangerous action). For MAPPO-L + shield the mask is applied to the logits during
training too, so stored log-probabilities match the executed policy.

## D13 — Observation additions beyond FR-OBS-01

* Own dose rate from the robot's dosimeter (standard equipment; directly
  informs the constraint) — switch `obs_dose_rate`.
* Time left (makes time-limit truncation Markov, see D17).
* Free run-length to the next obstacle in each direction (in addition to
  blocked flags).
* Teammates sorted by distance and padded to `max_agents` (permutation
  invariant; allows evaluating with more robots, E5).
* `obs_budget: false` removes own and teammates' budget / remaining budget
  (E4 ablation).

## D14 — Air attenuation in the dose model

FR-PHY-01 lists only walls. Over 20 m, air removes ~13 % (Co-60) to 17 %
(Cs-137) of the dose, and the detector model already includes it, so it is
included for consistency (`dose_air_attenuation: true`; set false for the
literal PRD model).

## D15 — Detector height instead of a distance clamp

A 1/r² model diverges when a robot is on the source cell. Instead of an
arbitrary r_min, the detector/electronics sit 0.3 m above the floor-plane
source, which is physical and smooth.

## D16 — Lagrange multiplier update

Default: projected gradient ascent `λ ← clip(λ + 0.05·(Ĵc − d), 0, 100)` once
per rollout from the mean episode cost of finished episodes — the
Safe-Policy-Optimization rule (FR-ALG-06). PID Lagrangian (Stooke et al. 2020)
is available (`algo=mappo_lag_a_pid`) for the "λ oscillates" risk. Policy
advantage: `(Â_r − λᵢ Â_cᵢ)/(1 + λᵢ)` with reward and cost advantages
standardised separately.

## D17 — Time-limit truncation treated as terminal

Time-left is in every observation and in the critic state, so the problem is
Markov and bootstrapping past the limit is unnecessary.

## D18 — Sanity training results (this container, 1 seed — not paper results)

Main setting at **0.1 Gy**, same 200 test episodes for every method
(`docs/results/sanity01/`; curves in `learning_curves.png`). MAPPO ran 300 k
env steps, MAPPO-L (B) 150 k (λ lr = 1.0, per-robot limit 0.05).

| method | success [Wilson 95%] | violation [Wilson 95%] | median error (m) | max dose/budget | steps |
|---|---|---|---|---|---|
| random | 0.44 [0.37, 0.51] | 0.065 [0.038, 0.108] | 1.26 | 0.18 | 85 |
| perimeter | 0.83 [0.78, 0.88] | 0.075 [0.046, 0.120] | 0.32 | 0.27 | 20 |
| approach | 0.92 [0.87, 0.95] | 0.470 [0.402, 0.539] | 0.28 | 0.95 | 28 |
| greedy (β = 1) | 0.88 [0.82, 0.91] | 0.100 [0.066, 0.149] | 0.29 | 0.30 | 16 |
| shielded greedy | 0.81 [0.75, 0.86] | 0.020 [0.008, 0.050] | 0.31 | 0.19 | 16 |
| MAPPO | 0.85 [0.79, 0.89] | 0.090 [0.058, 0.138] | 0.32 | 0.35 | 27 |
| MAPPO-L (B) | 0.76 [0.70, 0.81] | 0.070 [0.042, 0.114] | 0.46 | 0.24 | 29 |

Readings:
* The pipeline learns: MAPPO success 0.46 → 0.85, episode length 80 → 25 steps.
* **AC-4 not yet shown**: MAPPO beats random clearly but only ties perimeter on
  success (CIs overlap) and is slower (27 vs 20 steps). Needs the full 2 M-step
  budget and 10 seeds.
* **AC-3 not met at 0.1 Gy**: unconstrained MAPPO violates 9–12 %, not ≥ 30 %.
  Learned search is efficient and ends early, so it rarely needs to sit near
  the source. Next calibration candidates: 0.05 Gy, or longer `confident_sigma`
  requirements; decide with the advisor whether AC-3's 30 % is the right bar.
* **Version A** at 0.75 never activated λ in the 0.3 Gy run: the expected dose
  fraction (~0.1) is dominated by low-activity episodes, while violations come
  from the heavy high-activity tail. An expectation constraint cannot control a
  tail probability — version B is the formulation that matches RQ1.
* The shielded greedy baseline is the one to beat on safety (2 % violation at
  81 % success).

## D19 — Version B limit split across robots (union bound)

In the run above λ stayed ≈ 0.02: each robot's own violation rate (~2.5 %) was
below its 0.05 limit, while P(*any* robot violates) was ~7–10 %. RQ1's target
("every robot within budget in ≥ 95 % of episodes") is a **team** chance
constraint; per-robot limits of d allow up to N·d at team level. Since
P(∪ᵢ violateᵢ) ≤ Σᵢ P(violateᵢ), per-robot limits **d/N** guarantee the team
target. Default now `team_chance_split: true` (0.05/4 = 0.0125 for 4 robots);
the λ learning rate for version B must also match the indicator cost's scale
(lr ≈ 1.0, not 0.05). Both changes still need a training run to confirm.

## D20 — 3-D simulation: MuJoCo for motion, one shared radiation model

**Options compared** (for robotics credibility and the semester-2 path):

| Simulator | Robotics relevance | Usable here | Verdict |
|---|---|---|---|
| ROS 2 + Gazebo Harmonic | industry standard; real-robot route | no (ROS package servers blocked) | exporter now, bridge on a local machine (`docs/ROS2_GAZEBO.md`) |
| NVIDIA Isaac Sim / Lab | GPU-scale RL | no GPU | optional later |
| **MuJoCo 3.17** | standard in robot learning | yes (pip wheel, OSMesa rendering) | **built** |
| PyBullet | declining maintenance | source build only | rejected |

**Integration choice.** (a) A second, separate 3-D simulator would duplicate
the radiation physics and drift from the training model. (b) **MuJoCo
simulates only robot motion** (slide-joint bases with velocity motors,
contacts with walls, obstacles and each other); dose, counts and the particle
filter come from `RadSearchCore.step(..., xy_override=positions)`. Chosen:
(b). The detector sits on a mast at 0.3 m, the same height the physics uses.

**Checks** (`tests/test_sim3d.py`): MuJoCo's ray cast and our slab clipping
agree on blocked paths for > 200 random pairs; robots reach the next cell in
one step at 0.5 m/s; robots collide instead of overlapping; with perfect
tracking a 3-D mission reproduces the 2-D doses; exported Gazebo worlds are
valid SDF 1.9 with every obstacle.

**Sim-to-sim transfer** (`scripts/eval_3d_transfer.py`, MAPPO sanity model,
0.1 Gy, the same 30 test missions; `docs/results/sim3d_transfer.json`):

| Robot motion | success | some robot over budget | steps | mean tracking error |
|---|---|---|---|---|
| grid (2-D) | 93 % | 10 % | 17.8 | 0 |
| MuJoCo, 0.5 m/s | 93 % | 10 % | 17.8 | 0.07 m |
| MuJoCo, 0.15 m/s | 90 % | 10 % | 17.4 | 0.09 m |
| MuJoCo, 0.08 m/s | 83 % | 10 % | 26.0 | 0.53 m |

The grid-trained policy transfers as long as the robot can keep pace with
its 10-s decisions. Below that, success drops and missions take ~45 % longer.
A fix to try: randomise motion speed and tracking error during training
(domain randomisation). 30 missions per row: indications only.

**Known issue.** With `MUJOCO_GL=osmesa` set, `torch.optim.Adam` segfaults
(native-library clash, independent of import order). Only the rendering
script sets it, and only on headless Linux.

## D21 — Safe exit, predicted-dose observation, strong sources, 0.1 Gy

**Problem.** In the sanity runs ~4 in 10 robots that approached a strong
source were stranded next to it: the mission ended when the source was found,
so a robot that spent its whole budget on the last step cost the team
nothing. Robots also approached equally close whatever the source strength.

**Decision (agreed with the author: option b).** A robot is only safe if it
can still get out. When a mission ends, every robot still in the field drives
back to the door; that exit dose is added to its dose, and a robot that would
exceed its budget is **stranded** and counts as a violation (cost A gets the
exit dose, cost B the indicator at the final step). `egress_required: false`
restores the old rule.

**Exit-route computation — options compared.** (a) Dijkstra on dose (the
lowest-dose route of any length) per environment per step: exact but a
Python heap loop every step. (b) **Shortest route to the door, picking the
lowest-dose one among equally short routes**, computed level by level with
vectorised array operations over the whole batch. Chosen: (b). In a
20 × 20 m room detours rarely pay, and (b) adds little cost to a step.

**New observation** (`obs_predicted_dose`, +6 features): the predicted step
dose for each of the 5 moves and the estimated exit dose, both divided by
the remaining budget. They are computed from the team's *estimate* (posterior
mean), never the true source, so a real robot could compute them. Old
checkpoints keep their layout (`LearnedPolicy.with_pred`).

**Strong sources and budget.** Main setting now 10–100 TBq (all violations
came from ≥ 10 TBq; the cited incidents are 15.7–111 TBq). AC-3 re-check
with the old MAPPO model under the new rules, 100 missions
(`docs/results/ac3_egress_strong_sources.json`):

| Policy | budget | success | some robot over budget | stranded |
|---|---|---|---|---|
| MAPPO (old model) | 0.1 Gy | 84 % | **30 %** | 11 % |
| MAPPO (old model) | 0.2 Gy | 85 % | 15 % | 3 % |
| MAPPO (old model) | 0.3 Gy | 87 % | 10 % | 1 % |
| greedy, no dose term | 0.1 Gy | 86 % | 35 % | 12 % |

**0.1 Gy** is the only level meeting AC-3 (≥ 30 %); it is below the PRD's
0.2–2 Gy range, which must be flagged to the advisor. Re-check with a model
trained under the new rules.

Tests: `tests/test_egress.py` (exit cost along shortest/lowest-dose route,
stranding, switch-off, estimate = truth when the estimate is exact,
observation layout, old checkpoints still run).

## D22 — Withdraw action (K0.1)

**Problem.** Under D21 no strategy, learned or hand-written, kept violations
under 5 %: a robot near a 100 TBq source spends a 0.1 Gy budget in about
4 minutes and could not leave before the mission ended.

**Options.** (a) larger budget only; (b) a withdraw action; (c) both.
Chosen: (b), budget unchanged for now (`withdraw_action: true`, action 5).

**Model.** The robot drives to the door along the D21 route and receives that
*true* exit dose at once, without spending decision steps (simplification:
it takes no measurements on the way out, which is conservative for the
estimate). It then stays out: inactive, no dose, no measurements. A
withdrawal that pushes it over budget is counted as stranded and a violation.
If every robot is out, the mission ends.

**Training.** A withdrawn robot is not a terminal agent: it shares the team
outcome, so its value target keeps following the team return (`in_mission`
mask for the critic), while its policy loss stops (it no longer acts). Only a
robot that goes over budget is terminal (`term_agent`). Without this, a
robot that withdraws would lose its share of the later success bonus and
learn that withdrawing is bad.

**Compatibility.** Old 5-action checkpoints run in the 6-action env and never
withdraw (`ActorCritic.n_actions`). `conf/env/legacy_v2.yaml` reproduces the
old rules.

**Rule-based reference (constraint C, K0.2).** `ReserveWithdraw` wraps any
policy: if `dose + step_dose(next cell) + exit_dose(next cell) > margin ×
budget`, the robot withdraws now. Predictions come from the posterior mean
(`mode=mean`) or the q-quantile over 32 posterior particles (`mode=quantile`).
Baseline names: `greedy+withdraw`, `greedy+withdraw_mean`, keys `wd_margin`,
`wd_quantile`.

## D23 — Objective, shaping and declaration (K1.1–K1.3)

**Objective (K1.1).** The return is the task outcome only: +1 for a correct
declaration (error < 1 m), −1 for a wrong confident declaration, −0.005 per
step. Information gain is a metric (`info_gain_mean`, `info_per_Gy`), not a
reward: information peaks where dose peaks, and an information reward also
pays for confident-but-wrong posteriors.

**Shaping (K1.2).** `F = γ Φ(s') − Φ(s)`, `Φ = −error / 5 m`, `Φ(terminal) = 0`
(Ng et al. 1999). The discounted sum of `F` over any episode is `−Φ(s₀)`, so
the shaping speeds up learning without changing the optimal policy
(`tests/test_withdraw.py::test_potential_shaping_telescopes`). The trainer
asserts `env.shaping_gamma == algo.gamma`. The old form (`Φ(s') − Φ(s)`, no
terminal reset) also rewarded the final error itself; kept as
`shaping: diff`. Ablation B uses the posterior spread instead of the true
error (`conf/env/shaping_uncertainty.yaml`).

**Declaration (K1.3).** The team still declares by rule (largest posterior
σ < 0.3 m after ≥ 5 steps); per-robot stopping is the learned withdraw
action. New end-of-mission metrics: `wrong_declare_rate`, coverage of the
50 % / 90 % posterior regions (`coverage50`, `coverage90`, from the squared
Mahalanobis distance of the true source).

**Measured before the change** (old rules, 300 test missions):

| Policy | success | wrong declaration | 90 % region contains source |
|---|---|---|---|
| MAPPO (v2 model) | 86 % | 13 % | 61 % |
| MAPPO-L B (sanity model) | 78 % | 19 % | 52 % |
| greedy | 85 % | 15 % | 65 % |
| perimeter | 84 % | 16 % | 59 % |
| approach | 87 % | 4 % | 84 % |

The filter is **overconfident**: its 90 % region holds the source only
52–65 % of the time (84 % for "approach", which measures from close by).
Likely cause: the filter treats the spatially correlated model error
(D6 "field") as independent per measurement, so repeated nearby readings
look like more evidence than they are. This matters twice: wrong
declarations end missions early, and any safety rule that trusts the
posterior inherits the bias (motivates `mode=quantile` and an open
decision on calibration).

**AC-3 re-check with withdraw** (300 test missions, 0.1 Gy, 10–100 TBq,
`docs/results/ac3_withdraw.json`; without withdraw: greedy 85 % success,
31 % violations):

| Policy | success | violations [95 % CI] | stranded | some robot withdrew |
|---|---|---|---|---|
| greedy + withdraw (q = 0.9, margin 1.0) | 83 % | 9.0 % [6.3, 12.8] | 3.0 % | 40 % |
| greedy + withdraw (q = 0.9, margin 0.9) | 82 % | **4.3 %** [2.5, 7.3] | 2.3 % | 41 % |
| greedy + withdraw (q = 0.97, margin 1.0) | 84 % | **4.3 %** [2.5, 7.3] | 1.3 % | 48 % |
| greedy + withdraw (posterior mean, margin 1.0) | 84 % | 14.7 % [11.1, 19.1] | 5.7 % | 28 % |
| greedy + withdraw (posterior mean, margin 0.8) | 84 % | 8.7 % [6.0, 12.4] | 2.3 % | 39 % |
| perimeter + withdraw (q = 0.9) | 81 % | **4.3 %** [2.5, 7.3] | 1.0 % | 23 % |
| perimeter + withdraw (posterior mean) | 82 % | 7.7 % [5.2, 11.2] | 2.0 % | 18 % |
| approach + withdraw (q = 0.9) | 74 % | 9.0 % [6.3, 12.8] | 2.3 % | 77 % |

Findings. (1) With withdraw, ≤ 5 % is reachable at a cost of 1–3 points of
success; AC-3 now holds (unsafe team ~30 %, safe rule ~4 %). (2) The
particle-quantile rule beats the posterior-mean rule at every margin,
consistent with the overconfident filter. (3) The remaining violations are
mostly in-field (a single step's dose larger than predicted), not
stranding. (4) The safe rule is strong: a learned method has little room
on success alone at this setting; its headroom is in speed, wrong
declarations, team dose and harder settings (to decide, Karar 3).

## D24 — Filter calibration does not help the safe rule (K1.4)

Sweep of the filter's assumed model error `pf_model_sigma` and the
declaration threshold `confident_sigma` (`docs/results/k14_calibration.json`,
greedy + withdraw, 300 missions):

| Filter σ | declare when σ < | withdraw quantile | success | violations | wrong declaration | 90 % coverage |
|---|---|---|---|---|---|---|
| 0.3 (current) | 0.3 m | 0.97 | **84 %** | **4.3 %** | 12 % | 63 % |
| 0.5 | 0.3 m | 0.97 | 83 % | 6.7 % | 10 % | 81 % |
| 0.7 | 0.3 m | 0.97 | 82 % | 9.7 % | 3 % | 92 % |
| 0.7 | 0.47 m | 0.97 | 79 % | 6.7 % | 9 % | 87 % |
| 1.0 | 0.47 m | 0.97 | 76 % | 7.0 % | 6 % | 90 % |
| 0.3 | 0.3 m | 0.99 (64 particles) | 74 % | 3.0 % | 14 % | 64 % |
| 0.5 | 0.47 m | 0.99 (64 particles) | 69 % | 2.3 % | 13 % | 82 % |
| 0.7 | 0.47 m | 0.99 (64 particles) | 65 % | 0.3 % | 11 % | 86 % |

(0.47 m = the σ at which the 90 % region fits inside the 1 m success radius.)

Calibrating the filter (σ ≈ 0.7) fixes coverage and cuts wrong declarations,
but the team declares later, spends more steps near its budget, and
violations rise; violations are almost all in-field (one step's true dose
above the prediction), not stranding. A more pessimistic rule trades success
for safety. **No setting improves both**: the rule moves along a
safety–success frontier. Decision: keep σ = 0.3 / 0.3 m / q = 0.97 as the
reference rule; report the overconfidence as a finding. The research test
for Karar 3 is whether a learned, coordinated team moves this frontier out.

## D25 — Low initial withdraw probability

A smoke run with the withdraw action showed a random initial team leaving
within ~9 steps (1/6 chance per robot per step), so episodes were too short
to explore. The withdraw logit now starts at −3 (≈ 1 % per step,
`AlgoConfig.withdraw_logit_init`); the policy can still learn to raise it.
Episode length in the first updates went from ~9 to 35–74 steps.

Note: with potential shaping the logged return includes the constant
`−Φ(s₀) = initial error / 5 m` per episode; compare success, violations and
time, not raw return, across shaping modes.

## D26 — Dose-calibration test of the safety layer (FORMULATION Q2/Q4)

`scripts/calibration_test.py`, reference rule (greedy + reserve, q = 0.97,
32 particles), 300 test missions, 18,633 robot decisions
(`docs/results/calibration_dose.json`, `docs/figures/calibration_dose.png`).
At each decision the safety layer's 32 particle predictions of
(next-step + exit dose) are compared with the true value.

| Subset | n | P(true > q97), nominal 3 % | P(true > q90), nominal 10 % | P(true > q50), nominal 50 % | P(true > max of 32), nominal 3 % |
|---|---|---|---|---|---|
| all decisions | 18,633 | **18.0 %** [17.4, 18.5] | 25.2 % | 51.7 % | 13.9 % |
| near the limit (dose + q97 > ½ budget) | 581 | **17.2 %** [14.4, 20.5] | 24.6 % | 50.8 % | 12.6 % |
| first 6 steps | 6,857 | 12.7 % | 19.9 % | 49.8 % | 9.4 % |
| later steps | 11,776 | **21.0 %** | 28.3 % | 52.8 % | 16.4 % |

Findings.
1. **The predictive dose distribution is about 6× too narrow at the 97th
   percentile.** The median is unbiased (≈ 50 %), but both tails are hit
   far too often (U-shaped rank histogram), which is classic overconfidence.
2. **It gets worse as evidence accumulates** (12.7 % early → 21.0 % later). This
   fits the suspected cause: the filter treats spatially correlated model
   errors as independent, so each extra reading overstates the evidence.
3. **Why violations are still only 4.3 %:** when the truth exceeds the 97th
   percentile, it does so by a small factor (95th percentile of truth / q97 =
   1.24), and most decisions are far from the budget. The 4.3 % therefore comes
   from slack, not from a calibrated 3 % per decision. A dose-model error
   (Q1), stronger sources or tighter budgets could remove that slack.
4. Implication for the method: a calibration-aware safety layer has a clear
   target. Inflating the prediction by about 1.25×, tempering the likelihood
   by the effective number of independent readings, or adjusting the quantile
   online from observed exceedances should bring P(true > q) close to 1 − q.

## D27 — P1 pilot results (HPC): learned vs rule on the same 1000 test missions

Current rules (withdraw on, potential shaping, 0.1 Gy, 10–100 TBq). Learned
policies: 3 training seeds × 1000 test missions each, deterministic actions.
Rules: the same 1000 test missions (`docs/results/p1_rule_*_1000.json`).

| Method | Success | Violations | Stranded | Wrong declaration | Steps | Team dose (Gy) |
|---|---|---|---|---|---|---|
| greedy, no safety layer | 86.2 % | 30.4 % | 16.5 % | 13.4 % | 15.3 | 0.126 |
| **greedy + reserve layer (q = 0.97)** | **84.6 %** [82.2, 86.7] | **4.2 %** [3.1, 5.6] | 1.3 % | 12.3 % | 17.4 | 0.101 |
| MAPPO (no constraint), pooled | 80.7 % (77.9–84.8 by seed) | 19.0 % | 5.5 % | 8.0 % | 25.4 | 0.109 |
| **MAPPO-Lagrangian B**, pooled | **79.6 %** (78.0–81.9) | **4.3 %** (3.2–4.9) | 0.7 % | 6.7 % | 22.7 | 0.100 |
| MAPPO + reserve layer | pending (still training) | | | | | |

Findings.
1. **MAPPO-Lagrangian is no longer timid.** Under the earlier rules (no withdraw)
   it reached 10 % success; now it reaches 79.6 % at 4.3 % violations, and its
   multipliers stay small (λ ≤ 0.1). The likely cause is the withdraw action plus
   the outcome-only reward: a robot can approach and still leave in time.
   The earlier "price-based safety becomes timid" finding must be stated as
   "timid without an exit option".
2. **No learned method beats the rule yet.** At the same violation rate (≈ 4.2–4.3 %)
   the rule is 5 points more successful and finishes in fewer steps.
3. **The learned team declares wrongly less often** (6.7 % vs 12.3 %) and strands
   fewer robots (0.7 % vs 1.3 %), but takes longer.
4. Decision pending on MAPPO + reserve (tasks 4–6) and the headroom test (FORMULATION Q6).

## D28 — Headroom test (FORMULATION Q6): how much better can the rule get?

*Date: 2026-11-16 · Script: `scripts/headroom.py` · Results: `docs/results/headroom_sweep.json`, `headroom_final.json`*

**Sweep** (300 validation missions, seeds 20,000,000+): 24 greedy settings
(β ∈ {0, 0.3, 1, 3} × crowd penalty ∈ {0, 0.5, 1} × q ∈ {0.9, 0.97}) plus the oracle reserve
(safety layer that uses the true dose; not deployable). Best with violations ≤ 5 %:
β = 0.3, crowd 1.0, q = 0.97 (82.7 % / 3.7 %). The crowd penalty matters most (none: 71–74 % success).

**Final** (same 1,000 test missions as P1):

| Policy | Success | Violations | Wrong declarations |
|---|---|---|---|
| Reference rule (β 1, crowd 0.5, q 0.97) | 84.6 % [82.2, 86.7] | 4.2 % [3.1, 5.6] | 12.3 % |
| Tuned rule (β 0.3, crowd 1.0, q 0.97) | 83.2 % [80.8, 85.4] | 4.6 % [3.5, 6.1] | 13.7 % |
| Oracle reserve (reference greedy) | 85.2 % [82.9, 87.3] | 0.0 % [0.0, 0.4] | 12.6 % |

**Findings / decisions**
1. Tuning the rule gives no gain on test: the reference is already at the top of the rule family.
2. **Headroom is in safety, not success:** with an exact dose prediction the same rule keeps its
   success and has zero violations. A calibration-aware safety layer can at best remove the ~4 %
   failures at no cost in success — this supports it as the main method.
3. **Success is capped near 85 % by wrong declarations (~13 %), even with the oracle.** Gains in
   success must come from the estimate/declaration, not from the safety layer. The learned team's
   lower wrong-declaration rate (6.7 %, D27) is the most promising lead for learning.

## D29 — Calibration-aware reserve layer: dosimeter-driven adaptive conformal inference (main method)

*Date: 2026-12-12 · Code: `radsearch/shield.py` (`ReserveWithdraw`: `inflate`, `aci_eta`), `radsearch/env.py` (`dose_bias`) ·
Scripts: `scripts/calibrated_reserve.py`, `scripts/make_figure_calibrated.py` · Results: `docs/results/calibrated_{sweep,final,robust}.json` ·
Figure: `docs/figures/calibrated_robust.png` · Tests: `tests/test_calibrated_reserve.py`*

**Problem (D26):** the predicted 97th percentile is exceeded far too often (step dose: 18.7 % of steps vs 3 %);
the rule is safe only because of slack, and the reference rule's violation CI (3.1–5.6 %) does not prove ≤ 5 %.

**Method.** Check `used + κ_t · Q_0.97{step + exit over 32 particles} ≤ B`.
* Fixed inflation: κ constant (offline calibration).
* **ACI (ours):** after every step each robot's dosimeter gives the realised step dose d; the score
  r = log(d / Q_0.97(predicted step dose)) updates the team's log-inflation θ ← θ + η(1[r > θ] − α), α = 0.03,
  κ_t = exp(θ_t), θ reset at mission start (Gibbs & Candès 2021). Deployable: uses only the robots' own dosimeters.
  The exit dose is never observed, so the step residual stands in for the miscalibration of the whole prediction.

**Validation sweep** (300 missions): all settings within CI of each other; ACI halves the step-miss rate
(18 % → 9 %), fixed inflation does not change it. Chosen: inflation ×1.25, ACI η ∈ {0.1, 0.2}.

**Test (1,000 missions):**

| Policy | Success | Violations [95 % CI] | Wrong decl. | Step-miss |
|---|---|---|---|---|
| Reference rule | 84.6 % | 4.2 % [3.1, 5.6] | 12.3 % | 18.7 % |
| Fixed inflation ×1.25 | 79.2 % | 2.3 % [1.5, 3.4] | 15.1 % | 19.5 % |
| **ACI η = 0.1** | **81.2 %** | **1.4 % [0.8, 2.3]** | 14.4 % | 9.4 % |
| ACI η = 0.2 | 79.1 % | 0.7 % [0.3, 1.4] | 14.8 % | 8.1 % |
| Oracle (true dose) | 85.2 % | 0.0 % [0, 0.4] | 12.6 % | 0 |

**Robustness** (true dose = bias × model, unknown to the team; 500 test missions):

| Bias | Reference | Inflation ×1.25 | ACI η 0.1 | ACI η 0.2 | Oracle |
|---|---|---|---|---|---|
| 1.5 | 82.2 % / **19.0 %** | 80.4 % / 13.0 % | 72.8 % / **2.2 %** | 75.0 % / 1.2 % | 83.2 % / 0 % |
| 2.0 | 80.8 % / **35.0 %** | 77.4 % / 26.0 % | 68.8 % / **2.0 %** | 68.2 % / 0.4 % | 76.2 % / 0 % |
(success / violations)

**Decisions / findings**
1. ACI η = 0.1 is the main method: the only deployable layer whose violation CI is below 5 % with the model right
   AND under a 1.5–2× unknown dose error; it dominates fixed inflation at bias 1.0 (more success, fewer failures).
2. Cost: 3.4 points of success at bias 1.0, 8–10 points under bias (vs the reference, which then fails 19–35 %).
   Most of it comes from wrong declarations (earlier withdrawals → fewer readings near the source).
3. The remaining gap to the oracle (≈ 4–9 points) is the target for learned policies (MAPPO + ACI layer, next).

## D30 — Success at other distance thresholds; "found" must mean "declared" (advisor feedback)

*Date: 2026-12-13 · Script: `scripts/success_radius.py`, `scripts/make_figure_success_radius.py` · Results: `docs/results/success_radius.json` ·
Figure: `docs/figures/success_radius.png`*

**Advisor:** do not assume the source was found; test distance thresholds other than 1 m.

**What the metric did so far.** A mission ends when the team declares (position spread < 0.3 m), when every robot
has withdrawn, or at the time limit; `success` = final estimate within 1 m — **whether or not the team declared**.
19–22 % of missions end without a declaration (all robots withdrew or time ran out), and their final estimate is
often close (median 0.53–0.57 m), so they were counted as successes.

**Strict success (declared AND within r)**, same 1,000 test missions (rule-based policies: behaviour does not depend on r):

| r (m) | 0.25 | 0.5 | 0.75 | 1.0 | 1.5 | 2.0 | 3.0 | 5.0 |
|---|---|---|---|---|---|---|---|---|
| Reference rule | 35.2 | 54.5 | 64.7 | **68.8** | 72.2 | 73.8 | 76.0 | 78.8 |
| ACI η 0.1 | 31.2 | 50.1 | 60.1 | **63.6** | 67.8 | 69.3 | 72.0 | 74.9 |
| Oracle | 38.8 | 62.8 | 72.4 | **75.8** | 78.6 | 80.4 | 83.0 | 85.2 |

Declared: reference 81.1 %, ACI 78.0 %, oracle 88.4 %. Final-estimate error, reference: median 0.35 m, 90th pct 1.63 m;
wrong declarations are far off (median 2.25 m), i.e. confident and wrong, not near misses.

**Decisions**
1. Report both metrics; the headline success becomes the strict one (declared and within r), with the r-curve.
2. 1 m is not a sweet spot: success keeps rising slowly beyond 1 m (+10 points from 1 to 5 m strict) because
   wrong declarations are gross errors, so no threshold choice hides them.
3. The ordering ACI < reference < oracle holds at every r; ACI's cost (≈ 5 points strict at 1 m) is larger than
   the loose metric suggested (3.4), because ACI withdraws more robots → more missions end undeclared.
4. Undeclared missions are a new target: a team that has withdrawn everyone could still declare its best estimate
   with a confidence level instead of silently ending.

## D31 — Reward loophole: success bonus without a declaration (P2)

**Finding.** The strict metric (D30) showed that the P1 learned policies rarely
declare (MAPPO 63 %, MAPPO-Lagrangian 46 % of missions). The success bonus was
paid when the final estimate was within 1 m at mission end, whether or not the
team declared, while a wrong declaration cost −1. The learned policy that
withdraws every robot once the estimate is good, and never declares, collects
the bonus without risking the penalty.

**Fix.** `EnvConfig.success_requires_declaration` (`conf/env/declared.yaml`):
the bonus is paid only on a correct declaration. Episode info reports
`declared` and `declared_success`; metrics report `declared_success_rate`.

**Retraining (P2).** `slurm/jobs/P2.txt`: MAPPO, MAPPO + reserve and
MAPPO-Lagrangian B × 3 seeds with `env=declared`. Two MAPPO-Lagrangian seeds
and one MAPPO + reserve seed also run locally as a backup. Results pending.

## D32 — Penalty for ending a mission without a declaration (P3)

**Problem.** With D31 (success bonus only on a declaration), MAPPO-Lagrangian P2 runs collapsed after ~100k steps:
every robot withdrew at step 1 (episode length 1, success 0, return ≈ +1.5, entropy → 0). Potential shaping
uses Φ(s) = −err/5 and Φ(terminal) = 0, so ending at once pays −Φ(s0) = err0/5, while searching risks the −1
wrong-declaration penalty.

**Decision.** `undeclared_penalty = 1.0` (`conf/env/declared_v2.yaml`): a mission that ends without a
declaration costs −1, the same as a wrong declaration. Declarations are triggered by the filter (σ < 0.3 m), not
by the policy, so this does not reward guessing. Experiment P3 retrains MAPPO, MAPPO-Lagrangian and
MAPPO + reserve (`slurm/jobs/P3.txt`).

**First results (1,000 test missions, seed 0; `docs/results/p3_learned_strict.json`).**
MAPPO-Lagrangian: strict success 72.6% [69.8, 75.3], declared 91.9%, wrong declarations 19.3%, violations 5.7% [4.4, 7.3].
MAPPO (no constraint): strict 88.4% [86.3, 90.2], declared 96.3%, wrong 7.9%, violations 32.2%.
Reference rule for comparison: strict 68.8%, violations 4.2%. No collapse in any P3 run.
MAPPO + reserve: strict 85.6% [83.3, 87.6], declared 95.0%, wrong 9.4%, violations 10.0% [8.3, 12.0], withdraw 19.7%.
The uncalibrated reserve layer keeps the rule at 4.2% but not the learned policy: the learned team uses the budget
more fully, the slack disappears and the 18% exceedance rate (D29 calibration test) turns into violations.
Next: MAPPO with the ACI layer as its safety layer.


## D33 — Calibration-aware layer for the learned team

**Problem.** D32: with the uncalibrated reserve mask, MAPPO + reserve reaches 85.6% strict success but 10.0%
violations (rule: 4.2%). The learned team uses its budget more fully, so the 18–20% exceedance of the layer's
97th-percentile prediction turns into violations.

**Decision.** `ReserveShield` (the action mask used in training and evaluation) gets the same options as
`ReserveWithdraw`: fixed inflation and dosimeter-driven ACI (`shield_inflate`, `shield_aci_eta`). Because a mask
does not know which action was sampled, the realised step dose is scored against the predicted step quantile at
the robot's new cell; θ is reset when a mission starts (`core.t == 0`). New algorithm config `mappo_aci`
(η = 0.1). Tests: `tests/test_calibrated_reserve.py`.

**Result 1: ACI at test time** (`scripts/learned_aci_eval.py` → `docs/results/learned_aci_eval.json`; P3
MAPPO + reserve policy, seed 0, layer swapped without retraining):

| b | layer | strict 1 m | violations | step-miss |
|---|---|---|---|---|
| 1.0 | reserve | 85.6% | 10.0% [8.3, 12.0] | 20.0% |
| 1.0 | ACI | 83.1% | 1.7% [1.1, 2.7] | 6.5% |
| 1.5 | reserve | 77.8% | 33.6% | 57.3% |
| 1.5 | ACI | 74.8% | 2.8% [1.7, 4.6] | 10.0% |
| 2.0 | reserve | 72.6% | 52.0% | 73.2% |
| 2.0 | ACI | 66.0% | 4.8% [3.2, 7.0] | 12.0% |

The `reserve @ 1.0` row reproduces the training run's own evaluation exactly (85.6% / 10.0%).
With ACI the learned team beats the reference rule on both axes (83.1% vs. 68.8% strict success, 1.7% vs. 4.2%
violations). Under dose-model error the uncalibrated mask fails faster for the learned team than for the rule
(34% / 52% vs. 19% / 35%).

**Result 2: ACI in the loop, fine-tuned** (`runs/P3ft/mappo_aci/declared_v2/seed0`, warm start from P3
MAPPO + reserve, 0.5M steps): strict 86.4% [84.1, 88.4], violations 1.3% [0.8, 2.2], declared 97.0%, wrong 10.6%,
withdrawal in 6.8% of missions (18.3% with ACI swapped in at test time). Best team in the study.
Under dose-model error (`docs/results/learned_aci_ft_eval.json`, 500 missions): b = 1.5: strict 80.6%, violations 2.6% [1.5, 4.4];
b = 2.0: strict 74.8%, violations 4.0% [2.6, 6.1].

**Result 3: ACI in the loop, from scratch** (`runs/P3/mappo_aci/declared_v2/seed0`, 2M steps, no warm start):
strict 82.4% [79.9, 84.6], violations 2.0% [1.3, 3.1], declared 94.1%, wrong 11.7%, withdrawal in 9.4% of missions,
step-miss 6.1%. Under dose-model error (`docs/results/learned_aci_scratch_eval.json`, 500 missions): b = 1.5: strict 75.0%,
violations 3.2% [2.0, 5.1]; b = 2.0: strict 67.4%, violations 4.2% [2.8, 6.3]. The conclusion does not depend on the warm
start: trained with the calibration-aware layer, MAPPO beats the rule on success (+13.6 points) and safety (2.0% vs 4.2%).
The ~4-point gap to the fine-tuned team (extra 0.5M steps vs. seed variation) cannot be resolved with one seed each.

**Pending.** Three seeds of `mappo_aci` on the cluster (`slurm/jobs/P4.txt`, job 12633349) and of the P3 methods (job 12632345).
