# Moving Base Simulation Implementation Plan (later: do the base IMU plan first)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reproduce the cam's motion of the board in MuJoCo.

**Architecture:** The board stays fixed in the model. Its motion is applied as tilted gravity plus inertial forces, so `qpos[0]` (cart) and `qpos[1]` (pendulum), which many scripts hard-code, keep their meaning.

**Tech Stack:** Python 3, MuJoCo, NumPy, pytest.

**Spec:** None. Follows `2026-12-22-base-imu.md`.

**Do not start until** that plan's hardware task has measured the real lift, frequency and axis. This plan models a cam under one **end of the rail** (rotation about y, the pendulum's own axis). If the cam is under a long side, the pendulum barely feels it and this plan needs rethinking. RL training on a moving base comes after this one.

## Global Constraints

- With no base motion set, `CartPole` gives exactly the same numbers as before.
- Pitch has the same sense as theta: positive when the board leans toward +x. True lean = theta + pitch.
- Paths are relative to `cartpole_sim/`. Run tests there with `.venv/bin/python -m pytest tests -v`.

## Review Focus

1. **Old scripts with no base:** identical results. (`test_no_base_is_unchanged`)
2. **A steady tilt:** the pendulum hangs along true vertical, not along the board. (`test_hanging_pendulum_follows_gravity`)
3. **Fast motion near the pendulum's 1 Hz swing:** matches an independent model. (`test_matches_a_model_with_a_real_hinged_board`)

---

### Task 1: A moving board in the simulation

**Files:**
- Create: `base_motion.py`
- Modify: `cartpole.py` (`__init__`, `step`, `read`), `fake_cartpole.py`
- Test: `tests/test_moving_base.py`

**Interfaces:**
- Produces:
  - `BaseMotion(lift=0.010, freq=0.5, lever=0.40, lifts=+1)`: `lift` is the cam's total rise (m), `lever` the distance from the hinge edge to the cam (m), `lifts` the rail end that rises.
  - Attribute `hinge = (-lifts*lever/2, 0.0)`: (x, z) in model coordinates.
  - `pose(t) -> (pitch, rate, accel)`: `pitch = -lifts*(lift/lever)*(1 - cos(2*pi*freq*t))/2`, and its exact derivatives.
  - `reading(t) -> (pitch, rate, az)`: what an ideal IMU at the middle of the board reports. With `dx = -hinge[0]`, `az = -dx*(accel*cos(pitch) - rate**2*sin(pitch))`.
  - `CartPole(scene="scene.xml", quantize=True, base=None)`. With a base, `state` gains `base_pitch`, `base_rate`, `base_az` and `base_roll` (always 0.0).
  - `python fake_cartpole.py --cam LIFT_MM HZ`

- [ ] **Step 1: Write the failing tests.** `Fixed(p)` is a stub with `hinge = (0, 0)`, `pose -> (p, 0, 0)`, `reading -> (p, 0, 0)`. `frictionless(cp)` sets `dof_damping[1]` and `dof_frictionloss[1]` to 0.

```python
def test_no_base_is_unchanged():
    # Record the literals on the commit BEFORE changing cartpole.py: reset(theta=0.05), then
    # 200 steps of set_velocity(0.2*sin(0.05*i)); repr() of the final x, v, theta, omega
    assert final_state() == (X, V, THETA, OMEGA)       # exact, no tolerance
    assert "base_pitch" not in CartPole().state

def test_hanging_pendulum_follows_gravity():
    # base=Fixed(0.05), dof_damping[1] = 0.005, start at pi - 0.3, run 20 s simulated
    assert wrap_angle(cp.data.qpos[1] - (math.pi - 0.05)) == pytest.approx(0, abs=1e-3)

def test_pendulum_keeps_its_direction_without_gravity():
    # hinge at the pivot, no gravity, no friction: the board turns, the pendulum does not
    base = BaseMotion(lift=0.03, freq=2.0); base.hinge = (0.0, 0.40)
    # cp.gravity = 0.0, frictionless, theta0 = 0.3, 3 s: at every step
    assert abs(wrap_angle(qpos1 - (0.3 - pitch))) < 1e-3

@pytest.mark.parametrize("freq", [0.5, 1.0, 2.0])
def test_matches_a_model_with_a_real_hinged_board(freq): ...
    # Independent check: build the hinged-board model below, 4 s from hanging, frictionless,
    # quantize=False. Largest |qpos[pendulum]| difference < 2e-3 rad

def test_reading_signs():
    b = BaseMotion(lift=0.010, freq=0.5, lever=0.40, lifts=+1)
    assert b.reading(1.0)[0] == pytest.approx(-0.025)  # +x end fully up: leans toward -x
    assert b.reading(0.0)[2] > 0                       # starts by accelerating upward

def test_fake_reports_the_cam(): ...
    # start fake_cartpole.py --cam 10 0.5 as a subprocess and always kill it at the end.
    # RealCartPole("fake"): stream(200); record(4):
    # max(abs(gy)) == approx(0.0125*2*pi*0.5, rel=0.05); all gx == 0
```

Hinged-board model for the independent check: load `cartpole.xml` as text. Wrap `frame` and `cart` in `<body name="board" pos="HX 0 0">` with `<joint name="bh" type="hinge" axis="0 1 0" armature="1000"/>` and a 1 kg geom. Shift both inner bodies by `-HX`. Remove `<keyframe>`. Before each `mj_step`, set `qpos[0], qvel[0] = pitch, rate` and `qfrc_applied[0] = 1000*accel`. The pendulum is then `qpos[2]`.

- [ ] **Step 2: Run** `.venv/bin/python -m pytest tests/test_moving_base.py -v`. Expected: `test_no_base_is_unchanged` passes, the others fail.

- [ ] **Step 3: Implement.** In `CartPole.__init__` store `self.base` and `self.gravity = -model.opt.gravity[2]`. Replace both `mujoco.mj_step(...)` calls in `step()` with `self._physics_step()`. With no base it only calls `mj_step`. With a base it runs this first. A prototype of it matched the hinged board to 4e-4 rad:

```python
m, d = self.model, self.data
p, w, _ = self.base.pose(d.time)
acc = self.base.pose(d.time + m.opt.timestep / 2)[2]    # mid-step: the start value drifts
m.opt.gravity[:] = (self.gravity * math.sin(p), 0.0, -self.gravity * math.cos(p))
W, A = np.array([0.0, w, 0.0]), np.array([0.0, acc, 0.0])
hinge = np.array([self.base.hinge[0], 0.0, self.base.hinge[1]])
vel = np.zeros(6)
for b in self._moving_bodies:                           # ids of "cart" and "pendulum"
    r = d.xipos[b] - hinge
    mujoco.mj_objectVelocity(m, d, mujoco.mjtObj.mjOBJ_BODY, b, vel, 0)
    d.xfrc_applied[b, :3] = -m.body_mass[b] * (
        np.cross(A, r) + np.cross(W, np.cross(W, r)) + 2 * np.cross(W, vel[3:]))
    R = d.ximat[b].reshape(3, 3)
    d.xfrc_applied[b, 3:] = -(R * m.body_inertia[b]) @ R.T @ A
```

`fake_cartpole.py`: parse `--cam`, pass a `BaseMotion` to `CartPole`, and fill the six IMU values from `pitch, rate, az = base.reading(t)`: `ax = -(g + az)*sin(pitch)`, `ay = 0`, `az = (g + az)*cos(pitch)`, `gx = 0`, `gy = rate`, `gz = 0`. Document `--cam` in the module docstring.

- [ ] **Step 4: Run** `.venv/bin/python -m pytest tests -v`. Expected: all PASS. Commit `feat(sim): a board that a cam tilts under the cart-pole`
