# How the cart-pole RL training evolved

Dec 10, 2026 · @Nino

## Overview

The course recipe trained networks that worked in simulation but failed on the real cart in two ways: the balancer swayed about 8 mm at 0.4 Hz, and the swing-up network spun over the top too fast to catch. Both were fixed by making the simulation closer to the real cart first, and only then adjusting the reward. The working pair is balance network v3 (NN\_ID 5f492800) and swing net E, chosen as the course `trained_example` on 10 Dec 2026. After the pendulum rebuild of 16 Dec 2026, swing net I replaced E: the course pair since 17 Dec 2026 is v3 and swing net I (last section).

| Date (2026) | Network | Main change | Real-cart result |
| --- | --- | --- | --- |
| 9 Dec | Swing net E | C + rail-margin penalty only | Caught at 2.57 s, swing max 112 mm (1 of 1) |
| 9 Dec | Swing net D | C + rail margin, still-cart-near-top, catch bonus | 1 of 2; miss arrived nearly stalled |
| 9 Dec | Swing net C (measured\_v3) | Pivot damping x3.5-7, energy target 1.03, 5M steps | First all-RL success; swing max 129 mm of 135 |
| 9 Dec | Swing measured\_v2 | Damping x1-8, energy target 1.03 | Rejected in sim (12/20) |
| 9 Dec | Swing measured\_v1 | Retrained on the measured pendulum | Swings \~20° short of upright |
| 9 Dec | Course swing net | Placeholder pendulum, guide reward | Spins over the top at \~5 rad/s |
| 7 Dec | Balance v4 | v3 + W\_JERK 50 | Jitter fixed, sway back (6.3 mm) |
| 3 Dec | **Balance v3** | v2 + gentler, rarer pushes | Sway 0.97 mm, jitter 0.31 |
| 3 Dec | Balance v2 | Stiff friction, W\_JERK 2, wider delay | Sway 7.6 mm |
| 2 Dec | Balance experimental | Small fixed noise on stiff pivot friction | Sway 0.5 mm, jitter 0.46 |
| 1 Dec | trained\_integral | Adds int\_x input | Sway 7.1 mm |
| Course start | trained\_example | Guide reward and randomization | Sway 7.6 mm at 0.4 Hz |

Sway is the RMS cart position at 0.2-0.7 Hz while standing still. Jitter is RMS cart acceleration at 5-20 Hz, in m/s². Same-day PID reference: 0.6-0.85 mm sway, 0.10 jitter.

## Starting point: the guide recipes

Students train both networks with PPO (Stable-Baselines3) on the MuJoCo model, using the recipes in Step 12 (balance) and Step 14.9 (swing-up). Those recipes are the baseline every later version changed.

### Balance (RL guide, Step 12)

The reward pays +1 per upright step, minus weighted penalties, and −10 for a fall:

```latex
r = 1 - 0.5\left(\frac{\theta}{0.2}\right)^2 - 0.3\left(\frac{x}{0.1}\right)^2 - 0.05\,a^2 - 0.5\,(a - a_{prev})^2
```

- Inputs: x, v, θ (plus a random zero offset), ω, previous action.
- Domain randomization (12.7): cart mass ±20%, pendulum mass and inertia ±15%, rail friction x0.5-1.5, pivot damping x0.5-2, extra delay 0 or 5 ms, zero error ±0.9°.
- Training pushes every 1.5-3.5 s: kicks of 2-10 m/s² or flicks of 0.3-1.5 rad/s.
- PPO, 8 × 1024 steps per update, γ 0.99 (about 0.5 s ahead), 1.5M steps.

The guide's advice on weights: keep every upright step between 0 and +1, and change one weight at a time.

### Swing-up (swing-up challenge, Step 14.9)

The network only swings the pendulum up; the PID or balance network catches it once `catchable()` holds (within 0.15 rad of upright, under 1.5 rad/s, cart within 40 mm and under 0.15 m/s).

```latex
r = 1 - 0.5\,\text{energy\_gap} - 0.5\,\text{low} - 0.3\left(\frac{x}{x_{soft}}\right)^2 - 0.02\,a^2 - 0.1\,(a - a_{prev})^2
```

- Energy in units of m g l: E = 0.5 ω²/ω₀² + cos θ, so −1 hanging, +1 upright and still. energy\_gap = min(|E − 1|/2, 1).
- low = (1 − cos θ)/2: 0 upright, 1 hanging.
- Inputs sin θ and cos θ instead of θ; full action 5 m/s²; γ 0.995; 3M steps; −50 at the soft limit.
- Two guide rules: keep the reward positive (so crashing never pays), and do not end the episode at the top (so it learns to arrive slowly, again and again).

Both course networks in `instructor/trained_example` were trained this way on the **placeholder** model, before the real cart was measured. In simulation they passed every check (swing-up: 49/50 caught by the PID).

## Balance network: from trained\_example to v3

The balance problem was a slow sway the simulation did not show. The fix came from the environment (stiff pivot friction, small exploration noise) and the training pushes, not from the reward weights.

### trained\_example (guide recipe): slow sway

- **Issue:** on the real cart it swayed 7.6 mm RMS at about 0.4 Hz; the PID stood almost still (0.6 mm).
- **Diagnosis:** the network's position loop. The real PID set to the network's equivalent gains (kpx 0.5, kdx 0.16, from `network_gains.py`) swayed the same way, 8 mm at 0.48 Hz. Raising the PID's integral gain kix had cut its sway (0.05 / 0.10 / 0.15 gave 9.3 / 3.4 / 0.6 mm).

### trained\_integral: add an integral input

- **Change:** a sixth input, int\_x (integral of x, clamped ±0.5 m·s like the PID's), same reward. Trained on the reference model with the default soft pivot friction.
- **Issue:** still swayed 7.1 mm on the real cart. The input alone did not change what the network learned.

### trained\_friction\_experimental: train where the pivot sticks

- **Finding:** stiff pivot friction of about 3e-4 N·m reproduces the real sway in the model, frequency included. MuJoCo's default friction is soft and creeps, so it hid the effect.
- **Why normal training missed it:** PPO's exploration noise (std about 0.37) keeps the pivot moving, so it never sticks during training.
- **Change:** fine-tune trained\_integral 600k steps on stiff friction randomized 1.5e-4 to 4e-4 N·m, with exploration noise held at a fixed std of 0.05. Reward unchanged.
- **Result:** sway 0.5 mm on the real cart, which confirmed the friction explanation. **New issue:** 5-6 Hz jitter of 0.46 m/s² (PID 0.10), and only 3/20 on the simulated push test. Its angle gains were stiff (kp 78, kd 12, against the PID's 54 and 6.5).

### v2: smooth it out (NN\_ID 0d5031b5)

- **Change:** 400k more steps from the experimental net. W\_JERK 0.5 → 2.0 to fight the jitter, sensor-delay spread (−0.4, 0.6) → (−0.4, 1.0) for more timing margin, stiff friction kept. Checkpoints picked by a new `score.py` (sway, jitter and pushes at 3e-4 friction).
- **Simulation:** sway 1.7 mm, jitter 0.25, pushes 18/20.
- **Issue on the real cart:** sway came back, 7.6 mm at 0.40 Hz, jitter 0.30. Its position loop had drifted back toward the swaying networks (kdx/kpx 0.52). Simulated sway did not predict real sway.

### v3: gentler training pushes (NN\_ID 5f492800), the working balancer

- **Idea:** the training pushes set how stiff RL keeps its loops; the PID never had to survive pushes that hard. Reward-weight changes alone had not given PID-like gains.
- **Change:** 160k steps from v2 with kicks 2-10 → 2-6 m/s², flicks 0.3-1.5 → 0.3-1.0 rad/s, pushes every 1.5-3.5 → 3-7 s. All of v2's settings kept (int\_x input, stiff friction 1.5-4e-4, W\_JERK 2.0, wider delay spread, fixed noise 0.05).
- **Gains:** kp 60, kd 11.5, kpx 0.33, kdx 0.26, kdx/kpx 0.79 (v2 0.52, PID 1.0).
- **Real cart (3 Dec):** sway 0.97 mm (same-day PID 0.85), jitter 0.31, kick margin 6 m/s², quiet |x| 2.0 mm.
- **Remaining issue:** jitter about 3x the PID. It tracks kd, which stayed near 11.5.

### v4: a jitter fix that brought the sway back

- **Change:** 480k steps from v3 with W\_JERK 2 → 50. In simulation the jitter came almost entirely from the network reacting to the encoder's 1-count flicker (quantization off: 0.26 → 0.01).
- **Real cart (7 Dec):** jitter 0.10, PID level, but sway 6.3 mm at 0.72 Hz. Every run that pushed jitter under about 0.12 in simulation let the sway return.
- **Outcome:** v3 stays the course balancer (chosen 10 Dec). v4 is kept as an example of the trade-off.

In short, for the balancer: the reward from the guide stayed almost the same. What mattered was making the model's pivot stick like the real one and training with noise small enough to meet it, then softening the pushes.

## Swing-up network: from the placeholder to swing net E

The swing-up failures were about energy: first too much, then too little, then too much rail. Each was traced to a wrong number in the simulation before the reward was touched. All networks below were tested on the real cart with the v3 balancer catching (`--mode nnswing --catch nn`).

### Course network (placeholder pendulum): over-spin

- **Issue:** the pendulum came over the top again and again, never slow enough to catch.
- **Cause:** it was trained on the placeholder pendulum (90 g, l\_e 202 mm). The real one is 54 g with l\_e 263 mm. On the measured model in simulation it passed the top about 10 times in 10 s at \~5 rad/s (catch limit 1.5), 0/30 caught.

### measured\_v1: right pendulum, still short

- **Change:** retrained 3M steps on the measured reference model (`COMMAND_DELAY` 1, `SENSOR_DELAY` 0.7, soft limit 135 mm, pivot friction randomized 1e-4 to 4e-4). Reward unchanged.
- **Simulation:** PID catch 37/40, v3 catch 29/40.
- **Issue on the real cart:** a steady swing that stalled about 20° short of upright. The board's outputs matched the network exactly and the cart tracked its commands, so the model was wrong.
- **Cause:** big swings on the real cart lose about 5x the energy of the free-swing damping fit (7.03e-5 N·m·s), probably air drag on the end mass. Small free swings, which the fit used, barely show it. Damping x5 in simulation reproduced the 20° shortfall (22°).

### measured\_v2: too wide a damping range

- **Change:** pivot damping x uniform(1, 8) at each reset, and **energy target 1.0 → 1.03** so the network aims slightly above upright to cover losses on the way up.
- **Issue:** only 12/20 at damping x5 in simulation. A range this wide forces one strategy to serve pendulums that need very different energy, so it served none well. Not tested on the cart.

### Swing net C (folder measured\_v3): first all-RL success

- **Change:** damping x uniform(3.5, 7), energy target 1.03, 5M steps, best model by evaluation reward.
- **Simulation at x5:** PID catch 11/20, v3 catch 10/20; most failures were the balancer reaching the rail after the catch.
- **Real cart (9 Dec):** caught at 2.84 s at 1.43 rad/s, then v3 balanced 27 s (lean 0.26° RMS).
- **Issue:** largest |x| during the swing was 129 mm, 6 mm from the 135 mm soft limit, all in the first second of pumping.

### Swing net D: too many new terms

- **Change:** C fine-tuned 2M steps (lr 1.5e-4) with three new reward terms:
  - rail margin: 0.5 ((|x| − 90 mm) / 45 mm)² past 90 mm;
  - still cart near the top: −0.3 cos⁴θ · min((v / 0.15)², 4)/4;
  - +0.5 bonus while `catchable()` holds.
- **Simulation:** swing max |x| 112 mm (C 126-130), catch success equal or better.
- **Issue on the real cart:** 1 of 2. In the miss it arrived nearly stalled (8.5° from upright, 0.2 rad/s) and v3 dropped it within 0.5 s. The catch run also had 6 mm of 0.5 Hz sway. The near-top and bonus terms rewarded crawling into the window, a state the balancer was never trained to catch. The simulation did not flag it.

### Swing net E: one targeted term, the working swing-up

- **Change:** C fine-tuned 2M steps with **only** the rail-margin term.

```latex
r_E = r_C - 0.5\left(\frac{\max(0, |x| - 0.09)}{0.135 - 0.09}\right)^2
```

- **Simulation at x5, v3 catching:** 24/30 (C 17, D 19), swing max |x| 111-113 mm.
- **Real cart (9 Dec):** caught at 2.57 s at 1.48 rad/s, swing max |x| 112 mm (C 129), then v3 balanced 27 s with max |x| 20 mm and 2.6 mm sway.
- **Outcome:** chosen with v3 as the course `trained_example` on 10 Dec. Only one real run so far, so C remains the proven fallback.

| Swing net | Environment change | Reward change | Real cart |
| --- | --- | --- | --- |
| Course | Placeholder pendulum | Guide reward, energy target 1.0 | Over-spins, never caught |
| measured\_v1 | Measured pendulum, real delays, friction 1-4e-4 | None | \~20° short |
| measured\_v2 | + damping x1-8 | Energy target 1.03 | Not run (12/20 sim) |
| C | Damping x3.5-7, 5M steps | Energy target 1.03 | Caught; 129 mm of rail |
| D | As C, fine-tune | + rail margin, still cart near top, catch bonus | 1/2; stalled arrival |
| E | As C, fine-tune | + rail margin only | Caught; 112 mm of rail |

The hand-written energy swing-up went through the same fix: on the real cart its energy aim E\_AIM had to rise from 1.04 to 1.15 to cover the extra loss (caught at 8.1 s with v3).

## Rebuilt pendulum: from swing net E to swing net I

Swing net I is the course swing-up network since 17 Dec 2026, with v3 still the balancer. On 16 Dec 2026 the pendulum was rebuilt with low-friction pivot bearings and a new end mass (20 g at 270 mm, was 21 g at 303 mm; l\_e 241 mm). E then arrived about 1 % short of energy and v3 dropped it, so E was fine-tuned four times on the new model.

| Net | Trained from | What changed | Real cart-pole result |
| --- | --- | --- | --- |
| F | E | Pivot damping around 2e-4 | Steady spin over the top at \~2.5 rad/s, never caught |
| G | F | Damping 0.1-1.5 x 2e-4, over-energy penalty from E 1.05 | Still spun; caught only with SW\_CATCH\_OMEGA raised to 2.3 |
| H | G | Energy target 1.01, rail margin from 75 mm | 2 of 2, but only with SW\_CATCH\_OMEGA 2.3 |
| I | H | Energy target 1.00, penalty 10 x max(0, E - 1.01), damping 0-1e-4 | 2 of 2 with the default 1.5: caught at 1.14 rad/s (PID) and 1.43 rad/s (v3), 32 and 60 mm after the catch |

The spin had one root cause: an energy target of 1.03 on the shorter pendulum crosses the top at about 1.56 rad/s, just over the 1.5 rad/s catch limit. The old pendulum crossed at 1.49. The real pivot also turned out to lose less than any damping F was trained on.

The reference settings for the rebuilt cart-pole are THETA\_TRIM -0.0171, SW\_CATCH\_OMEGA 1.5 and the PID catching. Swing net E stays the network for a cart-pole with the original pendulum. In the repository the current versions are in `instructor/trained_example/`, and every earlier network is in `instructor/archive/` with a README on how each led to the next.

## Lessons and exercises

Most fixes were to the simulation, not the reward. The reward changes that worked were small and aimed at one measured failure.

1. **Check the model before the reward.** Over-spin (wrong pendulum), falling short (5x damping) and sway (stiff pivot) were all model errors. Tuning the reward would have hidden them.
2. **Training noise is part of the environment.** With std 0.37 the pivot never stuck in training, so the network never learned about it.
3. **Randomize about as wide as you are unsure, no wider.** Damping x1-8 failed where x3.5-7 worked.
4. **One new reward term per fix.** D added three terms and gained an unexpected stall; E added one and worked.
5. **The simulation can pass a network the cart rejects.** v2's sway and D's stall never showed in simulation. Each version needed a real run and a log.
6. **Trade-offs are real.** v4 traded sway for jitter; no setting found fixes both.

### Exercises

- Before training, compute the reward per step for C and for E at |x| = 120 mm, upright and still. How much does the rail term cost there?
- D's still-cart term pays most when the cart stops near the top. Why might that make the pendulum arrive slowly, and why is that bad for the balancer?
- Train a swing-up with damping x1 and x5, and plot the highest angle reached. How short does the x1 network fall on an x5 pendulum?
- Fine-tune a balancer with exploration std 0.37 and 0.05 on stiff pivot friction. Compare their equivalent gains with `network_gains.py`.
- Give v3 a stronger jerk penalty step by step. At what W\_JERK does the sway return?

### Sources

- Guides: `cartpole_rl_guide.pdf` (12.4, 12.7, 12.8), `cartpole_swingup_challenge.pdf` (14.9).
- Repository `cartpole_sim/instructor/`: READMEs of trained\_integral, trained\_friction\_experimental, v2, v3; `cartpole_swing_env.py`.
- Project files: `nn_real_tests/` (run sheet, v4 candidate) and `nn_swing_up/` (measured\_v1, measured\_v3 = C, swing\_net\_D, swing\_net\_E, swing\_net\_F to swing\_net\_I; each with README and environment). Since 17 Dec 2026 all of these are in the repository: swing net I in instructor/trained\_swing\_I/, the rest in instructor/archive/.
- Real-cart logs of 3, 7 and 9 Dec 2026, as recorded in those READMEs.
