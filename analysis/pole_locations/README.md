# How the pendulum rebuild moves the poles

17 Dec 2026. Live version (Claude Doc): https://claude.ai/artifact/E1ynVHEZGT22eYrzpTVuwt

The 16 Dec rebuild moves the unstable open-loop pole from 6.08 to 6.37 rad/s (+4.8%), and almost all of that comes from the shorter effective length (l\_e 265 mm to 241 mm), not from the new bearings. Under the existing gains every closed-loop pole stays well inside the left half plane; the fast angle pair actually gets better damped (ζ 0.42 to 0.50 with the PID defaults), which fits the smaller sway measured after the swap.

## What changed in the pendulum

The rebuild made the pendulum lighter at the tip and shorter in effect: J about the pivot fell 18%, l\_e fell 9%. The same rod (26 g) and hub (7 g) are in both; only the end mass and the bearings changed. A parts model of each pendulum reproduces the measured l\_e to within 1.5 mm, so the numbers below hang together.

| Quantity | Old pendulum | New pendulum | Change |
| --- | --- | --- | --- |
| End mass, distance from pivot | 21 g at 303 mm | 20 g at 270 mm | closer to pivot |
| Total pendulum mass | 54 g | 53 g | -2% |
| Centre of mass l\_cg | 185 mm | 171 mm | -8% |
| Inertia about pivot J | 2.65e-3 kg m² | 2.18e-3 kg m² | -18% |
| Effective length l\_e = J / (m l\_cg), measured | 265 mm | 241.4 mm | -9% |
| Gravity rate √(g / l\_e) | 6.08 rad/s | 6.37 rad/s | +4.8% |
| Pivot damping c (effective) | \~3.5e-4 N m s | \~2e-5 N m s | \~17x lower |
| THETA\_TRIM | 0.0114 rad | -0.0171 rad | re-zeroed |

The damping values are estimates. Old: the free-swing fit gave 7.03e-5, but real swing-ups lost energy like about 5x that. New: real swing-ups behave below the lowest damping the swing nets were trained on (about 2e-5).

## Open-loop poles

The unstable pole moves from +6.08 to +6.37 1/s, so a small lean now doubles in 109 ms instead of 114 ms. The course model takes cart acceleration a as its input, so cart mass never appears and the pendulum enters only through l\_e and the friction ratio c / J:

```latex
\ddot\theta = \frac{g}{l_e}\,\theta - \frac{1}{l_e}\,a - \frac{c}{J}\,\dot\theta
\qquad\Rightarrow\qquad
s_{1,2} = -\frac{c}{2J} \pm \sqrt{\Big(\frac{c}{2J}\Big)^2 + \frac{g}{l_e}},\quad s_{3,4} = 0
```

| Case | Poles (1/s) | Time to double |
| --- | --- | --- |
| Old, no friction | +6.08, -6.08, 0, 0 | 114 ms |
| Old, c = 3.5e-4 | +6.02, -6.15, 0, 0 | 115 ms |
| New, no friction | +6.37, -6.37, 0, 0 | 109 ms |
| New, c = 2e-5 | +6.37, -6.38, 0, 0 | 109 ms |

Friction slides both pendulum poles left by c / 2J: 0.066 1/s on the old pivot, under 0.005 on the new one. That is a 1% effect against the 5% from l\_e. The bearings matter a lot for swing-up, where energy lost per swing adds up over seconds, but almost nothing for balancing, where the controller acts within a fraction of a second. The double pole at 0 is the cart (a commanded acceleration integrates twice to x) and does not change.

## Closed-loop poles under the existing gains

Both existing designs assume the guide’s placeholder l\_e = 0.20 m, which neither real pendulum matches; the new pendulum sits closer to it, so its fast pair is closer to the design. The slow cart pair hardly moves. Gains used: the PID defaults Kp 53.9, Kd 6.47, Kpx 0.218, Kdx 0.222 (state feedback a = 11.8 x + 12.0 v + 53.9 θ + 6.47 ω), and the handout LQR a = 23.2 x + 14.2 v + 52.4 θ + 7.2 ω. I assumed the real cart still runs the PID defaults (the Matlab examples use 54 / 6.5); tell me if you retuned.

| Controller | Pendulum | Fast (angle) pair: ωn, ζ | Slow (cart) pair: ωn, ζ |
| --- | --- | --- | --- |
| PID defaults | design, l\_e 0.20 m | 12.0 rad/s, 0.70 | 2.00 rad/s, 0.90 |
| PID defaults | old, 265 mm | 10.9 rad/s, 0.42 | 1.92 rad/s, 0.90 |
| PID defaults | new, 241 mm | 11.3 rad/s, 0.50 | 1.94 rad/s, 0.90 |
| Handout LQR | design, l\_e 0.20 m | 9.3 rad/s, 0.86 | 3.62 rad/s, 0.77 |
| Handout LQR | old, 265 mm | 9.2 rad/s, 0.42 | 3.18 rad/s, 0.82 |
| Handout LQR | new, 241 mm | 9.4 rad/s, 0.54 | 3.27 rad/s, 0.81 |

Why a longer l\_e lowers the damping: the controller’s ω gain acts on the pendulum through 1 / l\_e, so the same Kd buys less damping on a longer pendulum. In the angle loop alone, ζ = Kd / (2 √(l\_e (Kp − g))), which falls as l\_e grows.

The real loop runs at 200 Hz with the SPEED\_FILTER 0.3 ω filter. With those in the model, all poles stay inside the unit circle for both pendulums, and both designs tolerate 5 more samples (25 ms) of extra delay and go unstable at 6 (30 ms), the same for old and new. So the rebuild costs no robustness to delay.

## What it means for each controller

- **PID:** keeps working unchanged and gets a little better damped. This matches the real logs: settled sway fell from 0.6-0.85 mm (3 Dec) to 0.3-0.6 mm after the swap. Redoing the guide’s pole placement (ω1 12 rad/s, ζ1 0.7, ω2 2 rad/s, ζ2 0.9) for the measured l\_e gives Kp 63.6, Kd 8.40, Kpx 0.223, Kdx 0.227 (old pendulum would have been 69.2, 9.60, 0.225, 0.229). Worth trying if you want the designed ζ 0.7 instead of 0.5.
- **LQR:** same picture. Redesigned with the same Q and R for l\_e 241 mm it becomes a = 23.3 x + 14.8 v + 56.0 θ + 8.5 ω, which puts the fast pair back at ζ 0.86. The θ and ω gains grow with l\_e; the cart gains barely move.
- **NN balance (v3):** not analysed here. It was trained on a randomised model and the real balance test after the swap was fine (sway about 0.45 mm). Its linearisation about upright could be put through the same pole calculation if you want it in the comparison.
- **Swing-up:** pole locations say little here. What broke after the rebuild was energy: with the shorter pendulum the same normalised energy crosses the top faster (about 1.56 vs 1.49 rad/s), and the low-friction pivot stopped bleeding off the extra. That is why the nets were retrained (swing net I) rather than the balancers.

One teaching point falls out: for an acceleration-driven cart-pole, the only pendulum number the poles care about is l\_e. Moving mass toward the pivot shortens l\_e and speeds up the unstable pole as √(1 / l\_e), and the gains that scale with l\_e are the angle gains.

## How feedback makes the open loop stable

Feedback stabilises the cart-pole in three moves, each pushing poles left: P gets the angle poles off the unstable real axis, D pulls them into the left half plane, and the position loop pulls the cart’s poles off 0. The figure follows each pole as one gain is turned up from 0 to its default (dark to yellow = gain increasing), for the new pendulum.

![Pole paths as feedback is added](feedback_steps.png)

1. **P on the angle (Kp 0 to 53.9).** With a = Kp θ the angle obeys l\_e θ'’ = (g − Kp) θ. The poles ±√((g − Kp) / l\_e) start at ±6.37, slide together and meet at 0 when Kp = g = 9.81, then split up and down the imaginary axis. That is the “Kp must exceed g” rule: past it the pendulum no longer falls, but it rings forever at 13.5 rad/s (grey curve).
2. **Add D (Kd 0 to 6.47).** Now l\_e s² + Kd s + (Kp − g) = 0, and Kd adds a real part −Kd / 2l\_e. The pair swings off the axis into the left half and ends near −13.4 ± 1.8j: the angle settles cleanly (orange). The cart’s double pole at 0 has not moved, because x and v are not fed back, so the cart keeps rolling at whatever speed it reached.
3. **Add the position loop (Kpx, Kdx 0 to full).** The cart poles leave 0 and become the slow pair at −1.74 ± 0.85j (1.9 rad/s, ζ 0.90): the cart drifts back to centre. The price is that the angle pair is pulled back toward the axis, to −5.7 ± 9.8j (ζ 0.50). This is the guide’s “the position loop eats into the angle loop’s margin” seen as pole motion. All four poles now sit in the left half plane: stable (blue).

The angle overshoots a little in the final loop (blue dips to about −1.4°) because the cart has to move the pendulum’s base back toward centre. Script: `feedback_steps.py` in this folder.

## Pole map and script

The figure shows the open-loop poles (left) and the continuous closed-loop poles under the PID defaults (middle) and handout LQR (right), for the design l\_e, the old pendulum and the new one. The fast pair swings toward the design point as l\_e shrinks; the slow pair stays put.

![Pole maps, old vs new pendulum](pole_map.png)

To rerun or change the numbers: `pendulum_poles.py` in this folder (numpy, scipy, matplotlib). Edit OLD / NEW at the top for other end masses or damping; it prints every table here and writes pole\_map.png. Full output is in `results.txt`.
