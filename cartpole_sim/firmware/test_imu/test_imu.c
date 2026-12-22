// test_imu.c: check that imu.h turns the MPU-6050's 14 bytes into the right numbers.
// Runs on your PC, no ESP32 needed:
// (it lives outside the sketch folder so the Arduino IDE does not try to build it)
//     cd firmware/test_imu
//     gcc -O2 -Wall -I../cartpole_fw test_imu.c -lm -o test_imu && ./test_imu
#include <stdio.h>
#include <math.h>
#include "imu.h"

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

  printf("%s\n", failures ? "FAIL" : "PASS");
  return failures ? 1 : 0;
}
