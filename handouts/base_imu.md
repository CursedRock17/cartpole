# Measuring a moving base

Dec 22, 2026 · firmware 1.5.1 or later · goes with step 8 onward

The cart-pole stands on a wooden board. Here the board itself moves: a cam on a separate stepper motor lifts one side of it. An MPU-6050 on the board measures that motion on six axes, and the firmware sends the readings with the usual telemetry. No controller uses them yet.

Not yet confirmed on the real cart-pole: the numbers marked *unconfirmed* below are calculated or come from the simulation.

## Wire it

The MPU-6050 comes on a small board, the GY-521. Four of its pins are used.

| GY-521 | ESP32 DevKit V1 | |
| --- | --- | --- |
| VCC | 3V3 | |
| GND | GND | |
| SCL | D22 | shared with the AS5600 |
| SDA | D21 | shared with the AS5600 |

Both sensors share the same two I2C wires. Every I2C message starts with an address, and only the chip with that address answers: 0x68 for the MPU-6050, 0x36 for the AS5600. The firmware reads one, then the other. Leave AD0 unconnected, which keeps the address at 0x68.

## Mount it

Fix the GY-521 flat on the board, components up, so that it cannot rock. Turn it so the pin header runs along the rail, on the side away from the pendulum. The printed X arrow then points toward the pendulum side, and the Y arrow along the rail toward +x.

The firmware turns the readings so that they follow the rail, not the chip:

| Axis | Direction | Turning about it |
| --- | --- | --- |
| x | along the rail, toward +x | roll |
| y | across the rail, away from the pendulum | pitch |
| z | up | yaw |

If you mount it another way, change `IMU_TURN_DEG` in `config.h`: the angle from the rail's +x to the chip's X arrow, counterclockwise seen from above. `IMU_X_MM`, `IMU_Y_MM` and `IMU_Z_MM` record where the chip sits, measured from the board's center of gravity. They are only reported for now.

## Check it

Type these in the Serial Monitor (921600 baud, line ending "Newline"):

1. `imu`. It prints one reading and must start with `imu ok`. Lying still, accel z is about 9.8 m/s² and the other five are near 0. A small constant offset is normal.
2. `imu watch`, then move the board by hand. It prints 10 readings a second until you type another command. In the table below, `gx` is gyro x, `ay` is accel y, and so on.

| Do this | These change |
| --- | --- |
| Lift the long side away from the pendulum | `gx` goes positive while it rises, `ay` goes positive and stays |
| Lift the +x end of the rail | `gy` goes negative while it rises, `ax` goes positive and stays |
| Turn the board flat on the table | `gz` |
| Raise and lower it, kept level | `az` |

If `gx` and `gy` are swapped, `IMU_TURN_DEG` is wrong. `imu not found` means wiring: check the four wires, then type `imu` again. The cart-pole works normally without the IMU; telemetry then leaves the six fields out.

## Calibrate it

Calibrating an IMU is less about ticking boxes and more about trusting your data. Remove the offsets, check the scale against a known reference, confirm the axes point where you think they do, and go only as far as your application needs.

1. **Offsets.** Let the board warm up for a few minutes, check with a level beside the IMU that it lies flat, and record it untouched for 60 s. The mean of each gyro axis is its offset; so are the means of accel x and y, if the board really is level. Measure the gyro again at the start of each session, 10 s is enough: its offset changes with temperature.

   ```bash
   python test_base_motion.py --port auto --seconds 60
   mv logs/base_motion.csv logs/still.csv
   ```

   The result `no tilt` is correct here. The `mv` keeps the next recording from overwriting this one.
2. **Scale.** Prop one side on a solid block and read the angle from a level. The angle from the accelerometer, atan2(accel x, accel z) for a rail end, minus the same angle lying flat, should agree.
3. **Axes.** Check the signs with the table above.

On the reference cart-pole, 23 Dec 2026: gyro offsets +0.0182, +0.0148 and -0.0217 rad/s; accel x -0.089 and accel y -0.498 m/s² with the board level. Propped to 4.6° by the level, the accelerometer gave 4.62° and the summed gyro 4.77°. These belong to that chip as mounted: measure your own.

The full method for an accelerometer rests it in six positions, each axis up and then down, which separates offset from scale. It is not needed for tilts this small: a 1.5% scale error at 4.6° is 0.07°.

## Measure the motion

Stop any controller and let the pendulum hang, or take it off. Start the cam and let it reach a steady speed. Close the Serial Monitor, then, in the `cartpole_sim` folder:

```bash
python test_base_motion.py --port auto --lever 0.40
```

`--lever` is the distance in meters from the edge the board turns on to the cam. Measure yours. The script records 20 s and prints the motion on all six axes, then the tilt, how often it repeats and how high the cam lifts. It saves `logs/base_motion.csv`; read it again with `--analyse logs/base_motion.csv`.

To try the script without hardware, run `python fake_cartpole.py` in a second terminal and use `--port fake`. That board lies still, so the answer is `no tilt`.

## What the cam does to the board

Lifting one side tilts the board about the opposite edge. The angle is about lift / lever: 10 mm over 400 mm is 1.4°.

| Cam under | The board | Look at | What the pendulum feels |
| --- | --- | --- | --- |
| a long side | rolls | gyro x, accel y | almost nothing: it tips along its own axis |
| one end of the rail | pitches | gyro y, accel x | the tilt itself: the AS5600 measures from the board, so the true lean is theta plus the board's pitch |

- **Accel z shows least.** With that 10 mm cam at 0.5 turns per second, the middle of the board moves only ±2.5 mm. That is 0.025 m/s², while the tilt changes accel y by about 0.25 m/s² from end to end (*unconfirmed*).
- **None of the six is a position.** A gyro gives a turn rate, an accelerometer gives acceleration plus gravity. The script gets the lift from the tilt and the lever.
- **With the cam under a rail end, stay well below 1 turn per second.** The pendulum's own swing is close to 1 Hz. In a simulation without pivot friction, a 10 mm cam at 1 Hz made the hanging pendulum swing 25° from end to end (*unconfirmed*).

## Exercises

1. Hold the board still at an angle. Which readings change, and which do not? Why can't the gyro alone tell you the angle?
2. Run the cam at two speeds. The lift stays the same: what happens to the gyro reading, and why?
3. The tilt from the accelerometer drifts away from the gyro's as the cam speeds up. Where does the difference come from?
