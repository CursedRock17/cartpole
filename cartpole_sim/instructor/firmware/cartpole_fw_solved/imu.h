// imu.h: turn the MPU-6050's raw bytes into numbers. Plain C, so
// firmware/test_imu/test_imu.c can check it on a PC.
#pragma once
#include <stdint.h>

typedef struct {
  float ax, ay, az;                    // m/s^2, gravity included: az = +9.8 lying flat
  float gx, gy, gz;                    // rad/s: roll, pitch and yaw rate
} ImuSample;

// b: the 14 bytes from register 0x3B: accel x y z, temperature, gyro x y z, each a
// signed 16-bit number, high byte first. Scales for +-2 g and +-250 deg/s.
// Returns 0 and leaves *s alone if the accelerometer reads exactly zero on all
// axes: gravity makes that impossible, so the chip is asleep (it lost power).
static int imu_decode(const uint8_t b[14], ImuSample* s) {
  const float ACCEL = 9.80665f / 16384.0f, GYRO = 3.14159265f / 180.0f / 131.0f;
  int16_t r[7];
  for (int i = 0; i < 7; i++) r[i] = (int16_t)((b[2 * i] << 8) | b[2 * i + 1]);
  if (r[0] == 0 && r[1] == 0 && r[2] == 0) return 0;
  s->ax = r[0] * ACCEL; s->ay = r[1] * ACCEL; s->az = r[2] * ACCEL;
  s->gx = r[4] * GYRO;  s->gy = r[5] * GYRO;  s->gz = r[6] * GYRO;   // r[3]: temperature
  return 1;
}

// From the chip's axes (the arrows printed on the GY-521) to the board's: x along the
// rail toward +x, y across it, z up. deg: the angle from the rail's +x to the chip's X
// arrow, counterclockwise seen from above: 0, 90, 180 or -90.
static ImuSample imu_turn(ImuSample c, int deg) {
  const float cs = deg == 0 ? 1 : deg == 180 ? -1 : 0, sn = deg == 90 ? 1 : deg == -90 ? -1 : 0;
  ImuSample b = c;
  b.ax = cs * c.ax - sn * c.ay; b.ay = sn * c.ax + cs * c.ay;
  b.gx = cs * c.gx - sn * c.gy; b.gy = sn * c.gx + cs * c.gy;
  return b;
}
