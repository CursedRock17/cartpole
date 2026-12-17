NEW-PENDULUM REFERENCE MODEL (instructor, 16 Dec 2026)

The reference cart-pole after the pendulum rebuild: low-friction ball bearings in
the pivot and a new end mass. Use it in place of instructor/reference_model/ for
this cart-pole from 16 Dec 2026 on (same cartpole.py settings: X_SOFT_LIMIT 0.135,
COMMAND_DELAY 1, SENSOR_DELAY 0.7).

Changed from reference_model/cartpole.xml:
  end mass      20 g at 270 mm from the pivot (was 21 g at 303 mm)
  pend_hinge    damping 2.0e-4, frictionloss 1.0e-4 (nominal centre, see below)
Everything else (hub, rod, carriage, rail, stepper) is unchanged.

Measured on the real cart-pole, 16 Dec 2026:
  free swing (fit_swing.py)   T0 0.9856 s, l_e 241.4 mm  (model: 0.9851 s)
                              decay 11.6 % per cycle, 0.000 deg dry
  upright zero                THETA_TRIM -0.0171 (was 0.0114 before the rebuild):
                              PID lean +0.24 deg, sway 0.5-0.6 mm, jitter 0.10
  v3 balancer (unchanged)     sway ~0.45 mm (3 Dec: 0.97), jitter 0.37

Pivot friction: fit_swing.py's linear fit (11.6 %/cycle) suggests ~5e-4 N m s, but
the swing-up networks show the real pivot loses far less on big swings: swing net E
arrived short at 7e-5-class losses on the OLD model; on this model F (centred on
2e-4) spun over the top on the real cart, and H (2e-5..3e-4) still arrived at
2.0-2.2 rad/s. The real cart behaves like ~0-1e-4. Treat the fit as an upper bound;
the small-swing decay is probably mostly air drag on the rod.
