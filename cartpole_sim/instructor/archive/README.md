# Archive: how we got to v3 and swing net I

Every network that came before the current course versions, kept as a record. Nothing
here is used by the solved firmware. The current versions are:

| Role | Current version | Where |
|---|---|---|
| Balancing network | v3 (NN_ID 5f492800) | `../trained_example/` (copy of `../trained_friction_v3/`) |
| Swing-up network | swing net I (SW_W1[0][0] 3.57284285e-02) | `../trained_example/` (copy of `../trained_swing_I/`) |
| Settings | `THETA_TRIM -0.0171`, `SW_CATCH_OMEGA 1.5`, PID catch | `../firmware/cartpole_fw_solved/config.h` |

Each folder below keeps its own README.txt with the recipe and the full results. The
longer story, with plots, is in the handout "How the cart-pole RL training evolved" (section "Rebuilt pendulum:
from swing net E to swing net I" covers F to I).

## Balancing network: guide recipe to v3

| Step | Folder | NN_ID | Trained from | What changed | Result, and why it was replaced |
|---|---|---|---|---|---|
| 1 | `trained_example_original/` | cf3e7600 | scratch (guide recipe, placeholder model) | 5 inputs, mirror actor, pushes | Balanced the real cart, but swayed 7.6 mm at 0.4 Hz: the pivot sticks, and the network had never seen friction |
| 2 | `trained_integral/` | 5ba75e4c | scratch | 6th input int_x (needs fw 1.3.8) | Still swayed 7.1 mm on the real cart: the integral alone does not fix stiction |
| 3 | `trained_friction_experimental/` | ee61b01a | 2 | fine-tuned on stiff pivot friction, low exploration noise | Real sway 0.5 mm (fixed), but high jitter and only 3/20 pushes in sim |
| 4 | `trained_friction_v2/` | 0d5031b5 | 3 | W_JERK 2.0, wider delay spread | Real: the sway came back (7.6 mm at 0.40 Hz), kdx/kpx 0.52 |
| 5 | `../trained_friction_v3/` (current) | 5f492800 | 4 | gentler, rarer pushes; kdx/kpx 0.78 | Real 3 Dec: sway 0.97 mm, jitter 0.31, kick margin 6. Chosen 10 Dec as the course network. After the 16 Dec rebuild: sway 0.45 mm, unchanged weights |
| 6 | `trained_friction_v4/` | 4567f7f8 | 5 | W_JERK 50 to cut the jitter | Real 7 Dec: jitter 0.10 (PID level) but sway back to 6.3 mm. Not adopted |

`real_tests_balance/` holds the run sheet and `sway_jitter.py`, the script that scored the
real-cart runs of v2, v3 and v4 (copy it into `cartpole_sim/`, it imports `bench`).

## Swing-up network: placeholder to swing net I

Original pendulum (21 g at 303 mm, original pivot):

| Net | Folder | Trained from | What changed | Real cart-pole result |
|---|---|---|---|---|
| original | `trained_example_original/` (swing_*) | scratch, placeholder model | guide recipe, 3M steps | Over-pumped: passed the top at ~5 rad/s, never caught (sim 0/30 on the measured model) |
| A | `trained_swing_A/` (was measured_v1) | scratch, measured model | measured pendulum, pivot friction 1-4e-4 | Under-swung, steady ~20° short of upright: the real big swings lose ~5x the fitted damping |
| B | not kept | scratch | damping x1-8, energy target 1.03 | Rejected in sim (12/20 at x5) |
| C | `trained_swing_C/` (was measured_v3) | scratch, 5M steps | big-swing damping x3.5-7 | 9 Dec: first all-RL success (caught 2.84 s at 1.43 rad/s), but 129 mm of rail |
| D | `trained_swing_D/` | C | rail-margin penalty past 90 mm, catch bonus, still cart near the top | 1 of 2: one arrival stalled at 8.5° and v3 dropped it |
| E | `trained_swing_E/` | C | rail-margin term only | 1 of 1, caught at 1.48 rad/s, 112 mm. Course swing net 10-16 Dec. **Still the one to use on an original-pendulum cart** |

Rebuilt pendulum (16 Dec 2026: low-friction bearings, 20 g at 270 mm, l_e 241 mm). E
arrived about 1 % short of energy and v3 dropped it, so E was fine-tuned on
`../reference_model_new_pendulum/`:

| Net | Folder | Trained from | What changed | Real cart-pole result |
|---|---|---|---|---|
| F | `trained_swing_F/` | E | pivot damping around 2e-4 | Steady spin over the top at ~2.5 rad/s, never caught: the real pivot loses far less than 2e-4 |
| G | `trained_swing_G/` | F | damping 0.1-1.5 x 2e-4, over-energy penalty from 1.05 | Still spun. Root cause: E_TARGET 1.03 on the shorter pendulum crosses the top at ~1.56 rad/s, just over SW_CATCH_OMEGA 1.5. Caught with SW_CATCH_OMEGA 2.3 |
| H | `trained_swing_H/` | G | E_TARGET 1.01, rail margin from 75 mm | 2 of 2, but only with SW_CATCH_OMEGA 2.3 (arrives 2.0-2.2 rad/s) |
| I | `../trained_swing_I/` (current) | H | E_TARGET 1.00, -10 x max(0, E-1.01), damping 0-1e-4 | 2 of 2 with the default SW_CATCH_OMEGA 1.5: caught at 1.14 rad/s (PID) and 1.43 rad/s (v3), 32 / 60 mm after the catch |

The env copy and `ft_swing.py` in each folder reproduce that net. For F, G and H, train on
`../reference_model_new_pendulum/cartpole.xml` (the same model, apart from its header
comment, that was used at the time).

## Not in this archive

- The hand-written swing-up with `E_AIM` 1.15 (`swingup.h`), which worked on both
  pendulums with the PID catching, was a local config change and was never committed.
- Training logs and TensorBoard runs: not kept.
