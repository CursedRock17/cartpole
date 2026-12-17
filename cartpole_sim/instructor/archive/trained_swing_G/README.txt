Swing net G: swing net F fine-tuned to stop spinning on a low-friction pivot (16 Dec 2026)

Why: F on the real cart (nnswing_real_20261216_134044, board outputs match F to 2e-6)
reached E ~1.07 by 3 s and then held a steady spin, passing the top every 0.97 s at
~2.5 rad/s (catch limit 1.5), cart within 15 mm. The real pivot loses far less than the
2e-4 N m s F was centred on; in the sim F spins the same way at 2e-5-6e-5 (6/8 never caught).

Changes from F (cartpole_swing_env.py, copy here):
  pivot damping 0.1-1.5 x 2e-4 (2e-5..3e-4), PIVOT_FRICTION (0.2e-4, 2.0e-4)
  reward: - 5 * max(0, energy - 1.05)  (penalizes a spin over the top)
Fine-tune: ft_swing.py from F final_model, 2M steps, best_model (by eval reward).
Model: cartpole.xml here (ball 20 g at 270 mm, T0 0.9851 s vs measured 0.9856 s).

Sim, PID catching, 12 randomized runs per fixed pivot damping (ok / never caught / rail):
  damping   2e-5     6e-5     1.2e-4   2e-4     3e-4
  F         2/8      0/8      5/16     11/16    12/16
  G         5 ok, 4 never, 3 rail | 10/1/1 | 11/0/1 | 7/4/1 | 11/1/0
Weakest at the very lowest friction (2e-5). Not tested with v3 catching.

First weight of SW_W1: 5.61915562e-02f  (F 6.74967989e-02f, E 9.38794389e-02f)
Run: flash nn_swing.h, then run_real_controller.py --mode nnswing --catch pid
