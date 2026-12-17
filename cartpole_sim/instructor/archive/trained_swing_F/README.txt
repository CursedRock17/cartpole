Swing net F: swing net E fine-tuned for the new pendulum (16 Dec 2026)

Why: after the bearing swap Nino also changed the end mass (now 20 g at 270 mm,
was 21 g at 303 mm). E on the real cart arrived ~1% short of energy (handover at
8.6 deg, 0.6-0.7 rad/s) and v3 dropped it (nnswing_real_20261216_112550/112704).

Model (cartpole.xml here): reference_model with the ball at 270 mm, 20 g.
  Sim period 0.9851 s vs measured 0.9856 s (fit_swing.py, 16 Dec).
Pivot loss: E in the sim reproduces the real arrival (2.8 s, ~0.6-0.8 rad/s)
  at damping ~2e-4 N m s (old pendulum behaved like ~3.5e-4). fit_swing.py's
  linear fit (11.6%/cycle, 0 dry) would mean ~5.5e-4, but at that value E never
  reaches the top in the sim, so the fit overstates (likely air drag, ~A^2).
  Model damping 2.0e-4, frictionloss 1.0e-4; env randomizes damping x0.6-1.6,
  PIVOT_FRICTION (0.5e-4, 2.5e-4). Delays 1 / 0.7, soft limit 0.135.
Fine-tune: ft_swing.py from E's swing_model.zip, 2M steps, final_model.

Sim, evaluate_swing.py (50 randomized runs, PID catching):
  E on new model: 27/50 (never caught 19)   F: 40/50 (never caught 6, rail after catch 4)
Fixed damping, 16 runs, PID catch:  1.2e-4: 5/16   2.0e-4: 11/16   3.0e-4: 12/16
  (weak if the real pivot loses much less than 2e-4: it then arrives too fast.)
Not tested with v3 catching (v3 never trained on arrival states; real 16 Dec
  "swing nn" catch failed while the PID caught: swing_real_20261216_114010).

First weight of SW_W1: 6.74967989e-02f  (E 9.38794389e-02f)
Run: flash nn_swing.h, then run_real_controller.py --mode nnswing --catch pid
