# Residual RL for the Cartpole: Teaching a Correction on Real Data

Dec 9, 2026 · @Nino

## Why a residual

A residual policy keeps a working controller frozen and trains a small second network to add a correction on top of it, using data from the real cart-pole. Here the frozen controller is the v3 balancing network from Step 12, trained with PPO in the simulation. The correction is limited to ±2 m/s², so it can fine-tune v3 but cannot replace it.

The reason is the sim-to-real gap. v3 balances the real cart, but the real pivot has friction near upright that the simulation only roughly matches, and that shows up as a slow sway of the cart. Retraining v3 with PPO on the hardware would need about 41 s of balancing for every update and throws that data away afterwards. A residual trained off-policy reuses every logged step and needs only a few 2-minute runs.

The same idea works with any base controller. The base could be the LQR gains from the LQR handout or your PID. Only the base changes; the residual and its training stay the same.

## Acronyms and terms

| Term | Stands for | What it means here |
| --- | --- | --- |
| RL | Reinforcement learning | Learning to act by trial and error, guided by a reward after each step. |
| PPO | Proximal Policy Optimization | The on-policy algorithm that trained v3 in the simulation. It uses each batch of experience once, then discards it. |
| TD3 | Twin Delayed Deep Deterministic policy gradient | An off-policy actor-critic algorithm for continuous actions. It keeps old experience in a replay buffer and reuses it. |
| BC | Behavior cloning | Training a network to copy the actions seen in recorded data. |
| TD3+BC | TD3 plus a behavior-cloning term | TD3 whose actor is also pulled toward the actions in the data, so it does not stray far from what was tried on the cart (Fujimoto and Gu, 2021). |
| LQR | Linear-quadratic regulator | The optimal linear state-feedback controller from the LQR handout. Another possible base controller. |
| PID | Proportional-integral-derivative | The classical controller from the PID guide. Another possible base controller. |
| Sim-to-real gap |  | The difference between how a controller behaves in the simulation and on the real hardware. |
| Base policy |  | The frozen controller the residual corrects. Here, the v3 network. |
| Residual |  | The small network that adds a correction to the base policy's command. |
| Actor |  | The network that chooses actions. In this setup the actor is the residual. |
| Critic |  | A network that predicts the future reward of taking an action in a state. TD3 trains two and uses the smaller prediction. |
| Target network |  | A slowly updated copy of the actor or critic, used to compute stable training targets. |
| Replay buffer |  | The stored list of transitions (observation, action, reward, next observation, done) that training samples from. |
| Off-policy |  | Able to learn from data collected by an earlier version of the policy. TD3 is off-policy; PPO is not. |
| Episode |  | One run from arming the pendulum until it falls or time runs out. |
| α (alpha) |  | The TD3+BC weight that sets how strongly the residual follows the critic versus the data. |
| γ (gamma) |  | The discount factor. 0.99 at 5 ms steps means the critic looks about 0.5 s ahead. |
| RMS | Root mean square | The typical size of a signal, used here for the residual's size and for jitter. |
| ESP32 |  | The microcontroller that runs the firmware at 200 Hz. |

## Block diagram

*Diagram: Only the residual learns; the v3 network stays frozen (residual RL · control loop on the cart and training loop on the PC)*

The top half runs every 5 ms on the cart: v3 and the residual both read the same observation, and their scaled outputs are added and clamped into one acceleration command. The bottom half runs on the PC between 2-minute runs. The log becomes transitions, training updates the residual, and the new residual is uploaded for the next run. Only the highlighted boxes change during training.

## The residual network

The residual sees exactly what v3 sees and outputs one number between −1 and 1. The firmware scales it by RES\_A\_MAX = 2 m/s² and adds it to v3's command, which v3 scales by A\_MAX = 15 m/s²:

```latex
a = 15\,\pi_{\text{base}}(o) + 2\,\big(\pi_{\text{res}}(o) + n\big), \qquad |a| \le 15\ \text{m/s}^2
```

Here o is the observation, π\_base is v3, π\_res is the residual, and n is exploration noise. The noise is used only while collecting training data.

| Part | Value |
| --- | --- |
| Inputs (6) | x, v, θ, ω, the previous applied action a / 15, and the integral of x. Same scaling as v3. |
| Hidden layers | 2 layers of 16 units, tanh |
| Output | 1 unit, tanh, so −1 to 1 |
| Most it can change the command | ±2 m/s² |
| Start value | Last layer set to zero, so the output is exactly 0 |
| Where it runs | residual.h in firmware 1.4.1, after v3 in the same 5 ms step |

The zero start matters. In round 1 the cart runs plain v3, so the first real data is safe and shows exactly how v3 behaves on the hardware. Note that v3's "previous action" input is the total applied command, residual included, so the two networks stay consistent.

## Reward

The reward is the one v3 was trained with, with one weight raised so the slow sway costs more. With a the applied command divided by 15:

```latex
r = 1 - 0.5\left(\frac{\theta}{0.2}\right)^2 - w_c\left(\frac{x}{0.1}\right)^2 - 0.05\,a^2 - 2\,(a - a_{\text{prev}})^2
```

| Term | Weight | Goal |
| --- | --- | --- |
| +1 per step | 1 | Stay up |
| (θ / 0.2 rad)² | 0.5 | Stay upright |
| (x / 0.1 m)² | w\_c = 1.0 (v3 used 0.3) | Stay near the center, so less sway |
| a² | 0.05 | Use little effort |
| (a − a\_prev)² | 2.0 | Change the command smoothly, so less jitter |
| Fall or soft limit | −10, episode ends | Never fall |

On the real cart the reward is not measured by any sensor. It is computed afterwards on the PC from the logged x, θ and commands.

## Training

Training runs in two stages: a one-time warm-up in the simulation, then 5 to 10 short rounds on the real cart. All the learning happens on the PC. The cart only runs the current residual and logs what happened.

### Stage 1: warm-up in the simulation (once, about 4 minutes)

`train_residual.py init` runs v3 plus the residual in the simulation for 100,000 steps (about 8 minutes of simulated time). The simulation uses the delays and pivot friction measured on the real cart, randomized slightly each episode, with kicks of 2 to 5 m/s² every 3 to 6 s. TD3 trains as it goes. The point is a critic that already knows roughly which states and actions lead to good reward. At the end the residual is reset to zero, and the critic and the simulated data are kept.

### Stage 2: rounds on the real cart (each about 3 to 4 minutes)

1. **Collect.** `cart_residual.py collect` uploads the residual and runs it for 120 s with exploration noise of 0.5 m/s² and kicks every 3 to 6 s. If the pendulum falls, catch it and lift it again; every armed stretch is kept.
2. **Convert.** `res_logs.py` turns each pair of consecutive log rows into one transition: observation, residual action (noise included), reward, next observation, and whether it fell.
3. **Train.** `train_residual.py round` adds the transitions to the real replay buffer and runs 5,000 updates. The first 1,000 train only the critic, so it adjusts to the real data before the residual moves.
4. **Export.** The new residual is saved as `round_N.json` and `residual.json`, ready for the next collect.

### Mixing simulated and real data

Every batch of 256 transitions is part simulated, part real. The real share starts at 50% in round 1 and grows by 10% each round, up to 90%. Early on there is little real data, and the simulated data keeps the critic sensible. Later the real data dominates.

### One TD3+BC update

The critic learns to predict reward-to-go. Its target uses the smaller of two critics and a noisy target action, which keeps it from overestimating:

```latex
y = r + \gamma\,(1 - d)\,\min_{i=1,2} Q'_i\big(o',\ \pi'_{\text{res}}(o') + \epsilon\big)
```

Every second update the residual (the actor) is trained to maximize the critic while staying close to the action a that was actually taken in the data:

```latex
L_{\text{actor}} = -\,\alpha\,\frac{Q(o, \pi_{\text{res}}(o))}{\text{mean}\,|Q|} + \big(\pi_{\text{res}}(o) - a\big)^2
```

The first term says "do what the critic thinks is best." The second term is the behavior-cloning pull back toward the data. Dividing by the mean size of Q keeps α meaning the same whatever the reward scale. Without the second term the residual chases the critic's mistakes into actions never tried on the cart, and the cart falls.

| α | What happened in the simulated test |
| --- | --- |
| 2.5 | Safe, but the residual barely changed (sway 7.5 to 7.1 mm) |
| 10 (default) | Sway 7.5 to 5.4 mm, no falls, 10 of 10 kick runs survived |
| 30 | Falls rose every round (1, 2, then 10); sway grew to 14 mm |
| No BC term (plain TD3) | Unstable, like α = 30 |

| Setting | Value |
| --- | --- |
| Discount γ | 0.99 (about 0.5 s horizon) |
| Learning rates | actor 1e-4, critic 3e-4 |
| Critics | 2, each 64 × 64 ReLU |
| Target smoothing τ | 0.005 |
| Target action noise | 0.2, clipped to 0.5 (residual units) |
| Actor update | every 2nd critic update |
| Updates per round | 5,000 (first 1,000 critic only) |

## Deploying and scoring

A residual is deployed by uploading its weights over the serial link; nothing is reflashed. The firmware (1.4.1, with v3's `nn_policy.h`) is flashed once, and behaves exactly like the previous firmware until a residual is switched on.

1. **Upload.** `cart_residual.py` sends the weights and checks them against a checksum (res\_id) computed on the PC.
2. **Score without noise.** `cart_residual.py score` runs a quiet hold and a kick ladder, the same tests as `compare_controllers.py`. Run it once with `--weights none` to get v3's baseline.
3. **Compare.** `compare_controllers.py --report` lists sway (mm), 5 to 20 Hz jitter, and kick margin (the largest kick it survives) for v3 alone and for each round. Earlier v3 figures: 0.97 mm sway, 0.31 jitter, 6 m/s² kick margin.
4. **Keep the best round.** Every `round_N.json` is saved, so you can always go back.

The command `{"cmd":"res","on":0}`, or `cart_residual.py off`, returns to v3 alone at any time.

**Stop a round and go back one if:**

- it falls more often than v3 alone did in round 1, or the kick margin drops. Start the next run with a lower α.
- the residual's RMS on the real states passes about 1 m/s². At that size it is no longer a correction. `train_residual.py round` prints this number after each round.

## Results so far and exercises

The method has only been tested in simulation so far. A simulated cart with extra pivot friction (5e-4 N·m, where v3 sways 7.5 mm) stood in for the real one. After 5 rounds of 2 minutes at α = 10, the sway dropped to 5.4 mm with no falls. Jitter did not improve (0.20 to 0.23 m/s²), because the reward weights it lightly. The firmware's residual matches the Python version to 4e-7. No run on the real cart has been done yet.

### Exercises

1. Why must the residual start at exactly zero? What could happen in round 1 if it started with random weights?
2. The residual can change the command by at most ±2 m/s², and v3 by up to ±15. What kinds of mistakes can the residual fix, and which can it not?
3. PPO needs about 41 s of fresh balancing per update and then throws the data away. TD3 keeps every step. Explain why that matters when each real run takes a person catching the pendulum.
4. In the TD3+BC actor loss, what happens as α goes to 0? As α gets very large? Compare with the α table above.
5. γ = 0.99 gives the critic a horizon of about 0.5 s, but one sway cycle takes 1.5 to 2.5 s. Why might that make sway hard to learn?
6. Jitter did not improve. Which reward weight would you change, and what could go wrong if you raise it too far?
7. Replace v3 with your LQR gains as the base. What has to change in the residual, the reward and the training, and what stays the same?

### Sources

- Fujimoto and Gu, 2021, [A Minimalist Approach to Offline Reinforcement Learning](https://arxiv.org/abs/2106.06860) (TD3+BC)
- Fujimoto, van Hoof and Meger, 2018, [Addressing Function Approximation Error in Actor-Critic Methods](https://arxiv.org/abs/1802.09477) (TD3)
- Ankile et al., 2025, Residual Off-Policy RL for Finetuning Behavior Cloning Policies
- Course files: `residual_rl/` tools and run sheet, `res_common.py`, `train_residual.py`, firmware `residual.h`; Step 12 RL guide.
