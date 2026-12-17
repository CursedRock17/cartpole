Swing-up network retrained on the MEASURED reference pendulum (9 Dec 2026)

Why: the course's nn_swing.h (instructor/trained_example) was trained on the
placeholder pendulum (90 g, l_e 202 mm). On the real pendulum (54 g, l_e 263 mm)
it over-pumps: in the sim it passes the top ~10 times in 10 s at ~5 rad/s and
the catch (needs < 1.5 rad/s) never takes over. Same failure the hand-written
swing-up had before it got the measured numbers.

Recipe (train_policy.py --swing, 3M steps, seed as default, final_model.zip):
  instructor/reference_model/cartpole.xml + scene.xml copied into cartpole_sim/
  instructor cartpole_env.py, cartpole_swing_env.py, pid_balance.py
  cartpole.py: X_SOFT_LIMIT 0.135, COMMAND_DELAY 1, SENSOR_DELAY 0.7
  cartpole_env.py: PIVOT_FRICTION = (1e-4, 4e-4)
  Reward unchanged (instructor cartpole_swing_env.py).

Sim results, 40 randomized swing-ups each (old network: 0/30):
  PID catches:  37/40 caught and balanced 15 s, caught after 3.2 s on average,
                |omega| 1.08 rad/s at the catch; failures: 1 rail, 1 never caught,
                1 rail after catch. Nominal model: caught at 2.8 s, 0.33 rad/s.
  v3 catches:   29/40; 9 fell right after the catch (v3 is a weaker catcher).
  (best_model.zip by the eval reward did worse: 30/40 and 18/40.)

Files: nn_swing.h -> firmware sketch folder (replace, re-flash);
swing_weights.npz -> cartpole_sim/ (for evaluate_swing.py / fake_cartpole.py);
swing_test_vectors.h -> firmware/test_policy/; swing_model.zip = SB3 model.
