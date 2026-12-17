# Closing the cart-pole sim-to-real gap

Dec 3, 2026 · @Nino

Training the current network further on real cart data is feasible, because the reward can be computed from the telemetry the firmware already logs. The limit is the loop, not the data: getting new weights onto the board, resets, and safe exploration. Best route: a small residual network trained off-policy in short real-data rounds, after a cheaper first pass that uses real logs to correct the simulator.

## Where the gap is now

The test ladder (sim-to-real handout, tests 1-8) is passed and the delays were cut in firmware, so the open-loop model matches. What is left shows up only in closed loop, with the network.

| Symptom on the real cart | Cause found | Status |
| --- | --- | --- |
| Networks sway ±8-10 mm at about 0.4 Hz; the PID does not | Stiff pivot friction near upright (about 3e-4 N·m) interacting with the network's position loop (kpx 0.5, kdx 0.16). PPO's exploration noise (std about 0.37) keeps the simulated pivot from ever sticking, so training never sees it | Fixed by fine-tuning with small fixed noise (0.05) on stiff, randomized friction: 0.5 mm sway (`trained_friction_experimental`) |
| That fine-tuned network jitters at 5-6 Hz: 0.46 m/s² in 5-20 Hz, PID 0.10 | Tracks kd, which stays near 11 (PID 6.5). v3 shows 0.52 in simulation too, so this looks like a controller property the model already predicts, not a model miss | Open: v2 and v3 not yet run on the real cart |
| Upright reads about 2.7° off from hanging + 180° | AS5600 nonlinearity | Handled by THETA\_TRIM and the shadow check |

The second row matters for the choice of fix: if the simulation already shows the jitter, the work is on the policy (smoothness), not on the model. Step 1 of the recommended path checks that.

## Training further on real data

Every real run is already training data: the reward uses only x, θ, a and a\_prev, all in the log, and a fall or the soft limit ends the episode as in training. At 200 Hz the cart gives 12,000 transitions per minute of balancing. Four ways to use them, starting from the current network (v3 or `trained_friction_experimental`):

| Approach | How the real data is used | Real cart time (estimate) | Firmware changes | Main risk | Verdict |
| --- | --- | --- | --- | --- | --- |
| A. Keep running PPO, on the real cart | `finetune.py` against a Gym wrapper around `RealCartPole`, small fixed noise (0.05) as in the friction fine-tune | Hours. Each update needs 8,192 fresh steps (41 s of balancing) and the data is thrown away after it; the sim fine-tunes took hundreds of updates | New weights after every update, so weight upload over serial is a must; exploration noise in firmware | Slow; on-policy noise on hardware; many manual resets | Simplest code, worst fit. Good as a demonstration of why PPO trains in simulation |
| B. Off-policy fine-tune of the whole network (TD3 or SAC) | The current network becomes the actor; a Q-critic is first trained in simulation, then real transitions go into a replay buffer that keeps the sim data and shifts weight toward real ([As et al. 2026](https://arxiv.org/abs/2602.20220)) | Tens of minutes, in rounds | Same as A, but uploads only between rounds | The critic overestimates on states the sim never showed, and the actor can drift far from what worked | Workable; more to get right than C |
| C. Residual network on real data (recommended) | Freeze the current network. A small second network adds a clipped correction (for example ±2 m/s²) and is trained off-policy on real rounds, with the sim critic as a warm start ([Ankile et al. 2025](https://arxiv.org/abs/2509.19301), 15-76 min of real data on a much harder task) | About 20-30 min: 5-10 rounds of 2-3 min | Second network slot; noise; weight upload | Small: with its last layer set to zero it starts as the current network, and the clip bounds how far it can stray | Best fit: safe, data-efficient, and it targets exactly what the sim missed (stiction near upright) |
| D. Real data corrects the simulator, then fine-tune in sim | Replay logged real runs in MuJoCo with the logged commands and fit friction, delay and belt terms to the mismatch, or learn a small correction to the simulated action ([grounded action transformation](https://www.cs.utexas.edu/~AustinVilla/papers/AAAI17-Hanna.pdf)). Then the usual sim fine-tune | Minutes; existing logs may be enough | None | Only fixes what the fitted terms can express | Do first: cheapest, and it keeps the course's "fix it upstream" rule |

What the real-data loop needs on this hardware, whichever of A to C is used:

- **Weight upload over serial.** The network is about 1,281 numbers (5 KB), seconds at 921600 baud, instead of a rebuild and flash per round. `NN_ID` can be recomputed on the board so the fingerprint check still works.
- **Exploration noise in firmware.** Small and fixed (std about 0.05, which also lets the pivot stick), with the action actually applied logged on every step.
- **Clean transitions.** Drop any transition that spans a telemetry gap, and line up observation and action with the measured delays.
- **Resets and disturbances.** Re-arm within 3° by hand after each fall; use the kick ladder's kicks so the data covers recovery, not only quiet holding.
- **Safety.** The existing soft limit, A\_MAX clamp and fall detection end an episode; keep the PID as the controller you return to between rounds.

One caution: the 5-6 Hz jitter appears in simulation too (v3: 0.52 m/s²), so real-data training alone may not remove it. If it stays, raise the reward's weight on it (W\_JERK, or a term on ω) for the real rounds.

## Other ways to close the gap

Ordered from cheapest to heaviest. The first four use tools the course already has; the last three are mostly for comparison or extension work.

| Option | What it closes here | Effort | Trade-off | Fit for this cart |
| --- | --- | --- | --- | --- |
| 1. Closed-loop fingerprint test | Tells model miss from controller property: run the real PID at the network's equivalent gains (as was done for the sway), now at kd 11 | Hours; tools exist (`network_gains.py`, PID firmware) | Diagnoses, fixes nothing | High. Already proved itself on the sway; makes a good student exercise too |
| 2. Better system identification | Stiction near upright, belt compliance above 3 Hz, per-cart delay. Extend `test_frequency.py` to 4-10 Hz to look for a belt or frame mode near 5-6 Hz; add a stiction fit to `test_pivot.py` | Days | Each cart differs, so students must repeat it | High. It is the course's own method ("fix it upstream") |
| 3. Domain randomization, tuned | Variation the fit cannot pin down: stiff friction 1-5e-4 N·m, delay 0-2 periods, belt stiffness. [Peng et al. 2018](https://arxiv.org/abs/1710.06537) | Retrain, about 2 h | Too wide pushes PPO to high, cautious gains, which may be part of why kd sits near 11 | High, but narrow back what step 2 measures |
| 4. Smoothness during training | The 5-6 Hz jitter. A CAPS-style penalty on how much the action changes between nearby states ([Mysore et al. 2021](https://arxiv.org/abs/2012.06644)) targets kd directly, unlike W\_JERK, which only penalizes change over time. Also try gSDE exploration (`use_sde=True` in SB3), which is smooth and state-dependent and may let the pivot stick during normal training | A few lines in the training script; fine-tune from v3 | A too-strong penalty makes the network sluggish against kicks: watch the kick margin | High. Best single bet for the open problem |
| 5. Residual policy on the PID | The network outputs a correction added to the PID's command, so it starts from the PID's low jitter and friction tolerance. [Johannink et al. 2019](https://arxiv.org/abs/1812.06298) | Moderate: env and firmware both compute PID + network; a new export | Less of a pure "learned controller" story; the network can still learn to fight the PID | Medium. A strong Step 13 or 14 extension that lets students compare three controllers |
| 6. History input (adaptation) | Give the network the last few observations and actions so it can infer friction and delay as it runs, the idea behind [RMA](https://arxiv.org/abs/2107.04034). `int_x` is already a one-number version | Moderate; firmware input size grows | More inputs, longer training, harder to read as gains | Low for now. A 4-state system with a well-fitted model gains little |
| 7. Learned actuator model or fine-tuning on hardware | An actuator network fitted to logs ([Hwangbo et al. 2019](https://arxiv.org/abs/1901.08652)), or PPO steps on the real cart | Large | A stepper goes exactly where told until it stalls, so an actuator network has little to learn; real-cart RL needs resets, safety and many hours | Low. Mention it in 12.11 next to PILCO as the road not taken |

One hardware option sits outside the table: a lower-friction pivot (better bearing, or less preload from the new spacer) removes the cause instead of modeling it. Worth a quick check with `test_pivot.py` before more training work.

## Recommended path

Use real data twice: first to correct the simulator (approach D), then to train a residual on the real cart (approach C). Targets: sway at most 1 mm RMS and 5-20 Hz acceleration at most 0.2 m/s² on the real cart, with the kick margin no lower than the PID's 8 m/s².

1. **Baseline on the real cart.** Run v2 and v3 (shadow check, 30 s `nn` run, kick ladder). These logs are the first real dataset, and if one already meets the targets, the rest is optional.
2. **Approach D.** Replay those logs in MuJoCo with the logged commands; fit pivot stiction, delay and belt terms to the mismatch; fine-tune in sim with the existing small-noise recipe. Check with the real kick ladder.
3. **Build the loop.** Firmware: serial weight upload, fixed exploration noise, a residual network slot. PC: a script that turns logs into transitions with the reward, and a TD3 residual trainer whose critic is warmed up in simulation.
4. **Approach C, in rounds.** Freeze the best network from step 2; residual starts at zero, clipped to ±2 m/s². Each round: 2-3 min of quiet holds and kick-ladder kicks, train on the PC with sim and real data mixed (shifting toward real), upload, repeat 5-10 times. Score every round with `compare_controllers.py` and keep the best.
5. **Fold back.** Distill network plus residual into one network for the course, or keep the residual as a Step 13 or 14 extension.

Approach A (PPO directly on the cart) is not worth building except as a short classroom demonstration of sample efficiency. Steps 3 and 4 change the firmware, so they wait for your go-ahead.

## Sources

- Project documents: the sim-to-real handout, model verification (Step 10), RL guide (Step 12), RL deploy guide (Step 13) and the project brief's slow-sway findings (1-2 Dec).
- [As et al., What Matters for Simulation to Online Reinforcement Learning on Real Robots, 2026](https://arxiv.org/abs/2602.20220)
- [Ankile et al., Residual Off-Policy RL for Finetuning Behavior Cloning Policies, 2025](https://arxiv.org/abs/2509.19301)
- [Hanna and Stone, Grounded Action Transformation for Robot Learning in Simulation, 2017](https://www.cs.utexas.edu/~AustinVilla/papers/AAAI17-Hanna.pdf)
- [Mysore et al., Regularizing Action Policies for Smooth Control with Reinforcement Learning (CAPS), 2021](https://arxiv.org/abs/2012.06644)
- [Peng et al., Sim-to-Real Transfer of Robotic Control with Dynamics Randomization, 2018](https://arxiv.org/abs/1710.06537)
- [Johannink et al., Residual Reinforcement Learning for Robot Control, 2019](https://arxiv.org/abs/1812.06298)
- [Kumar et al., RMA: Rapid Motor Adaptation for Legged Robots, 2021](https://arxiv.org/abs/2107.04034)
- [Hwangbo et al., Learning Agile and Dynamic Motor Skills for Legged Robots, 2019](https://arxiv.org/abs/1901.08652)
- [Raffin et al., Smooth Exploration for Robotic Reinforcement Learning (gSDE), 2021](https://arxiv.org/abs/2005.05719)
