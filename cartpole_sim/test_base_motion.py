"""
test_base_motion.py: how the wooden board under the cart-pole moves, measured by
the MPU-6050 on it (handout "Measuring a moving base").

    python test_base_motion.py --port COM5 --lever 0.40
    python test_base_motion.py --analyse logs/base_motion.csv --lever 0.40

It records 20 s and prints the motion on all six axes:

  accel x, y, z   m/s^2, gravity included: z reads about 9.8 when level
  gyro x, y, z    rad/s: roll (about the rail), pitch (about the pendulum's own
                  axis) and yaw. The mean of a gyro is its zero error, not motion

then, if the board tilts back and forth, how far, how often, and how high the cam
lifts it. --lever is the distance in m from the edge the board turns on to the cam.
The tilt comes from the gyro; the accelerometer gives it a second way, as a check.
The two agree only for slow motion about one axis.

Let the cam turn at a steady speed before you start, and record several turns: at
least 10 s, longer for a cam slower than 0.5 turns per second. The cart does not
move and does not need homing. Writes logs/base_motion.csv.
"""
import argparse
import math
import os
import time
import numpy as np
from bench import load_csv
from real_cartpole import RealCartPole, save_csv

G = 9.80665
NAMES = ["accel_x", "accel_y", "accel_z", "gyro_x", "gyro_y", "gyro_z"]
STILL = 0.003       # rad/s RMS: less than this on gyro x and y is noise, not a tilt
F_MIN = 0.1         # Hz: slower than this cannot be told from drift
STEADY = 0.5        # share of the gyro's motion that one sine must explain
WHY = {"still": "no tilt: gyro x and y show almost nothing (a very slow cam looks the same)",
       "slow": f"no steady tilt: the motion is slower than {F_MIN} Hz, too slow to measure",
       "irregular": "movement, but no steady tilt: vibration or a bump, not a turning cam",
       "disagree": "no clear tilt: the gyro sees a turn that the accelerometer does not. Is the "
                   "board turning flat (yaw), or the chip loose?"}


def load_imu(path):
    """t (N), accel (N x 3) and gyro (N x 3) from a log, without the rows where the
    IMU dropped out (blank)."""
    d = load_csv(path)
    if "gyro_x" not in d:
        raise SystemExit(f"{path}: no IMU readings. Type imu in the Serial Monitor to check it")
    rows = [r for r in zip(d["t"], *(d[n] for n in NAMES)) if "" not in r]
    a = np.array(rows, dtype=float)
    return a[:, 0], a[:, 1:4], a[:, 4:7]


def wait_imu(cp, timeout=1.5):
    """True once the IMU answers. Opening the port can restart the ESP32, and the IMU
    needs a moment after that."""
    end = time.time() + timeout
    while cp.imu()["imu"] != "ok":
        if time.time() > end:
            return False
        time.sleep(0.05)
    return True


def amplitude(t, y, freq):
    """Size of the sine at freq in y (half of peak to peak)."""
    w = 2 * math.pi * freq
    basis = np.column_stack([np.sin(w * t), np.cos(w * t), np.ones_like(t)])
    a, b, _ = np.linalg.lstsq(basis, y, rcond=None)[0]
    return math.hypot(a, b)


def summarize(t, accel, gyro, lever):
    """Motion on all six axes, and the tilt if there is a steady one ("why" says why not)."""
    moving = np.hstack([accel, gyro])
    moving = moving - moving.mean(axis=0)
    rms = np.sqrt((moving ** 2).mean(axis=0))
    dt = float(np.median(np.diff(t)))
    grid = np.arange(t[0], t[-1] + dt / 2, dt)    # evenly spaced, lost rows included
    out = {"rms": dict(zip(NAMES, rms.tolist())), "missing": 1 - len(t) / len(grid),
           "axis": None, "freq_hz": None, "tilt_deg": None, "tilt_accel_deg": None,
           "lift_mm": None, "why": None}
    k = int(np.argmax(rms[3:5]))                  # 0: about x (roll), 1: about y (pitch)
    if rms[3 + k] < STILL:
        return out | {"why": "still"}
    w = moving[:, 3 + k]
    # The frequency needs even spacing, so gaps are bridged for that step only
    even = np.interp(grid, t, w)
    n = 8 * len(even)                             # zero-padded: a finer frequency scale
    size = np.abs(np.fft.rfft((even - even.mean()) * np.hanning(len(even)), n))
    freq = float(np.fft.rfftfreq(n, dt)[np.argmax(size)])
    if freq < F_MIN:
        return out | {"why": "slow"}
    a_gyro = amplitude(t, w, freq)
    if a_gyro ** 2 / 2 < STEADY * rms[3 + k] ** 2:
        return out | {"why": "irregular"}
    tilt = 2 * a_gyro / (2 * math.pi * freq)                      # rate -> angle
    tilt_accel = 2 * amplitude(t, moving[:, 1 - k], freq) / G     # gravity's share
    if tilt_accel < tilt / 2:
        return out | {"why": "disagree"}
    return out | {"axis": ["roll", "pitch"][k], "freq_hz": freq, "tilt_deg": math.degrees(tilt),
                  "tilt_accel_deg": math.degrees(tilt_accel),
                  "lift_mm": 1000 * lever * math.sin(tilt)}


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--port", help="COM5, /dev/ttyUSB0, ...; 'auto' finds it; 'fake' = fake_cartpole.py")
    g.add_argument("--analyse", metavar="CSV", help="read a saved run again")
    p.add_argument("--lever", type=float, default=0.40,
                   help="m from the edge the board turns on to the cam (default 0.40)")
    p.add_argument("--seconds", type=float, default=20.0)
    a = p.parse_args()

    path = a.analyse
    if not path:
        cp = RealCartPole(None if a.port == "auto" else a.port)
        if not wait_imu(cp):
            raise SystemExit("the IMU does not answer: check its VCC, GND, SDA and SCL")
        cp.stream(200)
        print(f"recording {a.seconds:.0f} s...")
        rows = cp.record(a.seconds)
        path = "logs/base_motion.csv"
        os.makedirs("logs", exist_ok=True)
        save_csv(rows, path)

    t, accel, gyro = load_imu(path)
    r = summarize(t, accel, gyro, a.lever)
    print(f"\n{'axis':8} {'mean':>9} {'motion RMS':>11}")
    for name, mean in zip(NAMES, np.hstack([accel, gyro]).mean(axis=0)):
        unit = "m/s^2" if name.startswith("accel") else "rad/s"
        print(f"{name:8} {mean:+9.4f} {r['rms'][name]:11.4f} {unit}")
    if r["missing"] > 0.01:
        print(f"\n{100 * r['missing']:.0f}% of the rows are missing or have no IMU readings: "
              "check its wires if this keeps happening")
    if r["axis"] is None:
        print("\n" + WHY[r["why"]])
        return
    about = "the rail" if r["axis"] == "roll" else "the pendulum's axis"
    print(f"\ntilt     {r['axis']} (about {about}), {r['freq_hz']:.2f} times a second")
    print(f"         {r['tilt_deg']:.2f} deg peak to peak from the gyro, "
          f"{r['tilt_accel_deg']:.2f} deg from the accelerometer")
    print(f"lift     {r['lift_mm']:.1f} mm at {a.lever:.3f} m from the edge it turns on")


if __name__ == "__main__":
    main()
