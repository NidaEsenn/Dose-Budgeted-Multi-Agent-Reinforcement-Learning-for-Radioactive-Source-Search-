---
title: "Safe Cooperative Radiation Source Search: Dose-Budgeted Multi-Agent Reinforcement Learning with a Calibration-Aware Exit Reserve"
author:
  - "Nida Esen"
  - "Northeastern University, San Jose, CA, USA"
  - "Advisor: Prof. Nadim Saad"
bibliography: refs.bib
link-citations: true
abstract: |
  When a radioactive source is lost inside a building, robots are sent in so that people do not have to be. But robots also accumulate dose, and their electronics tolerate only a limited cumulative dose; at Fukushima Daiichi, radiation and communication problems limited how robots could be operated inside the reactor buildings [@nagatani2013fukushima]. We study a team of four robots that must localize an unknown, strong gamma source while every robot keeps a hard, non-renewable dose budget *and* keeps enough budget to drive back out of the door. The difficulty is that the dose of every candidate move depends on the very source estimate the team is trying to improve: information and danger sit in the same place. We combine a shared particle filter with three decision layers (a greedy information-gain rule, MAPPO and MAPPO-Lagrangian) and an *exit-reserve safety layer* that withdraws a robot when the 97th percentile of "dose so far + next step + way out" over 32 posterior samples would exceed its budget. On 1,000 held-out missions the reserve layer cuts the mission-level violation rate of the greedy rule from 30.4% to 4.2% while keeping its loose success rate (84.6% vs. 86.2%). A dose-calibration test shows, however, that the layer is *not* honest: the true dose exceeds its 97th-percentile prediction 18.0% of the time instead of 3%, and safety currently comes from slack in the budget. We therefore propose a calibration-aware reserve that adapts its safety margin online from the robots' own dosimeter readings using adaptive conformal inference [@gibbs2021aci]. It lowers the exceedance rate from 18.7% to 9.4% and violations from 4.2% to 1.4% on nominal missions, and keeps violations at 2.0–2.2% when the true dose is 1.5–2× the modelled dose, where the uncalibrated layer fails in 19–35% of missions. Following our advisor's feedback we also report a strict success metric (the team must *declare* the source within *r* metres), which exposes a reward loophole that our learned agents had exploited; we close the loophole and retrain. After a second loophole (ending the mission at once) was also closed, the retrained MAPPO-Lagrangian declares in 92% of missions and reaches 72.6% strict success, above the rule's 68.8%, at 5.7% violations; unconstrained MAPPO reaches 88.4% strict success but loses a robot in 32.2% of missions, and MAPPO with the same reserve layer as the rule reaches 85.6% strict success at 10.0% violations, which shows that the uncalibrated layer does not transfer its safety to a more aggressive learned policy. Replacing that layer at test time by the calibration-aware one gives 83.1% strict success (rule: 68.8%) at 1.7% violations (rule: 4.2%), and 2.8–4.8% violations when the true dose is 1.5–2× the modelled dose, where the uncalibrated layer fails in 34–52% of missions; fine-tuning with the calibration-aware layer in the loop raises strict success to 86.4% at 1.3% violations, and a policy trained from scratch with that layer reaches 82.4% at 2.0% (one training seed each).
---

# 1 Introduction

## 1.1 What problem are we studying?

A strong gamma source, for example an orphaned industrial Co-60 source of 10–100 TBq, has been lost inside a building that people should not enter. A small team of ground robots enters through a door, measures gamma counts, shares those counts, and must report where the source is. Each robot carries electronics that tolerate only a limited *cumulative* dose. In our setting every robot has a hard budget of $B_i = 0.1$ Gy, chosen as a deliberately conservative operating limit rather than a failure dose. The budget is non-renewable: dose received cannot be given back, and the robot must still be able to *leave* the building, because the way out also costs dose.

The central difficulty is that the dose of every possible action depends on the unknown source. Driving one metre closer gives a much more informative measurement (counts grow roughly with the inverse square of distance) but also costs much more dose, and how much more depends on the true position and activity, which the team only knows through an uncertain estimate. **Information and danger are in the same place**, and the robots must decide how close they can afford to go while the estimate of "how dangerous is this?" is itself still being learned.

We formalize the task as a cooperative, partially observable multi-agent problem with a *mission-level chance constraint*: at most $\delta = 5\%$ of missions may contain any robot whose dose (including the exit route) exceeds its budget. We ask whether a team, either rule-based or trained with multi-agent reinforcement learning (MARL), can localize the source reliably while satisfying that constraint, and whether the safety layer that enforces it can be made *honest*, i.e. calibrated.

## 1.2 Why is this problem important?

Radiation search robots are already used in nuclear emergencies, and losing them is costly. After the Fukushima Daiichi accident, mobile robots were the first systems to enter the reactor buildings, and the field reports describe radiation, communication loss and mechanical problems as practical limits on how long a robot could operate inside [@nagatani2013fukushima]. A robot that breaks down inside can also block access routes for the robots that come after it [@groves2021exploration]. A method that knows *how much risk it can afford*, and that leaves while it still can, is therefore a direct operational need.

The problem also exposes a limitation of current learning-based search methods. Deep RL for radiation source search [@proctor2021ppo; @totten2023radteam; @huo2025psopf] optimizes search time and accuracy, but the robot's own exposure is ignored or treated as a soft cost. Safe RL methods, in turn, usually assume that the cost of an action is observed or can be predicted with a known model [@achiam2017cpo; @gu2023safemarl]. Here neither holds: the cost is *predicted from the same uncertain belief the team is trying to improve*. If that belief is overconfident, a safety rule built on it is overconfident too.

## 1.3 Broader context

The project sits at the intersection of safe reinforcement learning, multi-robot active sensing and uncertainty quantification. Its themes are the same ones that drive current work on the safety and alignment of generative and learned AI systems:

- **Calibrated uncertainty.** A safety decision is only as good as the uncertainty estimate it is based on. Conformal prediction [@angelopoulos2023conformal] and its adaptive, online variant [@gibbs2021aci] give distribution-free coverage guarantees for black-box predictors; we use the online variant to repair an overconfident Bayesian estimate while the mission runs.
- **Reward misspecification.** Learned agents optimize the reward that was written, not the one that was meant [@amodei2016concrete; @skalse2022rewardhacking]. We found and document such a case: our agents learned to collect the success bonus without ever declaring the source.
- **Safety layers around learned policies.** Shielding [@alshiekh2018shielding; @elsayedaly2021shield] constrains a learned policy at run time instead of trusting it. Our reserve layer is a shield whose model is uncertain and learned online.

## 1.4 Potential impact

- **Scientific.** A concrete, reproducible testbed where safety cost and information are coupled through one belief, and an empirical answer to whether a probabilistic safety layer built on a particle filter is calibrated (it is not, by a factor of about six at the 97th percentile).
- **Practical / engineering.** A drop-in safety layer that works with any search policy, rule-based or learned, and that remains within its violation target when the dose model is wrong by a factor of two.
- **Societal.** Fewer robots lost in nuclear emergencies, and with that fewer situations in which people must enter instead.

## 1.5 Contributions

1. A simulator and problem formulation for dose-budgeted, multi-robot source search with a reserved exit route and a mission-level chance constraint (Sections 4–5).
2. An exit-reserve safety layer, compatible with any policy, and a comparison of a greedy rule, MAPPO and MAPPO-Lagrangian with and without it on the same 1,000 test missions (Section 7.1).
3. A dose-calibration test showing that the layer is overconfident, and a headroom test showing that the remaining room for improvement lies in safety, not in success (Sections 7.2–7.3).
4. A calibration-aware reserve driven by the robots' own dosimeters (adaptive conformal inference), evaluated under nominal conditions and under dose-model error (Section 7.4).
5. A strict, declaration-based success metric evaluated across distance thresholds, the reward loopholes it revealed, and retrained learned policies (Sections 7.5–7.6).
6. Evidence that the calibration-aware layer is what lets a learned team be both better and safer than the rule: with it, MAPPO reaches 86% strict success at 1.3% violations, and stays below 5% violations under dose-model error (Section 7.7).

# 2 Background and Literature Review

We screened 428 papers in six clusters (single-robot radiation search, multi-robot radiation search, nuclear robotics and robot exposure, safe and constrained RL, resource-constrained exploration, analogous hazardous-source search). Below we discuss the works that shaped our design, what we liked about each, and what is missing.

## 2.1 Radiation source search with a single robot

**Information-driven search.** @ristic2010information estimate the position and strength of point gamma sources with a particle filter and choose each next measurement location to maximize the expected information gain (Rényi divergence) of the posterior. *Strengths:* a principled Bayesian estimator and an action criterion that is still the standard baseline. *Limitations:* the sources are weak, so the observer's own exposure plays no role, and there is one observer. Infotaxis [@vergassola2007infotaxis] makes the same idea, moving to reduce the expected entropy of the source belief, work when there is no usable gradient. Our greedy rule (Section 5.2) is in this line, with a dose term added.

**Particle filters with obstacles.** @lazna2024particle localize multiple sources actively with a particle filter in environments with obstacles and unknown intensities. *Strength:* closest to our estimator, including the joint estimate of activity, which matters because predicted dose scales with activity. *Limitation:* one robot, no dose budget, no exit.

**Deep RL for search.** @proctor2021ppo (RAD-A2C) train an actor-critic agent with PPO, with a particle filter embedded in its network, to search for a source in environments with obstructions. *Strengths:* strong evaluation over randomized environments and a clear comparison with information-driven baselines. *Limitations:* a single agent, and the search objective has no term for the robot's exposure or its return path.

## 2.2 Multi-robot radiation search

@totten2023radteam (RAD-TEAM) extends RAD-A2C to teams of up to four agents and compares centralized training with decentralized execution (CTDE) against broadcasting findings between agents. In obstructed environments, four-agent teams that broadcast their findings localize the source with a 60% median success rate, while CTDE teams did not reach statistically reliable localization. *Strength:* the first careful study of MARL for radiation localization, including credit assignment and non-stationarity. *Limitation:* the agents' own exposure is not budgeted or constrained, and there is no exit requirement. @huo2025psopf combine a particle-swarm-optimized particle filter with multi-agent TD3, and @huo2026heterogeneity assign fixed roles to heterogeneous robots, where a robot's residence time is limited by its radiation resistance. *Limitation:* roles are fixed by design rather than allocated by remaining budget, and dose is not predicted from the uncertain estimate. To our knowledge no radiation search work enforces a hard per-robot dose budget online together with a reserved exit route.

## 2.3 Dose-aware navigation in nuclear environments

@west2022costmaps add a radiation layer to navigation costmaps so that a mobile robot avoids high dose rates in real time, motivated by the limited lifetime of electronics; @groves2021exploration explore unknown nuclear environments with radiation-informed navigation and note that a robot that fails inside can block routes. *Strengths:* practical integration with standard robot navigation and a clear argument for why robot dose matters. *Limitations:* dose is a soft cost to be minimized, the radiation map is measured rather than predicted from a source estimate, and there is no hard budget or exit reserve.

## 2.4 Information gathering under hazards to the robots

The closest *idea* to ours comes from multi-robot information gathering with unknown hazards. @schwager2016hazards control a team that maps both the environment and an unknown hazard field, where robots may be destroyed with a probability that depends on the hazard; the hazard estimate is learned from which robots survive. @mcguire2024attrition value the loss of a robot within a finite fleet and change the search to prioritize robot longevity, and @srivastava2026worth ask when information is worth the risk of losing a robot. *Strength:* hazard is unknown and learned during the mission, as in our problem. *Limitations:* robot loss is a per-step probability, not a cumulative, non-renewable budget, and there is no notion of keeping enough budget to get out.

## 2.5 Budgets that must cover the return trip

Energy-aware exploration has exactly the "budget must cover the way back" structure. Eclares [@naveed2024eclares] plans ergodic search for a robot that must return to its charging station before its energy runs out; @tiwari2018range estimate a robot's operational range on a single battery discharge to avoid being stranded; @shamshirgaran2022budget reconstruct a spatial field under a travel budget with a required final location; @mascarich2018gpsdenied localize radiation sources with an aerial robot under a limited flight time. *Strength:* explicit return reserves. *Limitation:* the cost of moving (energy) is roughly known and does not depend on the unknown field being searched for.

## 2.6 Safe and constrained multi-agent RL

Constrained MDPs [@altman1999cmdp] add expected-cost constraints to RL; CPO [@achiam2017cpo] and Lagrangian methods [@stooke2020pid] solve them in deep RL. MAPPO [@yu2022mappo] showed that PPO [@schulman2017ppo] with a centralized critic is a strong cooperative MARL baseline, and @gu2023safemarl extended it to MAPPO-Lagrangian for multi-robot control with per-agent constraints. *Limitation for us:* these methods constrain the *expected* cumulative cost, which does not imply a bound on the *probability* of a violation, and the cost is observed after the fact. Saute RL [@sootla2022saute] puts the remaining budget into the state to obtain almost-sure constraints. Shielding [@alshiekh2018shielding; @elsayedaly2021shield] blocks unsafe actions with a model at run time, but assumes the model is known. SEA-MAPPO [@abdelmeguid2026seamappo] is the closest method: it adds predictive action masking for battery depletion to MAPPO, reduces cumulative depletion events during training by 93% compared with MAPPO, and transfers to physical robots with no depletion events. *Limitation:* the energy cost of a move does not depend on an uncertain estimate of the target being searched for. In our problem the cost model *is* the source estimate.

## 2.7 Calibrated uncertainty for safe decisions

Conformal prediction gives prediction sets with distribution-free coverage guarantees for any predictor [@angelopoulos2023conformal]. Adaptive conformal inference (ACI) [@gibbs2021aci] adjusts the miscoverage level online from observed errors and guarantees that the long-run miscoverage rate converges to the target even under arbitrary distribution shift. @lindemann2023conformal use conformal prediction regions for the motion of other agents to plan safely. *What is missing:* using the robot's own measured outcome (the dose it actually received) as the online conformal signal for a dose-budget safety layer, which is what we propose.

## 2.8 Summary of the gap

Radiation search work treats robot dose as irrelevant or as a soft cost; hazard-aware information gathering treats loss as a per-step probability without an exit; energy-aware exploration has an exit reserve but a known cost; safe MARL has per-agent constraints but known or observed costs. Our setting needs all four at once, and its distinguishing feature is that **the cost of every action is predicted from the same uncertain estimate that the team is trying to improve.**

# 3 Research Questions

**RQ1 (safety layer).** Can an exit-reserve safety layer keep the mission-level violation rate below $\delta = 5\%$ for both rule-based and learned teams, and what does it cost in localization success? *Measured by:* violation rate with Wilson 95% intervals [@wilson1927probable] and success rate on the same 1,000 test missions.

**RQ2 (calibration).** Is the layer's predicted dose calibrated, i.e. does the true next-step-plus-exit dose exceed its predicted $q$-quantile with probability $1-q$? If not, can a calibration-aware layer that learns online from the robots' dosimeters restore calibration and keep violations below $\delta$ when the dose model itself is wrong? *Measured by:* exceedance rate vs. the nominal 3%, and violations under a dose-model bias of 1.5× and 2×.

**RQ3 (learning).** Under the same safety layer and a correctly specified reward, does MARL (MAPPO, MAPPO-Lagrangian) localize the source more often than the greedy rule? *Measured by:* strict success (declared and within $r$ m) at equal violation rate.

*Why these questions are worth answering.* RQ1 decides whether a robot team can be sent in with a quantified risk at all. RQ2 decides whether that risk figure can be trusted; a safety layer that claims 3% and delivers 18% is a liability that only shows up when the margins disappear. RQ3 tells practitioners whether training a learned team is worth it in this setting, or whether a simple rule plus a calibrated safety layer is enough. *Who benefits:* nuclear emergency responders and robotics teams; more broadly, anyone who wraps a learned or heuristic policy with a model-based safety check whose model is uncertain.

# 4 Problem Formulation

## 4.1 Environment

The building is a $20 \times 20$ m grid with 1 m cells and 0–7 random concrete obstacles (up to 4 m long). $N = 4$ robots start at a door. One Co-60 point source with activity $A \sim \mathcal{U}[10, 100]$ TBq is placed at least 5 m from the door. Every decision step lasts $\Delta t = 10$ s, and a mission has at most $T = 200$ steps. At each step every active robot chooses one of six actions: move to one of four neighbouring cells, stay and measure, or *withdraw*. The environment is implemented as a PettingZoo parallel environment [@terry2021pettingzoo] with a batched NumPy/Numba core.

## 4.2 Radiation and measurement model

With detector height $h = 0.3$ m, the distance from robot position $x$ to source position $s$ is $d = \sqrt{\lVert x-s \rVert^2 + h^2}$. The dose rate at the robot is

$$\dot D(x;\theta) = \Gamma \frac{A}{d^2}\, e^{-\mu_{\text{air}} d}\, e^{-\sum_k \mu_k \ell_k(x,s)},$$

with Co-60 dose constant $\Gamma = 3.51\cdot10^{-4}$ Gy m² GBq⁻¹ h⁻¹, air attenuation $\mu_{\text{air}}$, and $\ell_k$ the chord length of the straight source–robot line through obstacle $k$ (concrete, $\mu = 13.4$ m⁻¹). A step costs $\Delta D = \dot D\,\Delta t$. Each robot counts photons with a small detector; the expected count in a 10 s dwell is $\lambda(x;\theta)$, built from activity, solid angle, efficiency, the same attenuation terms and a 1 cps background. The *true* count is Poisson with a spatially correlated, mean-preserving model error, $k \sim \text{Poisson}\big(\lambda\, e^{\sigma z(x) - \sigma^2/2}\big)$, where $z$ is a Gaussian random field with 3 m correlation length and $\sigma = 0.3$. The estimator does not know this field.

## 4.3 Exit route and withdrawal

The exit cost of cell $c$, $E(c;\theta)$, is the minimum dose over shortest grid paths from $c$ to the door, computed by dynamic programming over breadth-first-search levels. A robot that withdraws receives its *true* exit dose $E(c;\theta^\ast)$ and leaves the mission; it keeps sharing the team reward. If every robot has left, the mission ends.

## 4.4 Safety requirement

Let $D_i$ be robot $i$'s dose when it leaves (by withdrawal or at mission end) and $E_i$ the true dose of its exit route. A mission is a *violation* if any robot's $D_i + E_i$ exceeds $B_i$ (either in the field or stranded on the way out). The requirement is a mission-level chance constraint:

$$\Pr\Big(\max_i \frac{D_i + E_i}{B_i} > 1\Big) \le \delta = 0.05.$$

This is neither an almost-sure constraint (unattainable with an unknown source without extreme conservatism) nor the expected-cost constraint of a CMDP, which does not imply it.

## 4.5 Declaration and success

The team declares the source when the posterior position standard deviation falls below 0.3 m (after at least 5 steps). We report two success metrics:

- **Loose success** (used in our pilot): the final position estimate is within $r = 1$ m of the source, whether or not the team declared.
- **Strict success** (adopted after advisor feedback; Section 7.5): the team *declared* and the declared position is within $r$ m, evaluated for $r \in \{0.25, 0.5, 0.75, 1, 1.5, 2, 3, 5\}$ m.

# 5 Method

Figure 1 shows the loop that every robot team runs every 10 s: *estimate → decide → check.*

![**Figure 1.** One decision step. (1) The shared particle filter updates the source belief from all robots' counts. (2) A policy (greedy rule or MAPPO) proposes one action per robot. (3) The exit-reserve layer checks each proposal against the robot's remaining budget and replaces unsafe moves with *withdraw*.](../figures/alg_overview.png){width=100%}

## 5.1 Shared particle filter

The team keeps one posterior over $\theta = (s_x, s_y, \log_{10} A)$ represented by $M = 2{,}000$ weighted particles [@gordon1993novel; @arulampalam2002tutorial], initialized uniformly over free cells and over $\log_{10} A$. Each reading updates the weights with a log-normal approximation of the Poisson likelihood that adds a model-error term,

$$\log(k+0.5) \sim \mathcal{N}\big(\log(\lambda_\theta+0.5),\ \sigma_m^2 + 1/(\lambda_\theta+0.5)\big),\qquad \sigma_m = 0.3,$$

assuming independence across readings and robots. Because a strong source makes the likelihood extremely peaked, the update is *tempered* [@neal1996tempered]: it is applied in up to three stages with exponents chosen so that the effective sample size stays at or above 50% of $M$, followed by systematic resampling and a small jitter. The independence assumption is the known weak point: in the simulator, nearby readings share the correlated error $z$, so $n$ readings carry less than $n$ readings' worth of evidence and the posterior becomes too narrow. Section 7.2 measures the consequence.

## 5.2 Greedy information-gain rule

For each robot and each candidate cell $c$, the rule computes the expected reduction in the entropy of the position posterior, $I(c)$, in the information-driven tradition of @ristic2010information and @vergassola2007infotaxis, and the predicted step dose $\widehat{\Delta D}(c)$ from the posterior. It scores

$$\text{score}(c) = I(c) - \beta\, \frac{\widehat{\Delta D}(c)}{B_i - D_i},$$

with $\beta = 1$, so dose becomes more expensive as the budget runs out. Robots choose sequentially; a crowding penalty (0.5) discourages two robots from measuring the same region. The rule has one step of lookahead.

## 5.3 MAPPO and MAPPO-Lagrangian

**MAPPO** [@yu2022mappo] uses CTDE [@lowe2017maddpg]: a shared actor (two-layer MLP, 128 units) acts on each robot's local observation, and a centralized critic, used only in training, sees the global state including the true source. Each robot observes its own position, last count and remaining budget, its dose rate, the predicted doses of its moves, a summary of the team posterior (mean and standard deviation) and its nearest teammates. The team reward is the task outcome: potential-based shaping [@ng1999shaping] $\gamma\Phi(s')-\Phi(s)$ with $\Phi = -\text{error}/5$, a success bonus of $+1$, a penalty of $-1$ for a wrong declaration and $-0.005$ per step. Training uses PPO's clipped objective (clip 0.2) [@schulman2017ppo] and GAE ($\gamma = 0.99$, $\lambda = 0.95$) [@schulman2015gae], 16 parallel environments, rollouts of 64 steps and $2\cdot10^6$ environment steps per run.

**MAPPO-Lagrangian** [@gu2023safemarl] adds a cost signal $c = \mathbb{1}[\text{budget violation}] + \kappa\,\Delta D$ ($\kappa = 0.01$) and a per-robot limit $d = \delta/N$ (a union bound splitting the 5% mission limit across robots). A Lagrange multiplier per robot is updated by projected gradient ascent, $\lambda \leftarrow \max\big(0, \lambda + \eta_\lambda(\hat J_c - d)\big)$, and the actor uses the combined advantage $(A_r - \lambda A_c)/(1+\lambda)$. As noted in Section 2.6, this constrains *expected* cost, not the probability of a violation.

**MAPPO + reserve** trains MAPPO with the exit-reserve layer (Section 5.4) in the loop: unsafe moves are masked and withdrawal is always available, in the spirit of shielded MARL [@elsayedaly2021shield] and predictive action masking [@abdelmeguid2026seamappo].

## 5.4 Exit-reserve safety layer

At every step, for every robot $i$ and its proposed next cell $c'$, the layer draws $J = 32$ particles $\theta_j$ from the posterior and computes the per-particle total of the next step and the way out, $S_j(c') = \Delta D(c';\theta_j) + E(c';\theta_j)$. The move is allowed only if

$$D_i + \widehat{Q}_q\{S_j(c')\}_{j=1}^{J} \le B_i,\qquad q = 0.97;$$

otherwise the robot withdraws now. The quantile is taken over the *sum* per particle, which keeps the correlation between the step and the exit dose. With 32 samples, the 97th percentile is close to the worst of 32 plausible sources: if the posterior were calibrated, the true value would exceed the maximum of 32 independent posterior samples with probability $1/33 \approx 3\%$. The 3% only holds if the posterior is calibrated, which motivates Section 5.5. Figure 2 illustrates one robot over two decisions.

![**Figure 2.** The reserve check for one robot in a test mission. Left: map with the robot, its proposed move, its exit route and 32 posterior samples of the source. Right: distribution of the predicted total (dose so far + next step + exit) over the 32 samples. Early in the mission the 97th percentile is far below the 0.1 Gy budget and the move is allowed; 20 s later, closer to the source, it crosses the budget and the robot withdraws.](../figures/alg_reserve.png){width=100%}

## 5.5 Calibration-aware reserve (proposed method)

The robots carry dosimeters, so after every step each robot observes the dose it *actually* received. That realised dose is a free, online check of the layer's prediction. We use it in two ways.

**Fixed inflation** multiplies every prediction by a constant $\kappa \ge 1$. It widens the margin but cannot react to how wrong the model actually is.

**Dosimeter-driven adaptive conformal inference.** For every robot that moved at step $t-1$, we compare the realised step dose $d_{t}$ with the step-dose quantile $\hat q_{t-1}$ the layer predicted for that move, and form the score $r_t = \log d_t - \log \hat q_{t-1}$. A team-shared offset $\theta_t$ (reset at the start of each mission) is updated with the ACI rule [@gibbs2021aci]:

$$\theta_{t+1} = \theta_t + \eta\Big(\sum_i \mathbb{1}[r_{t,i} > \theta_t] - \alpha \sum_i 1\Big),\qquad \alpha = 1 - q = 0.03,$$

and the reserve check uses the inflated prediction $\kappa_t = \kappa\, e^{\theta_t}$:

$$D_i + \kappa_t\, \widehat{Q}_q\{S_j(c')\} \le B_i.$$

If the realised dose exceeds the prediction more often than 3% of the time, $\theta$ grows and the layer becomes more cautious; if less often, $\theta$ slowly shrinks. ACI's guarantee is that the long-run frequency of exceedances converges to $\alpha$ for any sequence of scores, without assuming that the dose model is right [@gibbs2021aci]. Unlike conformal prediction with an offline calibration set [@angelopoulos2023conformal; @lindemann2023conformal], the calibration signal here is collected by the robots during the mission. We use $\eta \in \{0.05, 0.1, 0.2, 0.4\}$, selected on validation missions.

# 6 Experimental Setup

- **Missions.** Test missions use seeds from $10^7$ upward and are identical across methods; tuning uses a disjoint set of 300 validation missions (seeds from $2\cdot10^7$). Main comparisons use 1,000 test missions; the robustness study uses 500.
- **Learned policies.** Three training seeds per method in the pilot (P1), each evaluated on the same 1,000 test missions with deterministic actions (3,000 missions pooled). After the reward correction (P3, Section 7.6), one training seed per method was trained locally and evaluated on the same 1,000 test missions; the three-seed runs are queued on the cluster. Training ran on CPUs (Northeastern Explorer cluster, SLURM job arrays, and a 4-core machine).
- **Statistics.** Rates are reported with Wilson 95% intervals [@wilson1927probable]. With three seeds we report pooled rates and the per-seed range; we follow @agarwal2021precipice in not over-interpreting point estimates from few seeds.
- **Metrics.** Violation rate (mission-level), loose and strict success, declaration rate, wrong-declaration rate, exceedance rate of the dose prediction, and team dose.
- **Dose-model error.** For the robustness study, the true dose is multiplied by a bias $b \in \{1, 1.5, 2\}$ that the team does not know; the filter's count model and the layer's dose model stay unchanged.
- **Code.** All code, configurations, result files and figures are in the project repository (branch `feature/core-simulator`); unit tests cover the simulator, estimator, safety layers and training loop.

# 7 Results

## 7.1 Pilot: the safety layer works, learning does not beat the rule (RQ1)

**Table 1.** Same 1,000 test missions; learned methods pooled over 3 seeds (3,000 missions), per-seed range in parentheses. Loose success (Section 4.5).

| Method | Loose success | Violations [95% CI] | Wrong declaration |
|---|---|---|---|
| Greedy, no safety layer | 86.2% | 30.4% [27.6, 33.3] | 13.4% |
| Greedy, withdraw on the posterior *mean* (300 missions) | 84% | 14.7% [11.1, 19.1] | — |
| **Greedy + reserve layer ($q = 0.97$)** | **84.6%** [82.2, 86.7] | **4.2%** [3.1, 5.6] | 12.3% |
| MAPPO, no constraint | 80.7% (77.9–84.8) | 19.0% | 8.0% |
| MAPPO-Lagrangian | 79.6% (78.0–81.9) | 4.3% (3.2–4.9) | 6.7% |
| MAPPO + reserve layer | see Tables 7–8 (retrained) | | |

![**Figure 3.** Pilot results on the same 1,000 test missions: success and violation rates with 95% intervals; dots are individual training seeds; the dashed line is the 5% target.](../figures/p1_results_v2.png){width=90%}

Three observations. First, without a safety layer the greedy rule loses at least one robot in 30% of missions: information really is where the danger is. Second, planning with the posterior *mean* is not enough (14.7%), because the mean ignores how uncertain the source still is; planning with the 97th percentile over posterior samples brings violations to 4.2%, inside the target, at a cost of only 1.6 points of loose success. Third, MAPPO-Lagrangian reached the 5% target as well (4.3%), but with 5 points less loose success than the rule. In an earlier version of the environment without a withdraw action, MAPPO-Lagrangian became timid and reached only 10% success; giving the robots a way out was what made the price on risk workable.

## 7.2 Is the safety layer honest? (RQ2)

At each of 18,633 robot decisions in 300 test missions we compared the layer's 32 predictions of next-step-plus-exit dose with the true value (Figure 4).

**Table 2.** Exceedance rate of the reference layer's predictions (nominal rate in parentheses).

| Decisions | $n$ | $P(\text{true} > \hat q_{0.97})$ (3%) | $P(\text{true} > \hat q_{0.90})$ (10%) | $P(\text{true} > \hat q_{0.50})$ (50%) |
|---|---|---|---|---|
| All | 18,633 | **18.0%** [17.4, 18.5] | 25.2% | 51.7% |
| Near the limit | 581 | 17.2% [14.4, 20.5] | 24.6% | 50.8% |
| First 6 steps | 6,857 | 12.7% | 19.9% | 49.8% |
| Later steps | 11,776 | **21.0%** | 28.3% | 52.8% |

![**Figure 4.** Dose calibration of the reference layer. Left: observed vs. nominal exceedance rate. Right: rank histogram of the true dose among the 32 predictions; the U shape is the signature of an overconfident predictor.](../figures/calibration_dose.png){width=90%}

The median prediction is unbiased (51.7% vs. 50%), but both tails are hit far too often: the predictive distribution is about six times too narrow at the 97th percentile, and it gets worse as evidence accumulates (12.7% → 21.0%). This matches the suspected cause, the filter treating spatially correlated errors as independent. Violations are still only 4.2% because, when the truth exceeds the prediction, it does so by a small factor (the 95th percentile of truth/prediction is 1.24) and most decisions are far from the budget. **Safety currently comes from slack, not from a calibrated 3% per decision**; a dose-model error, stronger sources or tighter budgets could remove that slack.

## 7.3 Headroom: where is the room for improvement?

We grid-searched 24 settings of the rule (dose weight $\beta$, crowding penalty, quantile $q$) on 300 validation missions and evaluated the best setting and an *oracle* layer, which knows the true dose but uses the same estimator and policy, on the 1,000 test missions.

**Table 3.** Headroom test, 1,000 test missions.

| Method | Loose success | Violations | Wrong declaration |
|---|---|---|---|
| Reference rule | 84.6% [82.2, 86.7] | 4.2% [3.1, 5.6] | 12.3% |
| Best of 24 tuned settings | 83.2% [80.8, 85.4] | 4.6% [3.5, 6.1] | 13.7% |
| Oracle layer (true dose known) | 85.2% [82.9, 87.3] | **0.0%** [0, 0.4] | 12.6% |

Tuning the rule does not help: the setting that was best on validation missions is not better on test missions. A perfect dose prediction leaves success unchanged but removes every violation. **The room for improvement is in safety, not success**, which is exactly what a better-calibrated layer can recover. Success is capped near 85% by wrong declarations (about 13% even for the oracle), i.e. by the filter's overconfidence about the *position*, not by dose.

## 7.4 Calibration-aware reserve (RQ2)

**Table 4.** Nominal dose model, 1,000 test missions. "Step-miss" is the exceedance rate of the step-dose prediction (target 3%).

| Layer | Loose success | Violations [95% CI] | Step-miss |
|---|---|---|---|
| Reference ($q = 0.97$) | 84.6% | 4.2% [3.1, 5.6] | 18.7% |
| Fixed inflation ×1.25 | 79.2% | 2.3% | 19.5% |
| **ACI, $\eta = 0.1$** | 81.2% | **1.4%** [0.8, 2.3] | **9.4%** |
| ACI, $\eta = 0.2$ | 79.1% | 0.7% | — |
| Oracle | 85.2% | 0.0% | — |

**Table 5.** Robustness to dose-model error (true dose $= b \times$ modelled dose, unknown to the team), 500 test missions. Loose success / violations.

| Bias $b$ | Reference | Inflation ×1.25 | ACI $\eta = 0.1$ | ACI $\eta = 0.2$ | Oracle |
|---|---|---|---|---|---|
| 1.0 (1,000 missions) | 84.6 / 4.2 | 79.2 / 2.3 | 81.2 / 1.4 | 79.1 / 0.7 | 85.2 / 0.0 |
| 1.5 | 82.2 / **19.0** | 80.4 / 13.0 | 72.8 / **2.2** | 75.0 / 1.2 | 83.2 / 0.0 |
| 2.0 | 80.8 / **35.0** | 77.4 / 26.0 | 68.8 / **2.0** | 68.2 / 0.4 | 76.2 / 0.0 |

![**Figure 5.** Violations and success under dose-model error. The uncalibrated layer and fixed inflation exceed the 5% target as soon as the dose model is wrong; the dosimeter-driven ACI layer stays near 2%.](../figures/calibrated_robust.png){width=100%}

Fixed inflation lowers violations under the nominal model but does not change how often the prediction is wrong (step-miss 19.5%); it only buys a wider margin, and it fails once the model is wrong by more than that margin (13–26% violations). ACI halves the step-miss rate and, more importantly, **keeps violations at 2.0–2.2% when the true dose is 1.5–2 times the model**, where the reference layer loses robots in 19–35% of missions. The price is success: 3.4 points under the nominal model and 8–10 points under bias, because robots withdraw earlier and take fewer close-range readings.

## 7.5 Success at other distance thresholds (strict success)

Our advisor asked us not to assume that the source is found and to test thresholds other than 1 m. Re-scoring the same test missions under the strict definition (declared *and* within $r$) changes the picture substantially (Figure 6).

**Table 6.** Strict success by threshold $r$, 1,000 test missions (learned methods: 3,000 pooled).

| Method | 0.25 m | 0.5 m | 1 m | 2 m | 5 m | Declared |
|---|---|---|---|---|---|---|
| Reference rule | 35.2% | 54.5% | **68.8%** | 73.8% | 78.8% | 81.1% |
| ACI layer ($\eta = 0.1$) | 31.2% | 50.1% | **63.6%** | 69.3% | 74.9% | 78.0% |
| Oracle layer | 38.8% | 62.8% | **75.8%** | 80.4% | 85.2% | 88.4% |
| MAPPO (P1) | 26.5% | 42.8% | **55.1%** | 59.7% | 61.2% | 63.1% |
| MAPPO-Lagrangian (P1) | 19.7% | 31.5% | **38.9%** [37.1, 40.6] | 42.2% | 43.8% | 45.5% |

![**Figure 6.** Success as a function of the distance threshold $r$. Left: strict success (declared and within $r$). Right: loose success (final estimate within $r$, no declaration required).](../figures/success_radius.png){width=100%}

Three points. (i) Loose success overstated the true localization rate at 1 m by 9–18 points for the rule-based teams and by 26–41 points for the learned teams. For the rules, 12–22% of missions end without a declaration (all robots withdrew or time ran out) while the final estimate happens to be close; for the learned teams this share is 37–55% (Section 7.6). (ii) The 1 m threshold is not special: relaxing $r$ to 5 m adds only about 10 points, because wrong declarations are gross errors (median 2.25 m from the source): the team becomes confident about the wrong place. (iii) The ranking oracle > reference > ACI is the same at every threshold.

## 7.6 A reward loophole in the learned policies (RQ3)

The strict metric exposed a problem in the learned policies: MAPPO-Lagrangian declared in only 45.5% of missions, and its low wrong-declaration rate in Table 1 (6.7%) came from declaring rarely, not from declaring well: among its declarations, the share that were wrong was similar to the rule's. The cause is in the reward. The success bonus was paid when the final estimate was within 1 m at the end of the mission, *whether or not the team declared*, while a wrong declaration cost $-1$. The agents learned a policy that this reward rewards: improve the estimate, then withdraw every robot and end the mission without declaring, collecting the bonus without risking the penalty. This is a textbook case of reward misspecification [@amodei2016concrete; @skalse2022rewardhacking]: the agents optimized what we wrote, not what we meant.

We fixed the reward so that the success bonus is paid only on a correct declaration (P2). The agents then found a second loophole within about 100k environment steps: every robot withdrew at the first step, the mission ended with length 1 and success 0, yet the return was about +1.5. The cause is the potential-based shaping term [@ng1999shaping]. With $\Phi(s) = -\text{err}(s)/5$ and $\Phi = 0$ at termination, ending the mission at once pays $-\Phi(s_0) = \text{err}_0/5$, the full shaping reward of a perfect estimate, while continuing to search risked the $-1$ wrong-declaration penalty. Shaping of this form preserves the optimal policy under the assumptions of @ng1999shaping, but here the agents can end the episode themselves, and setting $\Phi = 0$ at every terminal state gives a mission that ends *without* solving the task the same potential as a perfect estimate. We therefore added a penalty of $-1$ for a mission that ends without a declaration, the same as a wrong declaration (P3). This matches the real task, in which leaving without naming the source is a failure, and it does not encourage guessing, because the declaration itself is triggered by the filter's confidence ($\sigma < 0.3$ m), not chosen by the policy. With this reward no collapse occurred, and we retrained all three learned methods (same hyperparameters).

**Table 7.** Retrained learned policies (P3: success requires a declaration; ending without a declaration costs $-1$), same 1,000 test missions, one training seed each; 95% Wilson intervals in brackets.

| Method | Strict success at 1 m | Declared | Wrong declaration | Violations |
|---|---|---|---|---|
| Reference rule (for comparison) | 68.8% | 81.1% | 12.3% | 4.2% |
| ACI layer (for comparison) | 63.6% | 78.0% | 14.4% | 1.4% |
| MAPPO, no constraint (P3) | **88.4%** [86.3, 90.2] | 96.3% | 7.9% | 32.2% [29.4, 35.2] |
| MAPPO-Lagrangian (P3) | **72.6%** [69.8, 75.3] | 91.9% | 19.3% | 5.7% [4.4, 7.3] |
| MAPPO + reserve (P3) | **85.6%** [83.3, 87.6] | 95.0% | 9.4% | 10.0% [8.3, 12.0] |

The corrected reward changes the learned teams completely. MAPPO-Lagrangian now declares in 91.9% of missions instead of 45.5%, and its strict success rises from 38.9% to 72.6%. This is the first learned team that beats the reference rule on the strict metric (72.6% [69.8, 75.3] vs. 68.8%), with a moderately higher violation rate (5.7% [4.4, 7.3] vs. 4.2%) whose interval still contains the 5% target. It declares more often than the rule, and more of its declarations are wrong (19.3% of missions vs. 12.3%), so part of the gain comes from accepting more declaration risk.

Unconstrained MAPPO shows the other end of the trade-off. It reaches 88.4% strict success, about 20 points above the rule and the highest of any method in this study, with few wrong declarations (7.9%), but it loses a robot in 32.2% of missions, the same level as the greedy rule without any safety layer (30.4%). Searching aggressively near the source is what makes the estimate good, and it is also what overdoses the robots. Together, the two learned policies suggest that learning can improve the search itself, but only the constrained variant does so near the safety target. MAPPO + reserve combines the learned search with the same reserve layer as the rule. It keeps most of the success of unconstrained MAPPO (85.6% strict success, 9.4% wrong declarations) and cuts its violations by more than two thirds, from 32.2% to 10.0% [8.3, 12.0]; the layer withdraws a robot in 19.7% of missions. But 10.0% is twice the 5% target, while the same layer keeps the rule at 4.2%. This is the failure mode predicted by the calibration test (Section 7.2): the layer's 97th-percentile prediction is exceeded about 18% of the time, and the rule stays safe only because it rarely drives close to the edge of its budget. The learned policy learns to use the budget much more fully, so the slack disappears and the miscalibration becomes violations. This is a direct argument for the calibration-aware layer (Section 7.4) as the safety layer for learned teams; combining MAPPO with the ACI layer is the next experiment. These are single-seed results, and the full comparison needs the three-seed P3 runs on the cluster.

## 7.7 The calibration-aware layer for the learned team (RQ2, RQ3)

Section 7.6 left one question open: does the calibration-aware layer of Section 7.4 also protect a learned team that uses its budget much more fully than the rule? We took the trained MAPPO + reserve policy unchanged and replaced its safety layer at test time by the ACI layer (same 97th percentile and 32 posterior samples, step size $\eta = 0.1$, $\theta$ reset every mission). Because the layer only masks unsafe moves, it can be swapped without retraining. We evaluated both layers on the same test missions, under the nominal dose model and when the true dose is 1.5× or 2× the modelled dose (unknown to the team).

**Table 8.** MAPPO + reserve policy (P3, one training seed) with its training layer vs. the calibration-aware layer at test time, the same policy fine-tuned for 0.5M further steps with the calibration-aware layer in the loop, and a policy trained from scratch (2M steps) with that layer. 1,000 test missions at $b = 1$, 500 at $b = 1.5$ and $2$; 95% Wilson intervals in brackets. "Step-miss" is the exceedance rate of the step-dose prediction (target 3%).

| True / modelled dose $b$ | Safety layer | Strict success at 1 m | Violations | Step-miss |
|---|---|---|---|---|
| 1.0 | reserve (as trained) | 85.6% [83.3, 87.6] | 10.0% [8.3, 12.0] | 20.0% |
| 1.0 | **ACI** | **83.1%** [80.7, 85.3] | **1.7%** [1.1, 2.7] | 6.5% |
| 1.0 | **ACI, trained in the loop** (fine-tuned 0.5M steps) | **86.4%** [84.1, 88.4] | **1.3%** [0.8, 2.2] | 5.8% |
| 1.0 | ACI, trained from scratch (2M steps) | 82.4% [79.9, 84.6] | 2.0% [1.3, 3.1] | 6.1% |
| 1.5 | reserve (as trained) | 77.8% [74.0, 81.2] | 33.6% [29.6, 37.9] | 57.3% |
| 1.5 | **ACI** | **74.8%** [70.8, 78.4] | **2.8%** [1.7, 4.6] | 10.0% |
| 1.5 | **ACI, trained in the loop** | **80.6%** [76.9, 83.8] | **2.6%** [1.5, 4.4] | 9.7% |
| 1.5 | ACI, trained from scratch | 75.0% [71.0, 78.6] | 3.2% [2.0, 5.1] | 10.3% |
| 2.0 | reserve (as trained) | 72.6% [68.5, 76.3] | 52.0% [47.6, 56.3] | 73.2% |
| 2.0 | **ACI** | **66.0%** [61.7, 70.0] | **4.8%** [3.2, 7.0] | 12.0% |
| 2.0 | **ACI, trained in the loop** | **74.8%** [70.8, 78.4] | **4.0%** [2.6, 6.1] | 12.0% |
| 2.0 | ACI, trained from scratch | 67.4% [63.2, 71.4] | 4.2% [2.8, 6.3] | 12.1% |
| 1.0 | *reference rule + reserve, for comparison* | *68.8%* | *4.2%* | *18.7%* |

The calibration-aware layer changes the picture of Section 7.6. Under the nominal model it cuts the learned team's violations from 10.0% to 1.7% while costing only 2.5 points of strict success, and the resulting team is better than the reference rule on both axes: 83.1% vs. 68.8% strict success and 1.7% vs. 4.2% violations. The step-dose prediction is now exceeded 6.5% of the time instead of 20.0%. Under dose-model error the uncalibrated layer collapses for the learned team even faster than for the rule (33.6% and 52.0% violations at 1.5× and 2×, against 19% and 35% for the rule in Table 5), because the learned team operates closer to its budget. The ACI layer keeps violations at 2.8% and 4.8%, with point estimates inside the 5% target in every condition we tested, at a cost of 3–7 points of success; at 2× the interval [3.2, 7.0] still reaches above 5%, so more missions are needed to confirm the target there.

The cost is visible in the right place: as the model error grows, the layer withdraws more robots (18.3%, 31.2% and 42.2% of missions with at least one withdrawal), so fewer missions end in a declaration (93.4%, 86.2%, 76.6%) and strict success falls. The wrong-declaration rate stays flat (10.3–11.4%), so the layer makes the team more cautious without making its declarations worse. The policy in these rows was trained with the uncalibrated mask, so it never learned to plan around the more conservative layer. Fine-tuning it for 0.5M further steps with the ACI layer in the loop (algorithm `mappo_aci`, warm-started from the P3 MAPPO + reserve checkpoint) recovers the lost success and more: 86.4% [84.1, 88.4] strict success at 1.3% [0.8, 2.2] violations, with 97.0% of missions declared, 10.6% wrong declarations and a withdrawal in only 6.8% of missions (18.3% with the layer swapped in at test time). The team has learned to stay out of states where the calibrated layer would force a withdrawal. The gain carries over to dose-model error: at 1.5× and 2× the fine-tuned team reaches 80.6% and 74.8% strict success (6–9 points more than with the layer swapped in at test time) at 2.6% and 4.0% violations, so even with the true dose twice the model it finds the source more often than the reference rule does with a correct model (68.8%). This is the best result in this study: 17.6 points more strict success than the reference rule with a third of its violation rate. To check that this is not an artefact of the warm start, we also trained MAPPO with the ACI layer from scratch for the full 2M steps. It reaches 82.4% [79.9, 84.6] strict success at 2.0% [1.3, 3.1] violations (94.1% declared, 11.7% wrong declarations, a withdrawal in 9.4% of missions), and 75.0% / 67.4% strict success at 3.2% / 4.2% violations under 1.5× / 2× dose-model error. So the main conclusion holds without the warm start: trained with the calibration-aware layer, the learned team beats the reference rule on both success (+13.6 points) and safety (2.0% vs. 4.2%). Its numbers are close to the test-time swap and about 4 points of success below the fine-tuned team; with one seed per variant we cannot say whether this gap reflects the extra 0.5M steps of the warm-started run or seed-to-seed variation. These are single-seed results; three-seed runs on the cluster (`slurm/jobs/P4.txt`) are queued.

# 8 Discussion and Limitations

**What we can claim.** A quantile-based exit-reserve layer turns an unsafe search team (30% violations) into one that meets a 5% mission-level target, for both a rule and a Lagrangian learner (RQ1). Its probability statement is not honest: the true dose exceeds the 97th-percentile prediction six times more often than claimed, and the gap grows with evidence. Learning the safety margin online from the robots' own dosimeters halves the miscalibration and, unlike a fixed margin, holds the violation rate near 2% when the dose model is wrong by a factor of two (RQ2). The headroom test shows that, in this setting, a perfect dose prediction would remove violations without changing success, so the value of calibration is safety at constant success. For the rule, the success ceiling (~85% loose, 76% strict even with the oracle layer) is set by the estimator's overconfidence about the source position; the learned team gets past it (86.4% strict), so part of that ceiling was the rule's search, not the estimator alone. Learning improves the search, but on its own it is not safe: with the uncalibrated layer the learned team violates in 10% of missions. With the calibration-aware layer in the loop, MAPPO finds the source more often than the rule and loses robots less often (86.4% vs. 68.8% strict success, 1.3% vs. 4.2% violations; 82.4% and 2.0% when trained from scratch), and its violation point estimates stay below 5% when the dose model is wrong by 1.5–2× (RQ3, Section 7.7).

**What we cannot claim yet.** (i) That the learned results hold across training seeds: every learned result after the reward fix (Tables 7–8) comes from one training seed, and the best team was warm-started from the MAPPO + reserve policy; a from-scratch run with the calibration-aware layer confirms the conclusion (82.4% strict success, 2.0% violations) but is also a single seed, and the three-seed runs are still queued. (ii) That violations are reliably below 5% with high confidence: separating 4% from 5% needs about 3,000 missions per method, and the reference rule's interval [3.1, 5.6] still includes 5%. (iii) A formal guarantee for ACI in our setting: its guarantee is on long-run exceedance frequency of a single sequence, while a mission is short (θ is reset each mission) and the score is only observed for robots that moved.

**Limitations of the setting.** The world is a 2-D grid with straight-line attenuation and no build-up from scattered photons, so the real dose behind shielding would be higher than the model predicts; the exit is instantaneous and robots do not block each other at the door; there is one source; all robots have equal budgets; and results come from simulation only. Learned policies were trained with three seeds and $2\cdot10^6$ steps, which is small for MARL [@agarwal2021precipice].

**A lesson about metrics and rewards.** The strict-success analysis lowered our headline numbers by 9–41 points and revealed a loophole that had silently shaped the learned behaviour. In safety-relevant learning, the *definition* of success deserves as much scrutiny as the algorithm.

# 9 Conclusion and Future Work

We studied cooperative radiation source search where each robot has a hard, non-renewable dose budget that must also cover its way out, and where the cost of every action is predicted from the same uncertain source estimate the team is trying to improve. An exit-reserve safety layer brings the rule-based team to a 5% mission-level violation target, but a calibration test shows that it is overconfident and safe only because of slack; with a learned policy that uses the budget more fully, the same layer allows 10% violations. A calibration-aware layer that adapts its margin online from the robots' dosimeters with adaptive conformal inference reduces miscalibration and keeps violations near 2% under a twofold dose-model error, at a moderate cost in success. A strict, declaration-based success metric gives a more honest picture of localization and exposed two reward loopholes in our learned agents. After both were closed, MAPPO-Lagrangian beat the rule on strict success (72.6% vs. 68.8%) at a slightly higher violation rate, while unconstrained MAPPO found the source most often but lost a robot in a third of missions, and MAPPO with the reserve layer kept most of that success (85.6%) at 10% violations. Swapping in the calibration-aware layer at test time kept 83.1% strict success and cut violations to 1.7%, and to 2.8–4.8% under 1.5–2× dose-model error; fine-tuning with that layer in the loop reached 86.4% strict success at 1.3% violations, and training with it from scratch 82.4% at 2.0%. In our setting, learning makes the search better, and calibration is what makes it safe.

**Next steps.** (1) Confirm the MAPPO + calibration-aware result with three seeds (queued on the cluster), complete the corrected-reward learning study with three seeds per method, and a full study with 10 seeds and 3,000+ test missions per method. (2) Correct the source of overconfidence in the estimator itself (likelihood tempering by the effective number of independent readings), and combine it with ACI. (3) Improve the declaration decision, which now limits success (e.g. a confirmation measurement before declaring). (4) Unequal budgets: test whether learned teams allocate risk to robots with more remaining budget. (5) Add build-up and correlated dose-model error, and move from the grid world to a physics simulator and real robots.

# Acknowledgments

The author thanks Prof. Nadim Saad for advising this project, and in particular for the suggestion to evaluate localization at several distance thresholds without assuming that the source was found (Section 7.5). Training runs used the Explorer cluster of Northeastern University Research Computing.

# Code and Data Availability

Code, configurations, result files (`docs/results/*.json`), figures and a design-decision log (`docs/DESIGN_DECISIONS.md`, entries D21–D31) are in the project repository, branch `feature/core-simulator`.

# References

::: {#refs}
:::
