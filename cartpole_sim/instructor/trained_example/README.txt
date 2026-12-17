COURSE NETWORKS (since 17 Dec 2026): balancing v3 + swing net I

These are the instructor reference versions, the ones in the solved firmware
(firmware/cartpole_fw_solved/nn_policy.h and nn_swing.h). They are tested on the
reference cart-pole as rebuilt on 16 Dec 2026 (low-friction pivot bearings, end mass
20 g at 270 mm, l_e 241 mm; model in reference_model_new_pendulum/).

Settings in config.h for that cart-pole (solved firmware 1.4.1):
  THETA_TRIM      -0.0171f   measured 16 Dec 2026 after the rebuild; redo after any
                             reassembly (check_shadow.py prints the correction)
  SW_CATCH_OMEGA  1.5f       the default; swing net I arrives at 1.1-1.4 rad/s
  Catcher: PID (mode nnswing, the default). The balancing network also catches it
  (nnswing nn), with more rail after the catch.

BALANCING NETWORK: v3, NN_ID 5f492800, 6 inputs, needs firmware 1.3.9 or later
  best_model.zip, policy_weights.npz, nn_policy.h, policy_test_vectors.h
  A copy of trained_friction_v3 (recipe and finetune.py there). It has the 6th input
  int_x (nn_inputs.py), so evaluate or watch best_model.zip with the instructor
  cartpole_env.py settings from trained_friction_v3/README.txt (INTEGRAL_INPUT = True).
  The firmware and check_shadow.py need nothing extra.

  Real cart-pole, original pendulum, 3 Dec 2026 (shadow check PASS), same-day PID:
                        sway        jitter 5-20 Hz   kick margin
    v3                  0.97 mm     0.31 m/s^2       6 m/s^2 (rail on the second 8)
    PID, kix 0.15       0.6-0.85    0.10             8
    original (cf3e7600) 7.6         0.25-0.29        8
  Rebuilt pendulum, 16 Dec 2026 (unchanged network, THETA_TRIM -0.0171):
    sway ~0.45 mm, max |x| 4.6 mm, jitter 0.37 m/s^2, mean lean 0.01 deg.
  Its jitter, about 3x the PID's, comes from the network reacting to the AS5600's
  1-step flicker; the network that cut it (archive/trained_friction_v4, W_JERK 50,
  real jitter 0.10) let the sway come back (6.3 mm).

SWING-UP NETWORK: swing net I, first weight SW_W1[0][0] = 3.57284285e-02
  swing_model.zip, swing_weights.npz, nn_swing.h, swing_test_vectors.h
  A copy of trained_swing_I (recipe, env copy and ft_swing.py there).
  Real cart-pole, rebuilt pendulum, 16 Dec 2026 (firmware 1.4.1, settings above): 2 of 2
    nnswing, PID catch     caught 2.77 s at 1.14 rad/s; swing max |x| 110 mm;
                           after the catch 32 mm; balanced 27.2 s, sway 0.5 mm
    nnswing nn (v3 catch)  caught 2.75 s at 1.43 rad/s; after the catch 60 mm;
                           balanced 27.3 s
  Tuned for the low-friction pivot: on a stiffer pivot (> ~1e-4 N m s) it runs out of
  energy. For a cart-pole with the ORIGINAL pendulum (21 g at 303 mm, original pivot)
  use swing net E instead: archive/trained_swing_E/.

HOW WE GOT HERE: archive/README.md (every earlier network, why it was replaced, and
which one each was trained from).
