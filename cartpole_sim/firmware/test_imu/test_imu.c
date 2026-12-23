// test_imu.c: check that imu.h turns the MPU-6050's 14 bytes into the right numbers,
// and that tilt.h turns those into the board's tilt along the rail.
// Runs on your PC, no ESP32 needed:
// (it lives outside the sketch folder so the Arduino IDE does not try to build it)
//     cd firmware/test_imu
//     gcc -O2 -Wall -I../cartpole_fw test_imu.c -lm -o test_imu && ./test_imu
#include <stdio.h>
#include <math.h>
#include "imu.h"
#include "tilt.h"
#include "config.h"

static int failures = 0;

static void near(const char* name, float got, float want, float tol) {
  int ok = fabsf(got - want) <= tol;
  if (!ok) failures++;
  printf("%-28s %+.6f  want %+.6f  %s\n", name, got, want, ok ? "PASS" : "FAIL");
}

int main(void) {
  ImuSample s = {0};
  // +0.5 g, -0.25 g, +1 g, a temperature to skip, +1 deg/s, -1 deg/s, 0
  const uint8_t b[14] = {0x20, 0, 0xF0, 0, 0x40, 0, 0x12, 0x34, 0, 131, 0xFF, 0x7D, 0, 0};
  near("awake: returns 1", imu_decode(b, &s), 1, 0);
  near("accel x, m/s^2", s.ax, 4.903325f, 1e-4f);
  near("accel y (negative)", s.ay, -2.4516625f, 1e-4f);
  near("accel z", s.az, 9.80665f, 1e-4f);
  near("gyro x, rad/s", s.gx, 0.0174533f, 1e-6f);
  near("gyro y (negative)", s.gy, -0.0174533f, 1e-6f);
  near("gyro z", s.gz, 0, 1e-6f);

  // After a power dip the chip is asleep and answers with zeros: not a reading
  const uint8_t asleep[14] = {0};
  near("asleep: returns 0", imu_decode(asleep, &s), 0, 0);
  near("asleep: last value kept", s.az, 9.80665f, 1e-4f);

  // Mounted turned: the numbers must come out along the rail (x) and across it (y).
  // -90: the chip's Y arrow points along the rail toward +x, its X arrow toward -y
  ImuSample chip = {1, 2, 3, 4, 5, 6}, r = imu_turn(chip, -90);
  near("turned -90: accel x", r.ax, 2, 0);
  near("turned -90: accel y", r.ay, -1, 0);
  near("turned -90: accel z", r.az, 3, 0);
  near("turned -90: gyro x (roll)", r.gx, 5, 0);
  near("turned -90: gyro y (pitch)", r.gy, -4, 0);
  near("turned -90: gyro z (yaw)", r.gz, 6, 0);
  r = imu_turn(chip, 0);
  near("not turned: accel x", r.ax, 1, 0);
  near("not turned: gyro y", r.gy, 5, 0);
  r = imu_turn(chip, 90);
  near("turned 90: accel x", r.ax, -2, 0);
  near("turned 90: gyro y", r.gy, 4, 0);
  r = imu_turn(chip, 180);
  near("turned 180: accel x", r.ax, -1, 0);
  near("turned 180: gyro y", r.gy, -5, 0);

  // ---- tilt.h. A chip with this cart's zero errors, lying flat: calibrates to 0
  const float DT = 0.005f, DEG = 3.14159265f / 180;
  const ImuSample flat = {-0.09f, -0.50f, 9.94f, 0.018f, 0.015f, -0.022f};
  Tilt t;
  tilt_start(&t);
  int state = 0;
  for (int i = 0; i < TILT_CAL_N; i++) state = tilt_calibrate(&t, flat);
  near("calibrated after TILT_CAL_N", state, 1, 0);
  for (int i = 0; i < 2000; i++) tilt_update(&t, flat, DT);
  near("flat for 10 s: angle", t.angle, 0, 1e-5f);
  near("flat: rate", t.rate, 0, 1e-6f);

  // The +x end rises 4.6 deg in 2 s: gyro y goes negative, accel x up. Positive tilt.
  float a = 0;
  ImuSample s2 = flat;
  for (int i = 0; i < 400; i++) {
    a += 2.3f * DEG * DT;
    s2.ax = 9.94f * sinf(a) - 0.09f; s2.az = 9.94f * cosf(a); s2.gy = 0.015f - 2.3f * DEG;
    tilt_update(&t, s2, DT);
  }
  near("+x end rising: rate > 0", t.rate, 2.3f * DEG, 1e-4f);
  near("+x end up 4.6 deg: angle", t.angle, 4.6f * DEG, 0.05f * DEG);
  s2.gy = 0.016f;                      // held 60 s with a gyro zero that moved 0.001 rad/s
  for (int i = 0; i < 12000; i++) tilt_update(&t, s2, DT);
  near("held 60 s: drift < 0.3 deg", t.angle, 4.6f * DEG, 0.30f * DEG);

  // Vibration along the rail (the cart accelerating) hardly moves it
  tilt_start(&t);
  for (int i = 0; i < TILT_CAL_N; i++) tilt_calibrate(&t, flat);
  s2 = flat;
  float worst = 0;
  for (int i = 0; i < 2000; i++) {
    s2.ax = flat.ax + 0.3f * sinf(6.2832f * 5 * i * DT);
    tilt_update(&t, s2, DT);
    if (fabsf(t.angle) > worst) worst = fabsf(t.angle);
  }
  near("5 Hz shaking, 1.7 deg each way", worst, 0, 0.12f * DEG);

  // The accelerometer reads 1 deg wrong for 1 s (seen on the real board while the cart
  // moved fast): the angle must hardly follow
  tilt_start(&t);
  for (int i = 0; i < TILT_CAL_N; i++) tilt_calibrate(&t, flat);
  s2 = flat; s2.ax -= 9.94f * DEG;
  for (int i = 0; i < 200; i++) tilt_update(&t, s2, DT);
  near("accel 1 deg wrong for 1 s", t.angle, 0, 0.25f * DEG);

  // The sign, on this cart (block test, 23 Dec 2026, motor off, pendulum hanging): with
  // these chip readings the encoder moved by -4.8 deg. The tilt must match it.
  const ImuSample chipFlat = {0.498f, -0.089f, 9.943f, 0, 0, 0};
  const ImuSample chipUp = {0.498f, 0.712f, 9.918f, 0, 0, 0};
  tilt_start(&t);
  for (int i = 0; i < TILT_CAL_N; i++) tilt_calibrate(&t, imu_turn(chipFlat, IMU_TURN_DEG));
  for (int i = 0; i < 12000; i++) tilt_update(&t, imu_turn(chipUp, IMU_TURN_DEG), DT);
  near("same sign as the encoder", t.angle, -4.8f * DEG, 0.3f * DEG);

  // Not flat, or moved during the calibration: refused
  tilt_start(&t);
  s2 = flat; s2.ax = 0.71f;
  for (int i = 0; i < TILT_CAL_N; i++) state = tilt_calibrate(&t, s2);
  near("propped up: refused", state, -2, 0);
  tilt_start(&t);
  for (int i = 0; i < TILT_CAL_N; i++) {
    s2 = flat; if (i > 200) s2.gy += 0.05f;
    state = tilt_calibrate(&t, s2);
  }
  near("moved: refused", state, -1, 0);

  printf("%s\n", failures ? "FAIL" : "PASS");
  return failures ? 1 : 0;
}
