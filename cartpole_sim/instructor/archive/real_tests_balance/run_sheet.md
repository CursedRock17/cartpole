# Real cart-pole tests: friction networks v2 and v3

Goal: measure slow sway and 5-20 Hz jitter of `trained_friction_v2` (0d5031b5) and
`trained_friction_v3` (5f492800) on the real cart, and compare them with what we already have.

| Controller | Sway (mm RMS) | Jitter 5-20 Hz (m/s²) | Kick margin |
|---|---|---|---|
| PID, kix 0.15 (3 Dec: 0.60 / 0.10) | 0.6 | 0.10 | 8 m/s² |
| trained_friction_experimental | 0.5 | 0.46 | ? |
| trained_example | 7.6 | 0.25-0.29 | ? |
| **v2** (sim: 1.7 mm, 0.25) | **7.6** (0.40 Hz) | **0.30** | **8 m/s²** (fell to the rail at 10) |
| **v3** (sim: 1.7 mm, 0.25, gentler) | **0.97** (no 0.4 Hz sway; same-day PID 0.85) | **0.31** | **6 m/s²** (rail on the second 8) |
| **v4** (sim: 6.7 mm, 0.09; W_JERK 50) | **6.3** (peak 0.72 Hz) | **0.10** | not run |

Both need firmware 1.3.9. All commands run from `cartpole_sim/`, port COM5.

## 0. Same-day PID reference (once, about 1 minute)

Pivot friction and the trim drift from day to day, so one PID run today makes the
comparison fair.

    python run_real_controller.py --port COM5 --mode pid --seconds 30

## 1. For each network (v2 first, then v3)

1. **Load it.** Copy `instructor/trained_friction_vN/nn_policy.h` into the sketch folder you
   flash, and `instructor/trained_friction_vN/policy_weights.npz` into `cartpole_sim/`.
   Flash. At startup the board prints its NN_ID: 0d5031b5 for v2, 5f492800 for v3.
2. **Shadow check** (the PID drives, the network only computes):

       python run_real_controller.py --port COM5 --mode pid --shadow
       python check_shadow.py logs/pid_real_<time>.csv

   It should PASS, and the script prints the zero error. If `run_real_controller.py`
   warns that the board's network differs from `policy_weights.npz`, the copy in
   step 1 went wrong.
3. **30 s balance run:**

       python run_real_controller.py --port COM5 --mode nn --seconds 30

4. **Kick ladder:**

       python compare_controllers.py --port COM5 --only nn

   Ending the ladder with a fall is expected; that kick size sets the margin.
5. **Sway and jitter** (copy `sway_jitter.py` from this folder into `cartpole_sim/`):

       python sway_jitter.py logs/nn_real_<time>.csv logs/pid_real_<time>.csv

   It measures sway and jitter the same way `score.py` does in simulation.

Afterwards, put back the network you want on the board (`trained_example` is the one in the
solved firmware).

## 2. What to send back

- The terminal output of steps 2-5 for each network, and of the PID run.
- The files in `logs/`: the `nn_real_*.csv` and `pid_real_*.csv` logs, the `compare_real_*.json`
  files, and `compare_controllers.png` and `shadow.png` if you have them.
- Anything you noticed by eye or ear, such as buzzing or creeping to one side.

With these I'll fill in the table, compare the networks with the experimental network and the PID,
and recommend which network should become the course's `trained_example`.
