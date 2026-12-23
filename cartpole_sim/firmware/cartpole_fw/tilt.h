// tilt.h: how far the wooden board leans along the rail, from the IMU. Plain C, so
// firmware/test_imu/test_imu.c can check it on a PC.
//
// The AS5600 measures the pendulum from the BOARD, so on a tilted board theta is not
// the lean from vertical. True lean = theta - angle, its rate = omega - rate.
//
// The gyro follows fast motion, but adding it up drifts. The accelerometer does not
// drift, but every shake of the cart moves it. So: add up the gyro, and pull the sum
// slowly (TILT_TAU) toward the accelerometer's angle.
#pragma once
#include <math.h>
#include "imu.h"

#define TILT_TAU    5.0f               // s: longer = trust the gyro more. At 1 s, a fast cart
                                       // pulled the angle 1 deg off on the real board
#define TILT_CAL_N  400                // readings averaged with the board flat (2 s)
#define TILT_STILL  0.02f              // rad/s: gyro y may vary this much meanwhile
#define TILT_FLAT   0.05f              // rad (~3 deg): a larger zero means it is not flat

typedef struct {
  float angle, rate;                   // rad, rad/s: positive = the +x end is up
  float zero, gyro0;                   // what a flat, still board reads
  float sumX, sumZ, sumG, minG, maxG;
  int n;
} Tilt;

static void tilt_start(Tilt* t) { Tilt z = {0}; *t = z; }

// Call with each reading while the board lies flat and still.
// 0 = not finished, 1 = ready, -1 = it moved, -2 = it is not flat.
static int tilt_calibrate(Tilt* t, ImuSample s) {
  if (t->n == 0) t->minG = t->maxG = s.gy;
  if (s.gy < t->minG) t->minG = s.gy;
  if (s.gy > t->maxG) t->maxG = s.gy;
  t->sumX += s.ax; t->sumZ += s.az; t->sumG += s.gy;
  if (++t->n < TILT_CAL_N) return 0;
  t->zero = atan2f(t->sumX, t->sumZ);
  t->gyro0 = t->sumG / t->n;
  if (t->maxG - t->minG > TILT_STILL) return -1;
  if (fabsf(t->zero) > TILT_FLAT) return -2;
  return 1;
}

static void tilt_update(Tilt* t, ImuSample s, float dt) {
  t->rate = -(s.gy - t->gyro0);        // +x end rising = turning negative about y
  t->angle += t->rate * dt;
  t->angle += dt / (TILT_TAU + dt) * (atan2f(s.ax, s.az) - t->zero - t->angle);
}
