# Cart-pole module

Course material for the cart-pole module of the robotics class: simulation (MuJoCo),
model verification, PID and reinforcement learning, sim-to-real, on an ESP32 cart-pole.

| Folder | What it is |
|---|---|
| `cartpole_sim/` | What students get: the Python code, the firmware, and the PDF guides in `documents/`. `instructor/` holds the solutions and the trained example networks. |
| `handouts/` | The course handouts that go with the PDF guides, as PDF and Markdown (exported from their Claude Docs). |
| `analysis/` | Instructor analyses behind the handouts, with their scripts and figures (e.g. `pole_locations/`: how the 16 Dec 2026 pendulum rebuild moves the open- and closed-loop poles). |
| `docs_build/` | The scripts that build or edit the PDFs in `cartpole_sim/documents/` (reportlab and PyMuPDF). |
| `RECOMMENDED.md` | Which network, firmware and settings to use on the real cart-pole (v3 + swing net I since 17 Dec 2026). Earlier versions are in `cartpole_sim/instructor/archive/`. |
| `PROJECT_BRIEF.md` | The state of the project, its conventions, key decisions and open threads. Start here. |

The student download is the `cartpole_sim/` folder zipped. Keep `instructor/` out of what
students receive.

## Table of contents

The course has 19 documents: 11 PDF guides in `cartpole_sim/documents/` and 8 handouts, listed in course order, with the optional moving base last. Handouts are in `handouts/`, as PDF and Markdown (*Measuring a moving base* only as Markdown so far). Each heading below is one document, and the items under it are its sections. PDF page numbers are in parentheses, counting the cover as page 1.

### 1. Cart-Pole Student Guide, steps 1 to 14

PDF, `cartpole_student_guide.pdf`, 17 pages

- Step 1: The plan, course map and box conventions (1)
- Step 2: The physical system (2)
- Step 3: Set up VS Code (3)
- Step 4: Build the model (4)
  - 4.1 Kinematics (4)
  - 4.2 Agree on directions (5)
  - 4.3 Joints and the fixed frame (5)
  - 4.4 The cart (7)
  - 4.5 The pendulum (8)
  - 4.6 The motor (9)
  - 4.7 The sensors (10)
- Step 5: Build the scene (11)
- Step 6: View the model (11)
- Step 7: Move the cart with code (12)
  - 7.1 The CartPole class (12)
  - 7.2 Make it move (13)
- Step 8: Build the real cart-pole, pointer to the Build Guide (14)
- Step 9: Simulation versus reality (15)
- Steps 10 to 14: pointers to their own guides (16 to 17)

### 2. Step 8: Cart-Pole Build Guide

PDF, `cartpole_build_guide.pdf`, 11 pages

- 8.1 Bill of materials (2)
- 8.2 Mechanical assembly (3)
- 8.3 Wiring (3)
- 8.4 Configure and flash the firmware (4)
- 8.5 Talk to it from Python (6)
- 8.6 Calibrate directions and zeros (8)
- 8.7 Homing with StallGuard (9)
- 8.8 First moves (10)
- 8.9 What’s next (11)

### 3. Inside the Firmware, cartpole_fw 1.3.7

PDF, `cartpole_firmware_reference.pdf`, 10 pages; reference for steps 8 to 14

- The big picture (1)
- The files (2)
- Startup: setup() (2)
- The 200 Hz loop: loop() (3)
- One control step: controlStep() (3)
- Safety checks (4)
- Modes (4)
- The controllers (6)
- Running the networks: mlp.h (6)
- Swing-up and the handover (6)
- Homing: homeStep() (7)
- The pendulum encoder (8)
- Talking to it: commands and telemetry fields (8)
- config.h (9)
- If you change the firmware (9)
- Function index (9)

### 4. Monitoring the cart-pole from Matlab

Course handout, *Monitoring the cart-pole from Matlab*, 10 Dec 2026; `handouts/matlab_monitoring.pdf` (and `.md`); goes with step 8 onward

- Overview
- The serial protocol
  - Commands (PC to cart)
  - Telemetry (cart to PC)
- Connecting from Matlab
- Live monitoring
- Sending commands and running a controller
  - A balancing run
  - Commands during a recording
- Saving and reading logs
- Troubleshooting
- Exercises

### 5. Updating the pendulum bearings

Course handout, *Updating the pendulum bearings*, 16 Dec 2026; `handouts/pendulum_bearings.pdf` (and `.md`); goes with steps 8 and 10

- The pivot today
- Diagnose first: bearings or air?
- Choosing bearings
- Swap procedure
- Re-measure pivot friction
- Update the model and controllers
- Checklist

### 6. Step 10: Cart-Pole Model Verification

PDF, `cartpole_model_verification.pdf`, 12 pages

- 10.1 Choosing what to measure (1)
- 10.2 Static measurements (2)
  - 10.2.1 Pulley radius (2)
  - 10.2.2 Rail travel (2)
  - 10.2.3 Cart mass (3)
  - 10.2.4 Pendulum masses, part by part (3)
  - 10.2.5 Where the masses are (4)
  - 10.2.6 Lengths and positions (4)
  - 10.2.7 Motor (5)
  - 10.2.8 Putting the measurements into the model (5)
- 10.3 Dynamic tests (6)
  - 10.3.1 Free swing: pendulum inertia and pivot friction (6)
  - 10.3.2 How hard can it push? The force budget (8)
  - 10.3.3 Speed steps: the whole system (10)
- 10.4 When you are done (12)

### 7. Steps 10 and 13: Is the Simulation Right?

PDF, `cartpole_sim_to_real.pdf`, 7 pages

- The ladder of tests (1)
- What goes where (2)
- Sensor noise (2)
- Delay (3)
- Frequency test (3)
- Reading the misses (5)
- The closed loop (5)
- When are the practical limits reached? (6)
- Longer rails: what the simulation says (7)

### 8. Step 11: Balancing the Cart-Pole with PID

PDF, `cartpole_pid_guide.pdf`, 14 pages

- 11.1 Why it falls (1)
- 11.2 The controller (4)
- 11.3 The angle loop (6)
- 11.4 The position loop (7)
- 11.5 Tuning in simulation (9)
  - 11.5.1 Write step() (9)
  - 11.5.2 Tune one loop at a time (10)
  - 11.5.3 Make it robust (11)
- 11.6 Running it on the real cart-pole (12)
  - 11.6.1 Port step() to the firmware (12)
  - 11.6.2 Before every session (13)
  - 11.6.3 Arm it and run (13)
  - 11.6.4 Test plan (13)

### 9. Step 11: Writing step(), a Walkthrough

PDF, `cartpole_pid_step_walkthrough.pdf`, 7 pages; companion to section 11.5.1

- How step() works (1)
- The algorithm in plain words (2)
- An example (2)
- Integrating with samples (4)
- Why the clamps (5)
- TODO 1: the position loop (5)
- TODO 2: the angle loop (6)
- TODO 3: the speed command (6)
- Check it with numbers (7)

### 10. LQR for the Cartpole: From Theory to Gains

Course handout, *LQR for the Cartpole: From Theory to Gains*, 5 Dec 2026; `handouts/lqr_theory_to_gains.pdf` (and `.md`); goes with step 11

- Overview
- Part 1: LQR in general
  - From the system to ẋ = Ax + Bu
  - State space: everything in one vector
  - The cost: what “good” means
  - The answer: the Riccati equation and the gain K
  - A one-state example you can do by hand
  - Tuning intuition
- Part 2: the cart-pole as a state-space model
  - State and conventions
  - Why acceleration is the input
  - The nonlinear pendulum equation
  - Linearizing about upright
- Choosing Q and R, and computing K
  - A starting point that already exists: the Step 12 reward
  - Computing K in Python
  - Reading the gains
  - How the gains move with R
  - Where are the derivative and integral terms?
  - Why constant disturbances leave an offset
  - LQI: adding an integral of cart position
  - Using the integral safely
- Running LQR on the real cart-pole
  - The code is a four-term sum
  - Where the guarantees stop
  - A safe order of work
- How LQR compares with the course’s PID and RL controllers
  - The Step 11 PID is already state feedback
  - The Step 12 reward is an LQR cost with extras
  - When to use which
- Exercises
- Further reading

### 11. Step 12: Teaching a Network to Balance

PDF, `cartpole_rl_guide.pdf`, 13 pages

- 12.1 What is reinforcement learning? (1)
  - 12.1.1 The whole process at a glance (2)
- 12.2 Observations: what the agent sees (3)
- 12.3 Actions: what the agent does (4)
- 12.4 Reward: what counts as doing well (5)
- 12.5 The policy: a neural network as the controller (6)
- 12.6 The training environment (7)
- 12.7 Domain randomization (8)
- 12.8 The learning algorithm: PPO (8)
  - 12.8.1 Watching it learn (9)
- 12.9 How do you know it is done? (10)
- 12.10 When training goes wrong (12)
- 12.11 Why the network trains in the simulation (13)
- 12.12 Further reading (13)

### 12. Step 12: When the Network Won’t Learn

PDF, `cartpole_rl_troubleshooting.pdf`, 5 pages

- Check the environment before training (1)
- Reward mistakes, and why they fail (2)
- Read the training numbers (3)
- What to change (4)
- When it trains, but fails later (5)

### 13. Cart-pole RL training setup

Course handout, *Cart-pole RL training setup, and adapting it to a walking hexapod*, 10 Dec 2026; `handouts/rl_training_setup_hexapod.pdf` (and `.md`); goes with steps 12 and 13

- Overview
- The pipeline at a glance
- The simulated environment
- Domain randomization
- Training with Stable-Baselines3
- Export to firmware
- Sim-to-real
- Exercises
- Sources

### 14. How the cart-pole RL training evolved

Course handout, *How the cart-pole RL training evolved*, 10 Dec 2026, updated 17 Dec 2026; `handouts/rl_training_history.pdf` (and `.md`); goes with steps 12 to 14

- Overview
- Starting point: the guide recipes
  - Balance (RL guide, Step 12)
  - Swing-up (swing-up challenge, Step 14.9)
- Balance network: from trained_example to v3
  - trained_example (guide recipe): slow sway
  - trained_integral: add an integral input
  - trained_friction_experimental: train where the pivot sticks
  - v2: smooth it out
  - v3: gentler training pushes, the working balancer
  - v4: a jitter fix that brought the sway back
- Swing-up network: from the placeholder to swing net E
  - Course network (placeholder pendulum): over-spin
  - measured_v1: right pendulum, still short
  - measured_v2: too wide a damping range
  - Swing net C (folder measured_v3): first all-RL success
  - Swing net D: too many new terms
  - Swing net E: one targeted term, the working swing-up
- Rebuilt pendulum: from swing net E to swing net I
- Lessons and exercises

### 15. Step 13: Running the Trained Network on the Real Cart-Pole

PDF, `cartpole_rl_deploy_guide.pdf`, 12 pages

- 13.1 Where everything runs (2)
- 13.2 The PC versus the ESP32: what really changes (3)
- 13.3 Quantized weights? (4)
- 13.4 Export the network (5)
- 13.5 Check the C code on your PC (6)
- 13.6 Build and flash (6)
- 13.7 The shadow test (7)
- 13.8 Let it drive (8)
- 13.9 Compare the two controllers (9)
- 13.10 When it works in simulation but not for real (10)
- 13.11 Questions to discuss (12)

### 16. Closing the cart-pole sim-to-real gap

Course handout, *Closing the cart-pole sim-to-real gap*, 3 Dec 2026; `handouts/sim_to_real_gap.pdf` (and `.md`); goes with step 13

- Where the gap is now
- Training further on real data
- Other ways to close the gap
- Recommended path
- Sources

### 17. Residual RL for the Cartpole: Teaching a Correction on Real Data

Course handout, *Residual RL for the Cartpole: Teaching a Correction on Real Data*, 9 Dec 2026; `handouts/residual_rl.pdf` (and `.md`); goes with step 13

- Why a residual
- Acronyms and terms
- Block diagram
- The residual network
- Reward
- Training
  - Stage 1: warm-up in the simulation
  - Stage 2: rounds on the real cart
  - Mixing simulated and real data
  - One TD3+BC update
- Deploying and scoring
- Results so far and exercises

### 18. Step 14: Challenge: Swing It Up

PDF, `cartpole_swingup_challenge.pdf`, 10 pages

- 14.1 The task (1)
- 14.2 What is already done for you (2)
- 14.3 The physics you need (3)
- 14.4 The catch (4)
- 14.5 Ways to attack it (4)
- 14.6 Taking it to the real cart-pole (5)
- 14.7 What to hand in (6)
- 14.8 Going further (6)
- 14.9 The RL track: a network swings it up (7)
  - 14.9.1 What is different from Step 12 (7)
  - 14.9.2 Write the reward (7)
  - 14.9.3 Train it and check it in the simulation (8)
  - 14.9.4 Run it on the real cart-pole (9; repeated on 10)
  - 14.9.5 Catch with the balancing network (9; repeated on 10)

The swing-up PDF prints 14.9.4 and 14.9.5 twice, on pages 9 and 10, with different catch results (48 of 50 versus 40 of 50). One version should be removed.

### 19. Measuring a moving base

Course handout, *Measuring a moving base*, 22 Dec 2026; [`handouts/base_imu.md`](handouts/base_imu.md); optional, goes with step 8 onward

- Wire it
- Mount it
- Check it
- Measure the motion
- What the cam does to the board
- Exercises

### Appendix A. Adapting the RL training setup to a walking hexapod

Part of the course handout *Cart-pole RL training setup, and adapting it to a walking hexapod* (10 Dec 2026); optional extension to steps 12 and 13

- Hexapod: what stays the same
- Hexapod: what must change
- Side-by-side summary

## Index

Each entry gives the main pages where a topic is explained, not every mention. Page numbers are PDF pages; handouts are cited by title.

**A**

- A_MAX (acceleration limit): PID Guide, p. 9; step() Walkthrough, p. 5; Inside the Firmware, p. 9; RL Deploy Guide, p. 10
- Actions, RL: RL Guide, p. 4
- Arduino IDE: Build Guide, pp. 4 to 6; RL Deploy Guide, p. 6
- AS5600 encoder: Student Guide, p. 10; Build Guide, pp. 2 to 5; Inside the Firmware, p. 8

**B**

- Bearings, pendulum pivot: *Updating the pendulum bearings* (handout)
- Bill of materials: Build Guide, p. 2

**C**

- Calibrating directions and zeros: Build Guide, p. 8
- cartpole.xml: Student Guide, pp. 5, 8, 10 to 11; Model Verification, p. 5; Is the Simulation Right?, p. 2
- CartPole class: Student Guide, p. 12
- Catch after swing-up: Swing It Up, pp. 4, 9; Inside the Firmware, pp. 6 to 7
- catchable(): Inside the Firmware, p. 7; Swing It Up, p. 8
- check_env.py: When the Network Won't Learn, p. 1; RL Guide, p. 12
- Clamps and limits in the PID: step() Walkthrough, p. 5
- compare_controllers.py: RL Deploy Guide, p. 9; Is the Simulation Right?, p. 5
- config.h: Build Guide, p. 4; Inside the Firmware, p. 9; Model Verification, p. 12; Is the Simulation Right?, p. 2
- controlStep(): Inside the Firmware, p. 3

**D**

- Delay, sensor and command: Is the Simulation Right?, p. 3
- Domain randomization: RL Guide, p. 8; Swing It Up, p. 7

**E**

- Energy, swing-up: Swing It Up, p. 3
- Exporting the network: RL Deploy Guide, p. 5

**F**

- Fine-tuning on real data: *Closing the cart-pole sim-to-real gap* (handout); *Residual RL for the Cartpole: Teaching a Correction on Real Data* (handout)
- Firmware files: Inside the Firmware, p. 2
- Firmware modes: Inside the Firmware, p. 4
- fit_frequency.py: Is the Simulation Right?, pp. 3 to 4
- fit_stall.py: Model Verification, p. 9
- fit_swing.py: Model Verification, pp. 6 to 8
- Force budget: Model Verification, p. 8
- Free swing test: Model Verification, p. 6
- Frequency test: Is the Simulation Right?, pp. 3 to 5
- frictionloss: Student Guide, pp. 7 to 8; Model Verification, pp. 7 to 8

**H**

- Handover, swing-up to balance: Inside the Firmware, p. 6; Swing It Up, p. 4
- Hexapod, adapting the training: [Appendix A](#appendix-a-adapting-the-rl-training-setup-to-a-walking-hexapod)
- Homing: Build Guide, p. 9; Inside the Firmware, p. 7

**I**

- IMU (MPU-6050) on the board: *Measuring a moving base* (handout)
- Inertia, pendulum: Student Guide, p. 8; Model Verification, pp. 4 to 6
- Integral term: PID Guide, p. 7; step() Walkthrough, p. 4

**J**

- Jitter: Is the Simulation Right?, p. 6

**K**

- Kick ladder: RL Deploy Guide, pp. 9 to 10; Is the Simulation Right?, pp. 5 to 6

**L**

- Longer rails: Is the Simulation Right?, p. 7
- loop(), 200 Hz: Inside the Firmware, p. 3
- LQR and LQI: *LQR for the Cartpole: From Theory to Gains* (handout)

**M**

- Masses, measuring: Model Verification, pp. 3 to 4
- Matlab tools: *Monitoring the cart-pole from Matlab* (handout)
- mlp.h: Inside the Firmware, p. 6; RL Deploy Guide, p. 5
- Motor model: Student Guide, p. 9; Model Verification, p. 5
- Moving base: *Measuring a moving base* (handout)
- MuJoCo: Student Guide, pp. 4 to 11

**N**

- Neural network policy: RL Guide, p. 6
- nn_policy.h: Inside the Firmware, p. 6; RL Deploy Guide, pp. 5 to 6
- nn_swing.h: Inside the Firmware, p. 6; Swing It Up, pp. 8 to 9
- Noise, sensor: Is the Simulation Right?, p. 2

**O**

- Observations, RL: RL Guide, p. 3

**P**

- PID angle loop: PID Guide, p. 6; step() Walkthrough, p. 6
- PID position loop: PID Guide, p. 7; step() Walkthrough, p. 5
- pid_balance.py: PID Guide, p. 9; step() Walkthrough, p. 1
- Pivot friction: Model Verification, pp. 6 to 8; Is the Simulation Right?, p. 2
- PPO: RL Guide, pp. 8 to 9
- Pulley radius: Model Verification, p. 2

**Q**

- Quantized weights: RL Deploy Guide, p. 4

**R**

- Rail travel: Model Verification, p. 2
- read_training.py: When the Network Won't Learn, p. 3
- real_cartpole.py: Build Guide, pp. 6 to 8
- Residual RL: *Residual RL for the Cartpole: Teaching a Correction on Real Data* (handout)
- Reward: RL Guide, p. 5; When the Network Won't Learn, p. 2; Swing It Up, p. 7
- Reward history: *How the cart-pole RL training evolved* (handout)

**S**

- Safety checks: Inside the Firmware, p. 4
- SENSOR_DELAY and COMMAND_DELAY: Is the Simulation Right?, pp. 2 to 3
- Shadow test: RL Deploy Guide, p. 7
- Soft limit: PID Guide, p. 9; Swing It Up, p. 4
- Speed steps: Model Verification, p. 10
- StallGuard: Build Guide, p. 9; Inside the Firmware, p. 7
- step(), PID: PID Guide, p. 9; step() Walkthrough, pp. 1 to 7
- Swing-up: Swing It Up, pp. 1 to 10; Inside the Firmware, p. 6
- swingup.h: Inside the Firmware, p. 6; Swing It Up, p. 2
- Sway: PID Guide, p. 14

**T**

- Telemetry fields: Build Guide, p. 6; Inside the Firmware, p. 8
- test_noise.py: Is the Simulation Right?, p. 2
- THETA_TRIM: Inside the Firmware, p. 9; RL Deploy Guide, p. 7; Is the Simulation Right?, pp. 2 to 3
- TMC2209 driver: Build Guide, pp. 2 to 5
- Training, knowing when it is done: RL Guide, p. 10
- Training problems: RL Guide, p. 12; When the Network Won't Learn, pp. 1 to 5

**V**

- V_MAX: PID Guide, p. 9; step() Walkthrough, p. 5; Inside the Firmware, p. 9
- VS Code setup: Student Guide, p. 3

**W**

- Wiring: Build Guide, p. 3

**Z**

- Zero error, encoder: RL Deploy Guide, p. 7; Is the Simulation Right?, pp. 1 to 2
