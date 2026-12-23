"""The board IMU through real_cartpole.py. Run from cartpole_sim/:

    python -m pytest tests -v
"""
import subprocess
import sys

import pytest

from real_cartpole import RealCartPole, save_csv

ROW = {"n": 1, "t": 0.0, "x": 0, "v": 0, "th": 0, "w": 0, "m": "off", "arm": False}
IMU = {"ax": 0.1, "ay": 0.2, "az": 9.8, "gx": 0.01, "gy": 0.02, "gz": 0.03}


@pytest.fixture
def fake():
    """fake_cartpole.py in a second process, always stopped at the end."""
    p = subprocess.Popen([sys.executable, "fake_cartpole.py"])
    cp = None
    try:
        cp = RealCartPole("fake")
        yield cp
    finally:
        if cp:
            cp.close()
        p.kill()
        p.wait()


def test_csv_unchanged_without_imu(tmp_path):
    save_csv([ROW], tmp_path / "a.csv")
    assert (tmp_path / "a.csv").read_text().splitlines()[0] == \
        "t,x,v,theta,omega,v_cmd,a_cmd,nn,mode,armed,n,kick"


def test_csv_has_imu_columns_and_blanks_when_it_drops_out(tmp_path):
    save_csv([ROW | IMU, ROW | {"n": 2}], tmp_path / "a.csv")
    head, first, second = (tmp_path / "a.csv").read_text().splitlines()
    assert head.endswith("kick,accel_x,accel_y,accel_z,gyro_x,gyro_y,gyro_z")
    assert first.endswith(",0.1,0.2,9.8,0.01,0.02,0.03")
    assert second.endswith(",,,,,,")


def test_fake_has_a_level_imu(fake):
    reply = fake.imu()
    assert reply["imu"] == "ok" and reply["pos_mm"] == [0, 0, 0]
    fake.stream(200)
    rows = fake.record(1)
    assert len(rows) > 100
    for r in rows:
        assert [r[k] for k in ("ax", "ay", "az", "gx", "gy", "gz")] == [0, 0, 9.80665, 0, 0, 0]


def test_csv_has_the_tilt_when_pid_uses_it(tmp_path):
    save_csv([ROW | IMU | {"tl": 0.08}], tmp_path / "a.csv")
    head, first = (tmp_path / "a.csv").read_text().splitlines()
    assert head.endswith("gyro_z,tilt") and first.endswith("0.03,0.08")


def test_fake_board_is_level(fake):
    assert fake.tilt(True)["tilt"] == "on"
    fake.stream(200)
    assert all(r["tl"] == 0 for r in fake.record(0.5)[20:])
    assert fake.tilt(False)["tilt"] == "off"


def test_tilt_refused_says_why():
    cp = RealCartPole.__new__(RealCartPole)
    cp.send = lambda **msg: None
    cp._wait_reply = lambda key, timeout=1.0: {"tilt": "off", "why": "the board moved"}
    with pytest.raises(RuntimeError, match="the board moved"):
        cp.tilt(True)
