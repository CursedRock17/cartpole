# Monitoring the cart-pole from Matlab

Dec 10, 2026 · @Nino

## Overview

Everything the Python tools do over the USB cable can be done from Matlab: the firmware speaks plain JSON lines, so any program that can open a serial port can watch and drive the cart. The toolkit in the project folder `matlab_serial/` is the Matlab twin of `real_cartpole.py` and `run_real_controller.py`, and it writes logs in exactly the Python CSV format, so `compare_controllers.py`, `sway_jitter.py` and the other analysis scripts read Matlab logs unchanged.

| File | What it does | Python twin |
| --- | --- | --- |
| `CartPoleSerial.m` | Connection class: commands, telemetry, recording | `real_cartpole.py` (`RealCartPole`) |
| `monitor_cartpole.m` | Watch live without changing the mode; save the rows | none |
| `run_real_controller.m` | Balance with pid or nn (or swing up), live plot, save, summary | `run_real_controller.py` |
| `command_examples.m` | One `%%` section per serial command | Python prompt examples |
| `cp_save_csv.m` / `cp_load_csv.m` | Write / read logs in the Python format | `save_csv` / `bench.load_csv` |
| `cp_summary.m` | Balanced time, RMS lean, cart excursion, RMS acceleration | end of `run_real_controller.py` |
| `plot_cartpole_log.m` | Plot any saved log (Matlab or Python) | none |
| `cp_live_plot.m` | The live plot used by the two scripts | none |

**Requirements:** Matlab R2019b or newer (`serialport`, `jsondecode`, `jsonencode` are in base Matlab). No toolbox is needed for the real cart. The optional simulator link (`"fake"`) uses `udpport` from the Instrument Control Toolbox. The same files also run in GNU Octave 8 after `pkg load instrument-control`.

**Tested:** in GNU Octave 8.4 against `fake_cartpole.py` (the course simulator), through a virtual serial port and through UDP: PID balancing at 200 Hz with no lost rows, kicks, gain changes, velocity moves and error replies. The Python tools read the resulting CSVs and compute the same numbers. Not yet run on the real ESP32 or in Matlab itself.

## The serial protocol

The ESP32 reads one JSON object per line at **921600 baud** (8 data bits, no parity, 1 stop bit) and answers with one JSON object per line. Every line ends with a newline (`\n`, byte 10). Lines that do not start with `{` are plain text for people: the start-up banner, the `sg ...` readings while homing. Firmware 1.4.x, `cartpole_fw.ino`.

### Commands (PC to cart)

| Command line | Effect | Reply |
| --- | --- | --- |
| `{"cmd":"ping"}` | Is anyone there? | `{"pong":"cartpole 1.5.0","mode":"idle"}` |
| `{"cmd":"status"}` | Mode, homed, gains, network ids, encoder, config | one object with `version`, `mode`, `homed`, `gains`, `nn_trained`, `nn_id`, ... |
| `{"cmd":"mode","mode":"pid"}` | `idle`, `off`, `vel`, `pid`, `nn`, `swing`, `nnswing` | `{"ok":"mode","mode":"pid"}` |
| `{"cmd":"mode","mode":"nnswing","catch":"nn"}` | Swing-up, caught by the network instead of the PID | `{"ok":"mode",...}` |
| `{"cmd":"home"}` | StallGuard homing at the end stop, then x = 0 | `{"ok":"home"}`, later `{"homed":true,"x":0,"err":...}` |
| `{"cmd":"zero_x"}` | This cart position is x = 0 (instead of homing) | `{"ok":"zero_x"}` |
| `{"cmd":"v","v":0.10,"ms":100}` | Cart speed in m/s (mode `vel`); optional exact duration | none |
| `{"cmd":"accel","a":15}` | Step ramp limit, m/s² | `{"ok":"accel"}` |
| `{"cmd":"gains","kp":54,"kd":6.5}` | Any of kp ki kd kpx kix kdx (not saved on the board) | `{"ok":"gains"}` |
| `{"cmd":"kick","a":4,"ms":50}` | Push while pid or nn balances | `{"ok":"kick"}` |
| `{"cmd":"stream","hz":200}` | Telemetry rate; 200 = every control step, 0 = off | `{"ok":"stream"}` |
| `{"cmd":"shadow","on":1}` | Also run the network and report its output | `{"ok":"shadow"}` |
| `{"cmd":"enc"}` | Pendulum encoder check | `{"enc":"ok","magnet":...,"i2c_errors":0,...}` |
| `{"cmd":"imu"}` | IMU on the wooden board (1.5.0, [base_imu.md](base_imu.md)) | `{"imu":"ok","who":104,"ax":...,"imu_errors":0,...}` |
| `{"cmd":"zero_pend"}` | Pendulum hangs still: this is theta = π | `{"ok":"zero_pend"}` |
| `{"cmd":"res","on":0}` | Residual network on/off (1.4.x) | `{"res":"off","res_id":...}` |

A refused command answers `{"error":"...","mode":"..."}`, for example `not homed: send home or zero_x first`. Every mode except `idle` and `off` needs the cart homed or zeroed since power-up. A fault, such as the pendulum falling or the cart reaching the soft limit, arrives unasked as `{"fault":"fell","x":...,"theta":...}`, and the cart goes to `idle`.

### Telemetry (cart to PC)

While streaming, the cart sends one row per control step (200 Hz), or every k-th step at a lower rate:

```
{"n":53422,"t":267.11,"x":0.0123,"v":0,"th":0.0484,"w":-0.2967,"vc":0.0042,"a":0.833,"nn":0.0291,"m":"pid","arm":true}
```

| Field | Meaning | Unit | When present |
| --- | --- | --- | --- |
| `n` | Control step counter since power-up | steps | always (marks a telemetry row) |
| `t` | ESP32 clock | s | always |
| `x`, `v` | Cart position and speed (0 = rail center) | m, m/s | always |
| `th`, `w` | Pendulum angle (0 = upright, π = hanging) and rate | rad, rad/s | always |
| `vc`, `a` | Speed and acceleration commanded this step | m/s, m/s² | always |
| `k` | Kick acceleration acting this step | m/s² | during a kick |
| `nn` | Network output (normalized action) | -1..1 | mode nn/nnswing, or shadow on |
| `ix` | Network's integral of x input | m·s | 6-input networks |
| `r` | Residual network action | m/s² | nn with residual on |
| `ax`, `ay`, `az` | Acceleration of the wooden board, gravity included | m/s² | IMU connected (1.5.0) |
| `gx`, `gy`, `gz` | Turn rate of the wooden board: roll, pitch, yaw | rad/s | IMU connected (1.5.0) |
| `m`, `arm` | Mode name; controller has taken over | text, true/false | always |

A row is telemetry if and only if it has `n`. A jump in `n` larger than the stream step means rows were lost on the way, which the summary reports. At 200 Hz the stream is about 30 kB/s, plus up to about 20 kB/s with the IMU, well inside 921600 baud.

## Connecting from Matlab

`CartPoleSerial` opens the port, waits until the board answers a ping, and from then on sorts everything that arrives into telemetry and replies. Close the Arduino Serial Monitor and any Python script first: only one program can hold a serial port.

```matlab
serialportlist("available")      % COM5 on Windows, /dev/ttyUSB0 on Linux, /dev/cu.usbserial-... on a Mac
cp = CartPoleSerial("COM5");     % prints: Connected: cartpole 1.4.1 on COM5
st = cp.status()                  % mode, homed, gains, nn_id, enc, ...
clear cp                          % stream off, cart held still, port freed
```

What the class does underneath, in plain Matlab, is short enough to write by hand:

```matlab
s = serialport("COM5", 921600, "Timeout", 0.1);
setDTR(s, false); setRTS(s, false);   % keep the ESP32's auto-reset quiet
write(s, [uint8('{"cmd":"status"}') 10], "uint8");   % 10 = newline
pause(0.2);
txt = char(read(s, s.NumBytesAvailable, "uint8"));
lines = strsplit(strtrim(txt), newline);
st = jsondecode(lines{end})
```

Three details matter:

1. **The board may reset when the port opens.** Many ESP32 boards wire DTR and RTS to their reset circuit. The class lowers both, then pings for up to 5 s, so a reset only costs a second or two. Text lines from the boot banner are printed, not parsed.
2. **Read in bulk, not line by line.** At 200 rows per second, a callback per line (`configureCallback(s, "terminator", ...)`) or one `readline` per row falls behind. `cp.poll()` instead reads every byte waiting, splits on newlines, keeps an unfinished last line for next time, and decodes each complete line with `jsondecode`. Call it every 10–50 ms; the record and plot loops do.
3. **`catch` is a Matlab keyword**, so it cannot be a struct field for `jsonencode`. The class writes the `mode` command with `catch` as text. Any other command can be sent as a struct, or as raw JSON text: `cp.send('{"cmd":"ping"}')`.

Without hardware, start the simulator in the `cartpole_sim` folder with `python fake_cartpole.py --upright` and connect with `CartPoleSerial("fake")`. The simulator answers over UDP on 127.0.0.1 with the same messages.

## Live monitoring

`monitor_cartpole.m` watches the cart without changing what it does: open it, set `port` at the top, press Run. It prints the status and gains, turns the stream on (100 Hz by default) and plots three traces over the last 10 s: pendulum angle in degrees, cart position in mm and the acceleration command. The title shows the mode, whether a controller is armed, and the latest angle and position. Turn the pendulum by hand and theta follows. Close the figure to stop; the rows are saved to `logs/monitor_<time>.csv`.

The loop at its heart is the pattern for any live display:

```matlab
cp.stream(100);
cp.startRecording();
h = cp_live_plot(cp, [], 10);       % figure, 3 axes, 10 s window
while ishandle(h.fig)
    cp.poll();                       % take in what has arrived
    h = cp_live_plot(cp, h);         % redraw, at most 10 times a second
    pause(0.02);
end
log = cp.stopRecording();
```

The plot updates existing line objects (`set(h, 'XData', ..., 'YData', ...)`) instead of calling `plot` again, and redraws at most 10 times a second. Reading must stay ahead of the data: drawing every row at 200 Hz would make Matlab fall behind and the rows would pile up in the serial buffer.

To read single values instead of plotting, use `s = cp.read()`: it polls and returns the latest row as `t, x, v, theta, omega, mode, armed, n`. All recorded rows are in `cp.Data` (one column per field, in the order of `CartPoleSerial.FIELDS`) and `cp.Modes`, or as named columns from `cp.getLog()`.

## Sending commands and running a controller

Each serial command is one method; the ones that expect a reply wait up to 1 s for it and raise a Matlab error if the cart answers `{"error":...}`. `command_examples.m` has one `%%` section per command; run them one at a time with Ctrl+Enter, since some move the cart.

| Method | Sends | Notes |
| --- | --- | --- |
| `cp.ping()`, `cp.status()` | `ping`, `status` | Nothing moves |
| `cp.home()` / `cp.zeroX()` | `home` / `zero_x` | Needed once after power-up before any mode but idle/off |
| `cp.ensureHomed()` | `status`, then `home` if you type y | As in the Python scripts |
| `cp.setMode("pid")` | `mode` | Also `"nn"`, `"vel"`, `"swing"`, `"nnswing"`; `cp.setMode("nnswing", "nn")` sets the catcher |
| `cp.idle()` / `cp.off()` | `mode idle` / `mode off` | `off` frees the cart and clears homing |
| `cp.setVelocity(0.05, 400)` | `v` | Mode vel; resend within 2 s, or give ms |
| `cp.setGains("kp", 54, "kd", 6.5)` | `gains` | Also accepts a struct |
| `cp.kick(4, 50)` | `kick` | Only while pid or nn is armed |
| `cp.stream(200)`, `cp.shadow(true)` | `stream`, `shadow` |  |
| `cp.enc()`, `cp.zeroPend()`, `cp.setAccel(15)`, `cp.residual(false)` | `enc`, `zero_pend`, `accel`, `res` |  |
| `cp.send(...)` | anything | Struct or raw JSON text, no waiting |

### A balancing run

`run_real_controller.m` does what `run_real_controller.py` does, plus a live plot:

```matlab
run_real_controller("COM5", "pid")                                  % 20 s
run_real_controller("COM5", "pid", "gains", struct("kp", 54, "kd", 6.5))
run_real_controller("COM5", "nn", "seconds", 30)
run_real_controller("COM5", "pid", "shadow", true)
run_real_controller("COM5", "nnswing", "catchWith", "nn")
```

1. It connects, checks the encoder and (for nn) that a trained network is flashed, homes if needed, sets any gains, and streams at 200 Hz.
2. pid, nn: the cart holds still while you lift the pendulum slowly; within 3° of upright the controller arms and the script says let go. swing, nnswing: the pendulum must hang still; press Enter and it swings up.
3. It records for the given time with the live plot, sets idle, saves `logs/<mode>_real_<time>.csv` and prints the summary.

If anything stops the script (an error, Ctrl+C), the connection's cleanup still turns the stream off and holds the cart in idle.

### Commands during a recording

`cp.record(seconds, every)` calls `every(t)` about every 10 ms, so a test can change commands while it logs. A speed step in vel mode:

```matlab
cp.setMode("vel"); cp.stream(200);
log = cp.record(1.5, @(t) cp.setVelocity(0.08 * (t > 0.3 && t < 0.8)));
cp.idle();
```

## Saving and reading logs

`cp_save_csv(log, path)` writes the same CSV as the Python `save_csv`, so a log made in Matlab can go straight into `compare_controllers.py`, `sway_jitter.py`, `check_shadow.py` or `fit_from_logs.py`:

```csv
t,x,v,theta,omega,v_cmd,a_cmd,nn,mode,armed,n,kick
0,0,0,0.01994175,0,0,0,,pid,True,5,
0.005,0,0,0.01994175,0,0,0,,pid,True,6,
3.005,-0.002476478,0.02089443,-0.001533981,-0.05541279,0.02089443,0.3774564,,pid,True,605,4
```

- `t` starts at 0 (seconds since the first row); the others are as sent, up to 7 significant digits.
- The telemetry names are spelled out: `th` becomes `theta`, `w` omega, `vc` v\_cmd, `a` a\_cmd, `m` mode, `arm` armed (`True`/`False`), `k` kick.
- A value the row did not carry is an empty field. `ix` is added as a last column when a 6-input network ran, and `r` when the residual network acted.

`log = cp_load_csv(path)` reads any of these logs, from Matlab or Python, into a struct of columns (`log.t`, `log.theta`, `log.mode`, `log.armed`, ...). `plot_cartpole_log(path)` plots one, shading the armed rows and marking kicks, and prints the summary.

`cp_summary(log, "pid")` prints the numbers `run_real_controller.py` prints, from the rows where that controller was armed: balanced time, RMS and largest lean (deg), mean and largest |x| (mm), RMS acceleration command (m/s²). It also counts rows lost in transit from gaps in `n`; a clean 200 Hz run loses none.

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `no answer from the cart-pole on COM5` | Port held by the Serial Monitor or a Python script, or the wrong port | Close them; check `serialportlist("available")` |
| `Unable to connect to the serialport device` | Same as above, or a stale `cp` still open in the workspace | `clear cp` (or `clear all`) and reconnect |
| One garbled `[cart-pole] ...` line at connect | The tail of an earlier stream or the boot banner | Harmless: text lines are printed, not parsed |
| `cart-pole says: not homed` | No `home` or `zero_x` since power-up, or mode `off` was used | `cp.home()` or `cp.zeroX()` |
| `cart-pole says: encoder: no magnet` | AS5600 fault | `cp.enc()`; build guide section 8.4 |
| Summary warns of lost rows | Matlab drew or computed too much between polls | Poll every 10–50 ms; redraw at most 10 Hz; close other heavy programs |
| `FAULT: fell` or `FAULT: rail` | The controller let go | The rest of the log is the idle cart; the summary counts armed rows only |

## Exercises

1. With the motor in `idle`, run `monitor_cartpole.m` and turn the pendulum slowly through a full circle. Where does theta wrap from +π to −π, and why does the firmware report hanging as π?
2. Stream at 50, 100 and 200 Hz for 5 s each. From the `n` and `t` columns, measure the actual row spacing and jitter. Which clock would you trust for timing analysis, and why?
3. In vel mode, record a 0.08 m/s step (the `every` example). Compare `v` with `vc` and estimate the step generator's acceleration limit; check it against `the accel field of cp.status()`.
4. Balance with pid for 30 s and save the log from Matlab. Run `sway_jitter.py` and `compare_controllers.py` on it, and check that their numbers match `cp_summary`.
5. Change `kd` with `cp.setGains` between two runs. Plot both logs with `plot_cartpole_log` and explain the difference in RMS lean and RMS acceleration.
6. Write a Matlab function that kicks the balancing cart at 2, 4, 6 and 8 m/s², 3 s apart, and reports the largest kick it survives (compare with `compare_controllers.py`'s kick ladder).
