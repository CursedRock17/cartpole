# Recommended versions

Which network, controller, firmware and settings to use on the real cart-pole, and
where each one lives. Updated 17 Dec 2026. Everything below is in `main`.

## Current reference cart-pole (rebuilt 16 Dec 2026)

The pendulum was rebuilt on 16 Dec 2026: low-friction ball bearings in the pivot,
and a new end mass of 20 g at 270 mm from the pivot (was 21 g at 303 mm).

| Role | Version | NN_ID / first weight | Where | Real-cart result |
|---|---|---|---|---|
| Balancing network | **v3** | 5f492800 | `instructor/trained_example/` (recipe: `trained_friction_v3/`) | 16 Dec: sway ~0.45 mm, jitter 0.37 m/s² |
| Swing-up network | **swing net I** | SW_W1[0][0] = 3.57284285e-02 | `instructor/trained_example/` (recipe: `trained_swing_I/`) | 2 of 2: caught at 1.1-1.4 rad/s, ≤ 60 mm after the catch |
| Catcher for `nnswing` | **PID** (the default); v3 (`nnswing nn`) also works | | solved `balance_pid.h` | PID: 32 mm after the catch; v3: 60 mm |
| Solved firmware | 1.4.1 | | `instructor/firmware/cartpole_fw_solved/` (v3 + I) | in use on the board |
| Simulation model | | | `instructor/reference_model_new_pendulum/` | period 0.9851 s vs measured 0.9856 s |
| Hand-written swing-up | `swingup.h` with `E_AIM` 1.15, PID catching | | not in the repo (the repo has `E_AIM` 1.04) | 16 Dec: caught at 7.5 s, balanced |

`config.h` settings for this cart-pole (already set in the solved firmware):

| Setting | Value | Note |
|---|---|---|
| `THETA_TRIM` | `-0.0171f` | measured 16 Dec after the rebuild (was 0.0470 before it); redo after any reassembly |
| `SW_CATCH_OMEGA` | `1.5f` | the default; swing net H needed 2.3, swing net I does not |

## A cart-pole with the original pendulum

For a cart-pole built like `instructor/reference_model/` (ball 21 g at 303 mm,
original pivot):

| Role | Version | Where | Real-cart result |
|---|---|---|---|
| Balancing network | v3 (5f492800) | `instructor/trained_example/` | 3 Dec: sway 0.97 mm, jitter 0.31 |
| Swing-up network | swing net E | `instructor/archive/trained_swing_E/` (copy its `nn_swing.h` into the sketch) | 9 Dec: 1 of 1, caught at 1.48 rad/s |
| Hand-written swing-up | `E_AIM` 1.15, v3 or PID catching | not in the repo | 9 Dec: caught at 8.1 s |

Swing net I is tuned for the low-friction pivot: on a stiffer pivot it runs out of
energy before the top.

## Earlier versions

All in `cartpole_sim/instructor/archive/`, with `archive/README.md` explaining how
each one led to the next:

- Balancing: `trained_example_original` (cf3e7600), `trained_integral` (5ba75e4c),
  `trained_friction_experimental` (ee61b01a), `trained_friction_v2` (0d5031b5),
  `trained_friction_v4` (4567f7f8, low jitter but sways).
- Swing-up: the original placeholder net, A, C, D, E (original pendulum) and F, G, H
  (rebuilt pendulum).
