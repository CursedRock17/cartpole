# Cart-pole RL training setup, and adapting it to a walking hexapod

Dec 10, 2026 · @Nino

## Overview

The cart-pole's RL setup is a pipeline: a MuJoCo model that behaves like the firmware, a Gymnasium environment around it, PPO training on randomized physics, export to a C header with test vectors, then sim-to-real correction from real logs. About two thirds of that pipeline carries over unchanged to a walking hexapod. The parts that change are the ones that describe the robot and the task: the model, what the policy sees and commands, the reward, when an episode ends, and how big the network and the computer running it must be.

The first half of this handout walks through the cart-pole setup as it is in the course code (`cartpole_sim/`). The second half takes each piece and says whether it stays, changes a little, or has to be redesigned for a hexapod. How the reward weights and network versions evolved (v2, v3, v4, swing nets C to E) is covered in the separate [training history](https://claude.ai/artifact/93QGifaDBFMMQdfUTJbsot) and is not repeated here.

File names below refer to the course repository: `cartpole_env.py`, `cartpole_swing_env.py`, `train_policy.py`, `export_policy.py`, `mlp.h`, and the instructor `residual_rl/` tools.

## The pipeline at a glance

*Diagram: The pipeline is shared; the shaded boxes describe the robot (cart-pole RL pipeline · 8 stages, 1 loop)*

The loop runs clockwise: a model and an environment feed training, only networks that pass the gates are exported, and logs from real runs go back to refit the model or train a residual. The three shaded boxes are the ones a hexapod redesigns.

## The simulated environment

One environment step is one 5 ms firmware control period, so the policy trains on exactly the timing it will run at. Two layers make this work.

**The plant: `cartpole.py`.** A `CartPole` class wraps the MuJoCo model (`scene.xml`, `cartpole.xml`) and imitates the firmware rather than ideal physics. It runs at 200 Hz, takes a cart speed command like the firmware's `v` command, and models the stepper as a stiff spring with a force limit, so asking for too much makes it skip steps. Readings are only what the ESP32 knows: x and v from steps sent (not a sensor), theta quantized to the 12-bit AS5600, and omega from a finite difference with a light low-pass filter (`SPEED_FILTER`). Sensor and command delays are explicit constants. `real_cartpole.py` exposes the same methods for the real cart, so code written against one runs on the other.

**The task: `cartpole_env.py` and `cartpole_swing_env.py`.** These are Gymnasium environments around `CartPole`.

| Piece | Balance (`CartPoleBalanceEnv`) | Swing-up (`CartPoleSwingEnv`) |
| --- | --- | --- |
| Action | 1 number in -1..1, times `A_MAX` = 15 m/s² cart acceleration | 1 number in -1..1, times `SW_A_MAX` = 5 m/s² |
| How the action is applied | Integrated to a speed command, clipped to 0.8 m/s, through an optional delay queue (same path as the PID) | Same |
| Observation | x, v, theta, omega, previous action (5), each times `OBS_SCALE` to about -1..1; optional 6th input int\_x | x, v, sin theta, cos theta, omega, previous action (6) |
| Reward per step | 1 − 0.5·lean² − W\_CENTER·(x/0.10)² − W\_EFFORT·a² − W\_JERK·(a − a\_prev)² (− optional speed term) | 1 − energy gap − height − centering − effort − jerk − rail margin |
| Episode ends | \|theta\| > 0.50 rad or \|x\| > soft limit (reward −10), or 10 s | \|x\| > soft limit (reward −50), or 10 s; no end at the top |
| Start state | Within 0.10 rad of upright, x within 4 cm | Hanging, theta = π ± 0.15 rad |
| Disturbances | A kick (2-10 m/s², 100 ms) or flick (0.3-1.5 rad/s) every 1.5-3.5 s | None |

Three design rules are worth teaching because they transfer to any robot:

1. **Observe only what the robot can measure,** in the same units and order the firmware uses. The network never sees the true state.
2. **Act through the same interface as the classical controller.** The network outputs an acceleration that the firmware integrates exactly as it does for the PID, so the two can be swapped by a mode switch.
3. **Terminate on the same conditions that make the firmware fault.** Training then never relies on states the real robot would refuse to be in.

The swing-up uses sin and cos of theta instead of theta, because theta jumps from +π to −π at the bottom and the network would read that as a huge jump.

## Domain randomization

Every `reset()` redraws the physics, so the network cannot rely on the simulator being exactly right. `_randomize()` in `cartpole_env.py` scales each nominal value by a random factor:

| Parameter | Range per episode |
| --- | --- |
| Cart mass and inertia | × 0.8 to 1.2 |
| Pendulum mass and inertia | × 0.85 to 1.15 |
| Motor armature | × 0.7 to 1.3 |
| Rail friction and damping | × 0.5 to 1.5 |
| Stepper holding force (gain) | × 0.85 to 1.15 |
| Pivot damping | × 0.5 to 2.0 |
| Pivot dry friction | Model value, or uniform in `PIVOT_FRICTION` (e.g. 1e-4 to 4e-4 N m) |
| Extra command delay | 0 or 1 control period (5 ms) |
| Sensor delay | Measured `SENSOR_DELAY` −2 ms to +3 ms |
| Encoder zero error | ±0.015 rad |

Two switches widen it. `WIDE_RANDOMIZATION = True` doubles every range and also varies the pendulum's inertia alone; it is meant for training before the real cart is measured. The swing-up env overrides pivot damping to 3.5 to 7 times the free-swing fit, because a real run on 9 Dec 2026 lost energy on large swings about 5 times faster than the fit predicted.

The pushes (kicks and flicks) are a second kind of randomization: they randomize the state, so the network learns to recover and to re-center rather than only to stand still. Evaluation episodes turn pushes off and start within 0.05 rad, like a real run.

## Training with Stable-Baselines3

The main networks are trained with PPO in `train_policy.py`, using 8 cart-poles simulated side by side in one process. Balancing takes 1.5 million steps (about 2 hours of simulated balancing, 10-20 minutes on a laptop CPU).

| Setting | Balance | Swing-up (`--swing`) |
| --- | --- | --- |
| Actor network (goes on the ESP32) | 32-32, tanh | 32-32, tanh |
| Critic network (training only) | 64-64, tanh | 64-64, tanh |
| Total steps | 1.5 M | 3 M (later runs 5 M) |
| Discount γ | 0.99 (looks about 0.5 s ahead) | 0.995 (a swing takes about 1 s) |
| Rollout per env / batch | 1024 / 512 | 2048 / 1024 |
| Initial log std | −1.0 | −0.5 |
| Actor type | `MirrorPolicy` (no biases, so π(−s) = −π(s)) | Plain `MlpPolicy` |

The other settings are shared: learning rate 3e-4, 10 epochs, GAE λ 0.95, clip 0.2, no entropy bonus. An `EvalCallback` runs deterministic test episodes every 40 000 steps and keeps `best_model.zip`.

**Symmetry as structure.** The balancing actor has no bias terms. A tanh network without biases is an odd function, so it treats leaning left and leaning right identically by construction. This is cheaper and more exact than adding mirrored data, and it is a trick that carries over to legged robots.

**Fine-tuning.** Later versions start from a saved model rather than from scratch (`ft.py`): exploration noise fixed at 0.05, learning rate 1e-4, a few hundred thousand steps with one reward weight changed. Experiment variants are switched with an environment variable (`VARIANT=jerk50`) that patches the env before training.

**Off-policy training.** TD3 is used where data is expensive: the residual network trained on real-cart logs (TD3+BC, see sim-to-real below). PPO throws its data away after each update, which is fine in simulation and wasteful on hardware.

**Gates before hardware.** `evaluate_policy.py` runs four checks with randomization on: survival over 100 episodes, lean and wander quality, recovery from a flick every 2 s, and an export check. `evaluate_swing.py` does the same for swing-up with the PID catching.

## Export to firmware

The trained actor becomes a C header the ESP32 compiles in, and test vectors prove the C code computes the same thing as PyTorch. `export_policy.py` does it in four steps:

1. Pull the actor's three linear layers out of the SB3 model. The action is the mean of the Gaussian; exploration noise is dropped.
2. Write `nn_policy.h` (or `nn_swing.h` with `--swing`): layer sizes, `OBS_SCALE`, `A_MAX`, the weights as float arrays, and `NN_ID`, a fingerprint of the weights that the firmware reports in its status line.
3. Write `policy_weights.npz`, the same weights for Python tools such as `load_policy_fn()`, `fake_cartpole.py` and the residual trainer.
4. Write `policy_test_vectors.h`: 20 sample observations with the expected outputs. `test_policy.c` runs them through the firmware's `mlp.h` on a PC.

On the robot, `mlp.h` is about 30 lines: scale the raw observation, two tanh layers, a linear output, clip to −1..1. A 6-32-32-1 network has 1,313 weights and takes well under the 5 ms control period on an ESP32. `MLP_MAX` caps any layer at 64 units.

The weight fingerprint matters in practice. Several versions (v2, v3, v4, swing nets C to E) exist at once, and the status line is how you confirm which network the cart is actually running before trusting a test.

## Sim-to-real

The course closes the gap in two steps: first make the simulator more like the robot using real logs, then let a small correction network learn what the simulator still gets wrong.

**Step 0: measure the model.** Bench scripts fit individual parameters from dedicated tests: `fit_swing.py` gets pendulum inertia and pivot damping and dry friction from a free swing, `test_pivot.py` measures pivot friction, `fit_frequency.py` and `compare_runs.py` measure sensor and command delays. The measured values replace the placeholders in `cartpole.xml` and `cartpole.py`, and the randomization ranges are narrowed around them.

**Step 1: fit from closed-loop logs.** `fit_from_logs.py` (instructor tool, on the `fit-from-logs` branch) replays short windows of real PID or network runs through the simulator and searches for the parameters that reproduce them. On the 7 Dec 2026 logs it confirmed the delays already in the model (sensor 0.7, command 1 period) with 0.03° quiet-window error. It also showed a limit: pivot friction cannot be identified from short windows, so it still comes from bench tests. The swing-up's extra energy loss on large swings was found the same way, by comparing energy per swing in a real log with the simulator.

**Step 2: residual RL on the real robot.** The trusted network (v3) stays frozen. A second, 16-16 network, the residual, adds a correction of at most 2 m/s² to its command. It starts at exactly zero, so round 1 is v3 unchanged. Each round is 2 minutes of real data with 0.5 m/s² exploration noise and periodic kicks, then about a minute of TD3+BC training on the PC; the new residual is uploaded over serial (firmware 1.4.1, `residual.h`). In a simulated test with a deliberately wrong pivot friction, 5 rounds cut sway from 7.5 mm to 5.4 mm with no falls at alpha 10; alpha 30 and plain TD3 went unstable. The full procedure is in `residual_rl/run_sheet.txt` and the [residual RL handout](https://claude.ai/artifact/Xj1WzW4mmsszMMVMYPaV9X).

The safety ideas in step 2 are general: a frozen base that already works, a bounded and zero-initialized correction, a behavior-cloning term that keeps it near the data, and a stop rule (go back a round if falls rise or the residual's RMS passes about 1 m/s²).

## Hexapod: what stays the same

The workflow, the training algorithm and the verification habits carry over unchanged; the published legged-robot recipes use the same loop the course uses. [Rudin et al. (2021)](https://ar5iv.labs.arxiv.org/html/2109.11978) trained a quadruped with PPO in Isaac Gym, randomized friction and pushes, and transferred it to the real robot. [MuJoCo Playground (2025)](https://arxiv.org/html/2502.08844v1) did the same for a Unitree Go1 with zero-shot transfer.

1. **Plant wrapper that imitates the firmware.** A `Hexapod` class around the MuJoCo model, running at the controller's rate, with the servo's real command interface, quantized and delayed readings, and a `real_hexapod.py` with the same methods. This is the single most important habit from the cart-pole.
2. **Gymnasium env structure.** `reset()` randomizes and places the robot, `step()` applies the action through the firmware's path, then reward, termination and truncation. `observation_space` and `action_space` simply get bigger.
3. **The three design rules.** Observe only what the robot measures, act through the same interface the firmware uses, terminate on the conditions the firmware faults on.
4. **Domain randomization as a habit.** Same `_nominal` dictionary and per-episode scale factors, same delay randomization, same random pushes. Only the list of parameters is new.
5. **PPO, Stable-Baselines3 style.** PPO with GAE, a separate larger critic, an eval callback that keeps the best model, then fine-tuning from a checkpoint with one change at a time.
6. **Symmetry.** A hexapod is left-right symmetric, like the cart-pole. The no-bias odd-network trick does not apply directly (mirroring swaps legs rather than flipping signs), but the idea does: mirror the state and action and require π(mirror(s)) = mirror(π(s)), by data augmentation or a symmetry loss.
7. **Export and verification.** Weights to a C header (or a file the onboard computer loads), a fingerprint in the status line, and test vectors that the onboard code must reproduce before any hardware run.
8. **Evaluation gates.** Survival, quality, push recovery and export checks with randomization on, before the robot ever moves.
9. **Sim-to-real workflow.** Bench-measure parts, fit the simulator from closed-loop logs, and keep a frozen base policy with a bounded, zero-initialized residual for real-robot fine-tuning, with the same stop rules.

## Hexapod: what must change

Everything that describes the robot and the task changes, and the reward and contact modeling are where most of the new work is. The values below assume a typical hobby hexapod with 6 legs of 3 joints each (18 servos) and a walking-on-command task; they are starting points, not tested settings.

**Model.** The cart-pole is 2 joints and no ground contact. A hexapod is a floating base plus 18 hinges and 6 feet touching the ground, so contact becomes the main source of sim-to-real error. Foot geometry, ground friction, contact softness (`solref`/`solimp`) and the servo model all need measuring. Hobby servos have an internal position loop, a speed limit, deadband and backlash; model them as a PD actuator with a force and speed limit, the way `cartpole.py` models the stepper, and fit it from a bench step test.

**Action space.** From 1 acceleration to 18 joint position targets, usually as offsets from a standing pose: target = default pose + scale × action. The servo's own controller tracks them. The policy usually runs slower than the inner loop: 50 Hz is the common choice in the legged papers above, against the cart-pole's 200 Hz.

**Observation space.** From 5-6 numbers to roughly 60-70: 18 joint angles, 18 joint velocities (only if the servos report position; bus servos such as Dynamixel or Feetech STS do, plain PWM servos do not), the gravity direction and angular rate from an IMU, the velocity command (forward, sideways, turn), and the previous 18 actions. A gait phase clock (sin and cos per leg or one shared) often helps a hexapod find a tripod gait. Body linear velocity is hard to measure on a hobby robot; leave it out of the actor or give it only to the critic.

**Reward.** The cart-pole rewards staying near one state. Walking rewards tracking a command, so the main terms change: reward tracking of commanded forward, sideways and turn speed; penalize body roll and pitch, vertical bouncing, joint torque or power, action rate (the same jerk term), joint limits, foot slip, and body or leg contact with the ground. Expect to spend most of the tuning time here; the cart-pole history in the [training history](https://claude.ai/artifact/93QGifaDBFMMQdfUTJbsot) shows how much a single weight (W\_JERK 2 to 50) can change behavior.

**Termination.** Instead of a fall angle and rail limit: body tilt past a limit (e.g. 45°), body touching the ground, or body height below a threshold. Time-outs must stay truncation, not termination, exactly as the cart-pole env separates `fell` and `truncated`.

**Randomization list.** Add ground friction (Rudin used 0.5 to 1.25), servo strength and gains, per-servo zero offsets (the hexapod's version of the encoder zero error), link and payload mass, battery voltage (servo speed drops as it sags), IMU noise and bias, and terrain roughness, plus pushes on the body.

**Compute and training length.** The cart-pole trains in 10-20 minutes on 8 CPU environments. Legged policies need tens to hundreds of millions of steps, so they train with thousands of parallel environments on a GPU: Rudin used 4,096 and trained flat-ground walking in under 4 minutes on one GPU; MuJoCo Playground trained the Go1 in about 5 minutes on 2 GPUs. SB3 on a CPU will be slow for this; GPU simulators (MuJoCo MJX/Playground, Isaac Lab) with their own PPO are the practical route. A terrain curriculum (flat first, then rougher) replaces the cart-pole's fixed start states.

**Policy size and firmware.** A 64-in, 18-out policy needs a bigger network, typically 2-3 layers of 128-512 units, which is 10-100 times the cart-pole's 1,313 weights. That exceeds `MLP_MAX` = 64 and likely an ESP32's comfortable budget at 50 Hz in float; plan for an ESP32-S3 with int8 quantization, or a Raspberry Pi-class computer running the policy and talking to a servo bus. The firmware also needs a servo-bus driver, IMU fusion, and a safe stance to fall back to when the policy faults.

**Residual RL on the robot.** Still possible, but a fall is costlier than catching a pendulum. Use a gantry or harness, keep the residual small, and expect fewer rounds.

## Side-by-side summary

| Piece | Cart-pole (course code) | Hexapod (starting point) | Verdict |
| --- | --- | --- | --- |
| Pipeline (model → env → train → evaluate → export → real) | As described above | Same steps | Same |
| Plant wrapper | `cartpole.py` imitates stepper, AS5600, delays | `hexapod.py` imitates servos, IMU, servo bus, delays | Same idea, new code |
| Physics model | 2 joints, no ground contact | Floating base, 18 joints, 6 foot contacts | Redesign |
| Control rate | 200 Hz | Policy about 50 Hz over a faster servo loop | Change |
| Action | 1 cart acceleration | 18 joint position offsets | Redesign |
| Observation | 5-6 numbers | About 60-70 numbers | Redesign |
| Reward | Stay upright and centered, smooth | Track commanded velocity, stable body, low power, no slip | Redesign |
| Termination | Fall angle, rail limit | Tilt, body contact, low height | Change |
| Randomization | Masses, friction, motor gain, delays, encoder zero, pushes | Same plus ground friction, servo offsets, battery, IMU, terrain | Extend |
| Algorithm | PPO (SB3), TD3+BC for residual | PPO on a GPU simulator, same residual idea | Same algorithm, new tooling |
| Parallel envs and time | 8 envs, 10-20 min on CPU | Thousands of envs, minutes to hours on GPU | Change |
| Symmetry | No-bias odd actor | Leg-swap mirroring by augmentation or loss | Same idea, new method |
| Policy size | 6-32-32-1, 1,313 weights | 128-512 units per layer, 10-100× larger | Change |
| Onboard compute | ESP32, float, `mlp.h` | ESP32-S3 with int8, or a Pi-class computer | Change |
| Export and test vectors | `nn_policy.h`, `NN_ID`, 20 vectors | Same format, larger arrays | Same |
| Sim-to-real | Bench fits, log fitting, residual RL | Same, plus contact and servo fitting; residual under a harness | Same workflow |

## Exercises

1. List every number in `CartPoleBalanceEnv._get_obs()` and say which firmware variable it comes from. Do the same for a hexapod design: which sensor provides each input, and at what rate?
2. The cart-pole uses `MirrorPolicy` for symmetry. Write the mirror map for a hexapod: which leg swaps with which, and which joint signs flip?
3. Write a hexapod `_reward()` with five terms. For each term, name the cart-pole term it replaces or say why there is none.
4. Estimate the weights in a 64-256-256-18 network and the multiply-adds per step. At 50 Hz, would it fit the ESP32 budget that runs the cart-pole's 1,313-weight network at 200 Hz?
5. Pick three parameters from the cart-pole's randomization table. For each, name the hexapod equivalent and a bench test that would measure it.
6. The residual network is bounded to 2 m/s² and starts at zero. Propose the equivalent bounds for a hexapod residual on joint targets, and a stop rule.

## Sources

- Course repository `cartpole_sim/`: `cartpole.py`, `instructor/cartpole_env.py`, `instructor/cartpole_swing_env.py`, `train_policy.py`, `mirror_policy.py`, `export_policy.py`, `firmware/cartpole_fw/mlp.h`, `evaluate_policy.py`, `fit_swing.py`
- Project files: `residual_rl/run_sheet.txt`, `nn_real_tests/v4_candidate/` (`cfg.py`, `ft.py`, README), `nn_swing_up/swing_net_E/cartpole_swing_env.py`
- [Training history (balance and swing-up)](https://claude.ai/artifact/93QGifaDBFMMQdfUTJbsot) and [residual RL handout](https://claude.ai/artifact/Xj1WzW4mmsszMMVMYPaV9X)
- Rudin et al., [Learning to Walk in Minutes Using Massively Parallel Deep Reinforcement Learning](https://ar5iv.labs.arxiv.org/html/2109.11978), CoRL 2021
- Zakka et al., [MuJoCo Playground](https://arxiv.org/html/2502.08844v1), 2025
