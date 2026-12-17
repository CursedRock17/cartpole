# Recommended versions

Which network, controller, firmware and settings to use on the real cart-pole, and
where each one lives. Updated 16 Dec 2026. Several of these are still on open pull
requests; the merge plan at the end says how to bring them into `main`.

## Current hardware (from 16 Dec 2026)

The pendulum was rebuilt on 16 Dec 2026: low-friction ball bearings in the pivot,
and a new end mass of 20 g at 270 mm from the pivot (was 21 g at 303 mm).

| Role | Recommended | NN_ID / first weight | Where | Real-cart result |
|---|---|---|---|---|
| Balancing network | v3 | 5f492800 | `instructor/trained_example/` (PR #5), copy of `trained_friction_v3/` | 16 Dec: sway ~0.45 mm, jitter 0.37 m/s² |
| Swing-up network | **swing net I** | SW_W1[0][0] = 3.57284285e-02 | `instructor/trained_swing_I/` (this PR) | 2 of 2: caught at 1.1-1.4 rad/s, ≤ 60 mm after the catch |
| Catcher for `nnswing` | PID (`nnswing`); v3 (`nnswing nn`) also works | | solved `balance_pid.h` | PID: 32 mm after the catch; v3: 60 mm (1 run) |
| Hand-written swing-up | `swingup.h` with `E_AIM` 1.15, PID catching | | not in the repo yet | 16 Dec: caught at 7.5 s, balanced; v3 catching it failed (ran to the rail) |
| Simulation model | `instructor/reference_model_new_pendulum/` | | this PR | period 0.9851 s vs measured 0.9856 s |
| Firmware | 1.4.1 | | branch `residual-rl` (PR #3) | in use on the board |

`config.h` settings for this cart-pole:

| Setting | Value | Note |
|---|---|---|
| `THETA_TRIM` | `-0.0171f` | measured 16 Dec after the rebuild (was 0.0114); redo after any reassembly |
| `SW_CATCH_OMEGA` | `1.5f` | the default; swing net H needed 2.3, swing net I does not |

## Original pendulum (until 16 Dec 2026)

For a cart-pole built like the reference model (`instructor/reference_model/`, ball
21 g at 303 mm, original pivot):

| Role | Recommended | Where | Real-cart result |
|---|---|---|---|
| Balancing network | v3 (5f492800) | `instructor/trained_example/` (PR #5) | 3 Dec: sway 0.97 mm, jitter 0.31 |
| Swing-up network | swing net E | `instructor/trained_example/` (PR #5); recipe in `trained_swing_E/` (PR #4) | 9 Dec: 1 of 1, caught at 1.48 rad/s |
| Hand-written swing-up | `E_AIM` 1.15, v3 or PID catching | not in the repo yet | 9 Dec: caught at 8.1 s |

## Not recommended (kept as a record)

| Version | Why not | Where |
|---|---|---|
| `trained_example_original` (cf3e7600) | sways 7.6 mm at 0.4 Hz | PR #5 |
| `trained_friction_v2` (0d5031b5) | sways 7.6 mm | `main` |
| `trained_friction_v4` (4567f7f8) | PID-level jitter (0.10) but 6.3 mm sway | PR #1 |
| Swing nets C, D | superseded by E; D missed 1 of 2 (stalled arrival) | PR #4 |
| Swing nets F, G, H | intermediate steps to I for the new pendulum; see `trained_swing_I/README.txt` | not committed (project files) |
| Swing net E on the new pendulum | arrives ~1 % short of energy; v3 drops it | — |

## Merge plan into `main`

1. **PR #5** (`v3-as-trained-example`): v3 + swing net E as `trained_example`, solved
   firmware to match. This is the base for everything below.
2. **PR #4** (`swing-nets-cde`): recipes for C, D, E. It conflicts with PR #5 on
   `instructor/firmware/cartpole_fw_solved/nn_swing.h` (C vs E): keep E when merging.
3. **This PR** (`swing-net-i-new-pendulum`, based on PR #5): swing net I, the
   new-pendulum model, and this file. Open decision: whether `trained_example` and the
   solved firmware's `nn_swing.h` should switch from E to I. That depends on whether the
   course reference cart is now the rebuilt one.
4. **PR #3** (`residual-rl`): firmware 1.4.1, which the board already runs.
5. **PR #2** (`fit-from-logs`): tool only, independent.
6. **PR #1** (`trained_friction_v4`): close without merging, or merge as a record only.

Not yet in any branch: `swingup.h` with `E_AIM` 1.15.
