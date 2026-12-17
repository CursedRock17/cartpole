"""sway_jitter.py: slow sway and 5-20 Hz jitter of real balancing runs, measured the
way instructor/trained_friction_v3/score.py measures them in simulation.

Put it in cartpole_sim/ and run:
    python sway_jitter.py logs/nn_real_<time>.csv [more logs ...]

sway   = standard deviation of the cart position (mm) after the first 5 s
jitter = RMS of the acceleration command in the 5-20 Hz band (m/s^2)
Only rows where the controller is armed and in charge count.
"""
import sys
import numpy as np
from bench import load_csv

SKIP_S, DT = 5.0, 0.005
if len(sys.argv) < 2:
    raise SystemExit(__doc__)
for path in sys.argv[1:]:
    d = load_csv(path)
    n = len(d["t"])
    armed = [str(v).strip().lower() in ("true", "1", "1.0") for v in d["armed"]]
    rows = [i for i in range(n) if armed[i] and d["mode"][i] in ("nn", "pid")]
    if not rows:
        print(f"{path}: no balancing rows"); continue
    t = np.array(d["t"], dtype=float)[rows]
    keep = t >= t[0] + SKIP_S
    x = np.array(d["x"], dtype=float)[rows][keep] * 1000
    a = np.array(d["a_cmd"], dtype=float)[rows][keep]
    if len(x) < 400:
        print(f"{path}: under 2 s of balancing after the first {SKIP_S:.0f} s"); continue
    A = np.fft.rfft(a - a.mean()); f = np.fft.rfftfreq(len(a), DT)
    jit = np.sqrt(2 * np.sum(np.abs(A[(f >= 5) & (f < 20)]) ** 2)) / len(a)
    Xf = np.abs(np.fft.rfft(x - x.mean())); fx = np.fft.rfftfreq(len(x), DT)
    band = (fx > 0.05) & (fx < 2)
    fpk = fx[band][np.argmax(Xf[band])] if band.any() else float("nan")
    print(f"{path}: {len(x) * DT:5.1f} s  sway {x.std():5.2f} mm (peak {fpk:.2f} Hz)  "
          f"jitter 5-20 Hz {jit:.2f} m/s^2  RMS accel {np.sqrt(np.mean(a ** 2)):.2f}")
