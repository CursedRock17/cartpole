Swing net H: G fine-tuned for a slower arrival and less rail (16 Dec 2026)

Real G with SW_CATCH_OMEGA 2.3 (nnswing_real_20261216_142615): caught 2.70 s at
2.18 rad/s, PID balanced 27 s, but cart 113 mm on the swing, 105 mm after the catch.
Root cause of the spin with limit 1.5: E_TARGET 1.03 on the shorter pendulum (l_e 241 mm
vs 265) crosses the top at ~1.56 rad/s; real G held E ~1.045.

Changes from G (cartpole_swing_env.py, copy here): E_TARGET 1.01, over-energy penalty
from 1.03 (was 1.05), rail margin from 75 mm (was 90). Same damping range 2e-5..3e-4.
Fine-tune: ft_swing.py from G best_model, 2M steps, best_model.

Sim, PID catching, 12 runs per fixed pivot damping, SW_CATCH_OMEGA 2.3:
  damping            2e-5     6e-5     1.2e-4
  G ok               8/12     12/12    12/12
  H ok               11/12    12/12    12/12
  after-catch |x| median (worst), mm:  G 89 (137), 61 (118), 40 (102)
                                       H 61 (137), 49 (108), 24 (56)
  swing max |x| median: G 113, H 110 mm
With SW_CATCH_OMEGA 1.5, H: 8/12, 11/12, 12/12 (G 5, 10, 11) - keep 2.3 for now.

First weight of SW_W1: 4.55483943e-02f
Run: SW_CATCH_OMEGA 2.3f in config.h, flash nn_swing.h, run_real_controller.py --mode nnswing --catch pid
