SWING NET I: the swing-up network for the NEW pendulum (16 Dec 2026)

RECOMMENDED for the cart-pole as rebuilt on 16 Dec 2026 (low-friction pivot, end mass
20 g at 270 mm). For the original pendulum use swing net E (trained_example/).

Real cart-pole, 16 Dec 2026 (firmware 1.4.1, THETA_TRIM -0.0171, SW_CATCH_OMEGA 1.5): 2 of 2
  nnswing, PID catch      caught 2.77 s at 1.14 rad/s; swing max |x| 110 mm; after the
                          catch 32 mm; balanced 27.2 s, lean -0.01 deg, sway 0.5 mm
  nnswing nn (v3 catch)   caught 2.75 s at 1.43 rad/s; swing 111 mm; after the catch
                          60 mm (peak 3.9 m/s^2); balanced 27.3 s, lean -0.04 deg
  The board's outputs match these weights (median diff 5e-7).
First weight of SW_W1: 3.57284285e-02f

How it was made (each a fine-tune of the one before, ft_swing.py, PPO lr 1.5e-4, 2M steps),
all on instructor/reference_model_new_pendulum/cartpole.xml:
  F  from E: pivot damping x0.6-1.6 of 2e-4, PIVOT_FRICTION (0.5e-4, 2.5e-4)
     real: steady spin over the top at ~2.5 rad/s, never under the 1.5 rad/s catch limit
  G  from F: damping x0.1-1.5, PIVOT_FRICTION (0.2e-4, 2e-4), reward -5*max(0, E-1.05)
     real: still spins. Cause: E_TARGET 1.03 on the shorter pendulum (l_e 241 mm, was
     265) crosses the top at ~1.56 rad/s, just over the catch limit
  H  from G: E_TARGET 1.01, over-energy penalty from 1.03, rail margin from 75 mm
     real 2/2 with SW_CATCH_OMEGA 2.3 (PID catch): arrives 2.0-2.2 rad/s, after catch 75-87 mm
  I  from H: E_TARGET 1.00, reward -10*max(0, E-1.01), damping x0-0.5 of 2e-4
     (0..1e-4), PIVOT_FRICTION (0, 1e-4); final_model
cartpole_swing_env.py here is I's env (E_TARGET, rail margin 75 mm, over-energy term,
damping range). In cartpole_env.py set PIVOT_FRICTION = (0.0, 1.0e-4); in cartpole.py
X_SOFT_LIMIT 0.135, COMMAND_DELAY 1, SENSOR_DELAY 0.7. Then:
  python ft_swing.py <H's swing_model.zip> 2000000 models/swing_I
  python export_policy.py --swing models/swing_I/final_model.zip

Sim, PID catching, 12 randomized runs per fixed pivot damping:
  natural arrival |omega| (catch limit 3)   H 1.76 / 1.84 / 1.76   I 1.38 / 1.46 / 1.23
                                            (damping ~0 / 2e-5 / 6e-5)
  success with SW_CATCH_OMEGA 1.5           ~0: 10/12   2e-5: 11/12   6e-5: 12/12   1.2e-4: 3/12
Tuned for the low-friction pivot: if the pivot gets stiffer (>~1e-4) it runs out of
energy and never reaches the top. The first pump uses ~110 mm of the 135 mm soft limit,
as every network since C does.
