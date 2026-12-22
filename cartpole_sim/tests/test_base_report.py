"""summarize() in test_base_motion.py, on made-up recordings with a known motion."""
import numpy as np
import pytest

from test_base_motion import load_imu, summarize, wait_imu

T = np.arange(0, 20, 0.005)
W = 2 * np.pi * 0.7
TILT = -0.0125 * (1 - np.cos(W * T))          # 10 mm over 0.40 m, 0.7 Hz: 1.43 deg
RATE = -0.0125 * W * np.sin(W * T)
G = 9.80665
TILT_KEYS = ["axis", "freq_hz", "tilt_deg", "tilt_accel_deg", "lift_mm"]
NAMES = ["accel_x", "accel_y", "accel_z", "gyro_x", "gyro_y", "gyro_z"]


def readings(axis):
    """A noisy IMU on a board turning about x (axis 0) or y (axis 1); None = still."""
    rng = np.random.default_rng(0)
    gyro = rng.normal(0, 6e-4, (len(T), 3)) + [0.03, -0.02, 0.01]      # noise + constant bias
    accel = rng.normal(0, 0.03, (len(T), 3)) + [0, 0, G]
    if axis is not None:
        gyro[:, axis] += RATE
        accel[:, 1 - axis] += G * np.sin(TILT) * (1 if axis == 0 else -1)
    return accel, gyro


@pytest.mark.parametrize("axis,name", [(0, "roll"), (1, "pitch")])
def test_finds_the_axis_and_size(axis, name):
    r = summarize(T, *readings(axis), lever=0.40)
    assert r["axis"] == name
    assert r["freq_hz"] == pytest.approx(0.7, abs=0.01)
    assert r["tilt_deg"] == pytest.approx(1.43, abs=0.03)
    assert r["tilt_accel_deg"] == pytest.approx(1.43, abs=0.06)
    assert r["lift_mm"] == pytest.approx(10.0, abs=0.2)


def test_nothing_moving():
    r = summarize(T, *readings(None), lever=0.40)
    assert [r[k] for k in TILT_KEYS] == [None] * 5
    assert list(r["rms"]) == NAMES
    assert max(r["rms"][n] for n in NAMES[:3]) < 0.04
    assert max(r["rms"][n] for n in NAMES[3:]) < 0.001


@pytest.mark.parametrize("i", range(6))
def test_every_axis_is_reported(i):
    """Motion on any one of the six axes shows up under that name, and only there."""
    accel, gyro = readings(None)
    (accel if i < 3 else gyro)[:, i % 3] += 0.5 * np.sin(W * T)
    rms = summarize(T, accel, gyro, lever=0.40)["rms"]
    assert rms[NAMES[i]] == pytest.approx(0.354, abs=0.01)
    assert all(rms[n] < 0.04 for n in NAMES if n != NAMES[i])


def test_load_skips_rows_where_the_imu_dropped_out(tmp_path):
    f = tmp_path / "a.csv"
    f.write_text("t,x," + ",".join(NAMES) + "\n0.0,0,1,2,3,4,5,6\n0.005,0,,,,,,\n0.01,0,7,8,9,1,2,3\n")
    t, accel, gyro = load_imu(str(f))
    assert t.tolist() == [0.0, 0.01]
    assert accel.tolist() == [[1, 2, 3], [7, 8, 9]] and gyro.tolist() == [[4, 5, 6], [1, 2, 3]]


def test_load_explains_a_log_without_imu(tmp_path):
    f = tmp_path / "a.csv"
    f.write_text("t,x\n0.0,0\n")
    with pytest.raises(SystemExit, match="no IMU"):
        load_imu(str(f))


def lose(kind):
    """Which rows survive when data is lost."""
    if kind == "random":
        return np.random.default_rng(1).random(len(T)) > 0.02
    return (T < 8) | (T > 8 + kind)


@pytest.mark.parametrize("kind", [0.12, 0.5, 1.1, 2.0, "random"])
def test_lost_rows_do_not_change_the_answer(kind):
    accel, gyro = readings(0)
    k = lose(kind)
    r = summarize(T[k], accel[k], gyro[k], lever=0.40)
    assert r["freq_hz"] == pytest.approx(0.7, abs=0.01)
    assert r["lift_mm"] == pytest.approx(10.0, abs=0.3)
    assert r["missing"] == pytest.approx(1 - k.mean(), abs=0.002)


def no_tilt(r, why):
    assert [r[k] for k in TILT_KEYS] == [None] * 5
    assert r["why"] == why


def test_vibration_is_not_a_tilt():
    accel, gyro = readings(None)
    gyro += np.random.default_rng(2).normal(0, 0.005, gyro.shape)
    no_tilt(summarize(T, accel, gyro, lever=0.40), "irregular")


def test_one_bump_is_not_a_tilt():
    accel, gyro = readings(None)
    gyro[:, 0] += 0.05 * np.exp(-((T - 10) / 0.3) ** 2)
    no_tilt(summarize(T, accel, gyro, lever=0.40), "irregular")


def test_yaw_leaking_into_roll_is_not_a_tilt():
    accel, gyro = readings(None)
    gyro[:, 2] += 0.5 * np.sin(W * T)
    gyro[:, 0] += 0.01 * np.sin(W * T)        # a chip mounted 1 deg off level
    no_tilt(summarize(T, accel, gyro, lever=0.40), "disagree")


def test_a_cam_too_slow_to_measure_says_so():
    accel, gyro = readings(None)
    w = 2 * np.pi * 0.08
    gyro[:, 0] += -0.0125 * w * np.sin(w * T)
    accel[:, 1] += G * np.sin(-0.0125 * (1 - np.cos(w * T)))
    no_tilt(summarize(T, accel, gyro, lever=0.40), "slow")


class Starting:
    """An IMU that answers "ok" from the n-th question on."""
    def __init__(self, n):
        self.n = n

    def imu(self):
        self.n -= 1
        return {"imu": "ok" if self.n <= 0 else "not found"}


def test_waits_for_an_imu_that_is_still_starting():
    assert wait_imu(Starting(3), timeout=1.0)


def test_gives_up_on_a_missing_imu():
    assert not wait_imu(Starting(10**6), timeout=0.2)
