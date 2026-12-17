# LQR for the Cartpole: From Theory to Gains

Dec 5, 2026 · @Nino

## Overview

The Linear Quadratic Regulator (LQR) turns "how much do I care about each error, and how much does control effort cost?" into the best possible gains for a linear system. For the course cart-pole, it produces the same kind of controller as the Step 11 PID cascade (one acceleration from x, v, θ and ω), but the four gains come out of a single optimization instead of hand-placed poles.

This handout sits between Step 11 (PID) and Step 12 (RL). It uses the course's own model and conventions: the stepper makes the **cart acceleration a** the input, the loop runs at **200 Hz (5 ms)**, x is positive toward the idler, and θ = 0 is upright, positive when leaning toward +x.

By the end you should be able to:

1. Write a linear system in state-space form and say what Q and R in an LQR cost mean.
2. Explain where the gain K comes from (the Riccati equation) without solving it by hand.
3. Linearize the cart-pole about upright and write its A and B matrices.
4. Choose Q and R for the cart-pole, compute K in a few lines of Python, and predict how the gains move when you change them.
5. Explain why the Step 11 PID is already a state-feedback controller, and why the Step 12 reward is close to an LQR cost.

## Part 1: LQR in general

### From the system to ẋ = Ax + Bu

Every state-space model starts as a description of the physical system: what moves, what the controller commands, and the laws that connect them. The diagram shows where each piece sits in the course loop before any matrices appear.

*Diagram: LQR closes the loop: the measured state is fed back through K (the closed loop · plant, sensors, state feedback −K)*

Read it left to right. The controller compares the measured state x̂ with the reference (upright and centered, so x\_ref = 0) and outputs u = −K·e, the cart acceleration. A disturbance d, such as a kick, adds to it. The plant is the physical cart-pole; inside the dashed box, its linear model ẋ = Ax + Bu is what LQR designs against. The sensors close the loop, and they add their own errors δ: zero offset, rail tilt and quantization.

Getting from the plant box to ẋ = Ax + Bu takes four steps.

1. **Write the equations of motion.** Newton's laws give second-order equations. For the course cart the stepper sets the acceleration, so the cart obeys x'' = a, and taking moments about the pivot gives l\_e·θ'' = g·sin θ − a·cos θ (derived in Part 2).
2. **Choose the state.** Each second-order coordinate needs its position and its velocity to predict the future: x = \[x, v, θ, ω\], with input u = a.
3. **Rewrite as first-order equations.** One equation per state gives the nonlinear model ẋ = f(x, u):

```latex
\dot x = v, \qquad \dot v = a, \qquad \dot\theta = \omega, \qquad \dot\omega = \frac{g\sin\theta - a\cos\theta}{l_e}
```

4. **Linearize about the operating point.** Upright and at rest (x = v = θ = ω = 0, a = 0) is an equilibrium, because f = 0 there. Near it, a first-order Taylor expansion keeps only the slopes, and the slopes form A and B:

```latex
A = \left.\frac{\partial f}{\partial \mathbf{x}}\right|_{0}, \qquad B = \left.\frac{\partial f}{\partial u}\right|_{0}, \qquad \frac{\partial \dot\omega}{\partial \theta}\Big|_0 = \frac{g}{l_e}, \qquad \frac{\partial \dot\omega}{\partial a}\Big|_0 = -\frac{1}{l_e}
```

Every other slope is 0 or 1, which gives the A and B written out in Part 2. From here on, x means the small deviation from upright, and the model is only trusted while that deviation stays small (Part 2 puts the limit near 8°).

### State space: everything in one vector

A state-space model collects every quantity needed to predict the future into a state vector **x**, and writes the dynamics as first-order equations. Near an operating point most systems are well described by a linear model:

```latex
\dot{\mathbf{x}} = A\,\mathbf{x} + B\,u
```

A (n × n) says how the state evolves on its own. B (n × m) says how the input u pushes it. The open-loop system is unstable if any eigenvalue of A has a positive real part. For the upright cart-pole one does, at +7 per second.

**State feedback** uses the whole state to choose the input, with one gain per state:

```latex
u = -K\,\mathbf{x} \quad\Rightarrow\quad \dot{\mathbf{x}} = (A - BK)\,\mathbf{x}
```

The closed-loop poles are the eigenvalues of A − BK. If the system is *controllable*, K can put them anywhere. That freedom is also the problem: with four states there are four gains, and pole placement makes you pick four pole locations without telling you which choice is gentle on the motor or robust to a bad model. LQR replaces "where do I want the poles?" with "what do I care about?".

### The cost: what "good" means

LQR picks the K that minimizes a cost added up over the whole future:

```latex
J = \int_0^{\infty} \left( \mathbf{x}^{\mathsf T} Q\,\mathbf{x} + u^{\mathsf T} R\,u \right) dt
```

- **xᵀQx** charges for being away from the goal. Q is usually diagonal, so it is a weighted sum of squared errors: Q₁₁x₁² + Q₂₂x₂² + … A large Qᵢᵢ means "get this state to zero quickly".
- **uᵀRu** charges for control effort. A large R means "use the actuator gently".
- Q must be positive semidefinite and R positive definite. Squaring makes big errors cost far more than small ones, and it is what makes the math come out in closed form.

Only the *ratio* of Q to R matters. Multiplying both by 10 gives exactly the same K.

### The answer: the Riccati equation and the gain K

For a linear model and a quadratic cost, the optimal controller is always linear state feedback, u = −Kx, with

```latex
K = R^{-1} B^{\mathsf T} P
```

where P is the symmetric positive-definite solution of the **continuous algebraic Riccati equation (CARE)**:

```latex
A^{\mathsf T} P + P A - P B R^{-1} B^{\mathsf T} P + Q = 0
```

P has a meaning worth remembering: the minimum cost from any starting state x₀ is J\* = x₀ᵀPx₀. It is a "cost-to-go" map, the same idea as the value function in reinforcement learning. You never solve the CARE by hand beyond 1 × 1 examples: `scipy.linalg.solve_continuous_are`, MATLAB's `lqr`, or python-control's `control.lqr` do it in microseconds.

**Discrete time.** The real controller runs every Ts = 5 ms. For a sampled system xₖ₊₁ = A\_d xₖ + B\_d uₖ the cost becomes a sum, and the discrete algebraic Riccati equation (DARE) gives

```latex
K_d = (R + B_d^{\mathsf T} P B_d)^{-1} B_d^{\mathsf T} P A_d
```

At 200 Hz the continuous and discrete gains differ by a few percent, but designing with the discrete version is the honest choice because that is what the ESP32 runs.

### A one-state example you can do by hand

Take ẋ = a x + u, with a > 0 (unstable), and cost weights q and r. The CARE is a scalar quadratic, 2aP − P²/r + q = 0, so

```latex
P = r\left(a + \sqrt{a^2 + q/r}\right), \qquad K = \frac{P}{r} = a + \sqrt{a^2 + q/r}, \qquad a - K = -\sqrt{a^2 + q/r}
```

Three lessons carry straight over to the cart-pole:

1. **The closed loop is always stable** (a − K < 0) whatever positive q and r you choose. LQR never hands you an unstable design for a controllable model.
2. **Cheap control (q/r → 0) still stabilizes.** K → 2a: the controller does the least it can, which is to mirror the unstable pole to −a.
3. **Expensive errors (q/r large) make it faster**, but only as the square root: four times the weight gives roughly twice the speed and twice the gain.

### Tuning intuition

| You want | Change | What happens |
| --- | --- | --- |
| A state corrected faster | Raise its Qᵢᵢ | Its gain grows, closed-loop poles move left, more actuator use |
| Gentler, less jittery control | Raise R | All gains shrink, poles move toward the slowest stable choice |
| A first guess with sensible units | Bryson's rule: Qᵢᵢ = 1/(largest acceptable xᵢ)², R = 1/(largest acceptable u)² | Each term is about 1 at the edge of what you accept |
| Twice as fast | About 4 times the Q/R ratio | Square-root scaling, as in the one-state example |

**Guaranteed robustness, with a catch.** Continuous-time LQR with the full state measured has an infinite upward gain margin, at least 50% downward gain margin, and at least 60° phase margin. Those guarantees disappear once the state is filtered, delayed or estimated, which is exactly the situation on the real cart-pole. Part 2 returns to this.

## Part 2: the cart-pole as a state-space model

### State and conventions

The state is the four numbers every course controller already reads (student guide section 4.2, PID guide section 11.1):

```latex
\mathbf{x} = \begin{bmatrix} x & v & \theta & \omega \end{bmatrix}^{\mathsf T}, \qquad u = a
```

| Symbol | Meaning | Units | Where it comes from on the real cart |
| --- | --- | --- | --- |
| x | Cart position, 0 = rail center, + toward the idler | m | Step count since homing × STEP\_M (about 12.5 µm) |
| v | Cart speed | m/s | The step generator's current rate × STEP\_M |
| θ | Pendulum angle, 0 = upright, + leaning toward +x | rad | AS5600, 12 bits (0.088° per count) |
| ω | Pendulum angular velocity | rad/s | Difference of θ over 5 ms, low-pass filtered (SPEED\_FILTER = 0.3) |
| a | Cart acceleration (the input) | m/s² | Integrated into a speed command every 5 ms, clamped to A\_MAX = 15 m/s² |

### Why acceleration is the input

Textbooks and Gymnasium push the cart with a force F, which couples the cart and pendulum equations through the cart mass M. The course cart is driven by a stepper: the firmware sets a step rate, so it decides the cart's speed directly and its acceleration by ramping that speed. As long as the motor has the torque (the force budget of model verification section 10.3.2), the cart obeys ẍ = a exactly. The cart's mass, the belt and the rotor inertia drop out of the control problem.

### The nonlinear pendulum equation

Riding on the cart, the pendulum feels gravity and a backward pseudo-force m·a at its center of mass. Taking moments about the pivot and dividing by m·l\_cg (PID guide section 11.1):

```latex
l_e\,\ddot\theta = g\sin\theta - a\cos\theta, \qquad l_e = \frac{I}{m\,l_{cg}}
```

l\_e is the equivalent length: the length of a point-mass pendulum that swings the same way. Your l\_e comes from the free-swing test in model verification section 10.3.1. This handout uses the course's example value, **l\_e = 0.20 m**.

### Linearizing about upright

LQR needs a linear model. Near θ = 0, sin θ ≈ θ and cos θ ≈ 1 (both under 1% error up to about 8°), which gives l\_e·θ̈ = g·θ − a. Writing each state's rate of change:

```latex
\frac{d}{dt}\begin{bmatrix} x \\ v \\ \theta \\ \omega \end{bmatrix}
= \underbrace{\begin{bmatrix} 0 & 1 & 0 & 0 \\ 0 & 0 & 0 & 0 \\ 0 & 0 & 0 & 1 \\ 0 & 0 & g/l_e & 0 \end{bmatrix}}_{A}
\begin{bmatrix} x \\ v \\ \theta \\ \omega \end{bmatrix}
+ \underbrace{\begin{bmatrix} 0 \\ 1 \\ 0 \\ -1/l_e \end{bmatrix}}_{B} a
```

With l\_e = 0.20 m, g/l\_e = 49.05 s⁻² and −1/l\_e = −5 m⁻¹.

**What A tells you.** Its eigenvalues are 0, 0, +7.0 and −7.0 per second. The +7.0 is the fall rate p = √(g/l\_e) from PID guide section 11.1: a lean grows about 2.7 times every 1/7 s. The two zeros are the cart, which drifts forever at whatever speed it has.

**Controllability.** The controllability matrix \[B, AB, A²B, A³B\] has rank 4, so one acceleration can steer all four states. In words: you can only move the cart by tipping the pendulum, and only tip the pendulum by moving the cart, but together that is enough.

**The minus sign in B** is the broom-balancing effect. Accelerating toward +x tips the pendulum toward −x. That is why, to return to the center, the cart first moves the wrong way (PID step walkthrough, "An example"), and why the LQR gain on x will come out with the "wrong" sign.

## Choosing Q and R, and computing K

### A starting point that already exists: the Step 12 reward

The RL reward in section 12.4 of the RL guide penalizes 0.5(θ/0.2 rad)², 0.3(x/0.1 m)² and 0.05a² every step. Those are quadratic penalties on the state and the input, which is exactly an LQR cost. Read off the weights:

```latex
Q = \mathrm{diag}\!\left(\tfrac{0.3}{0.1^2},\ 0,\ \tfrac{0.5}{0.2^2},\ 0\right) = \mathrm{diag}(30,\ 0,\ 12.5,\ 0), \qquad R = 0.05
```

The zeros on v and ω are fine: LQR only needs Q to "see" every unstable mode through the dynamics, and it does here. The same scaling idea is **Bryson's rule**: divide each state by the largest value you can accept, so each penalty is 1 at that edge. Good edges for this cart are the soft limit (x = 0.10 m) and the θ\_ref clamp (θ = 0.10 rad).

### Computing K in Python

This script is self-contained (numpy and scipy). It computes the continuous gain for insight and the discrete 5 ms gain to deploy.

```python
import numpy as np
from scipy.linalg import solve_continuous_are, solve_discrete_are, expm

g, le, Ts = 9.81, 0.20, 0.005        # use your own le from Step 10

# Linear model about upright, state [x, v, theta, omega], input a
A = np.array([[0, 1, 0,    0],
              [0, 0, 0,    0],
              [0, 0, 0,    1],
              [0, 0, g/le, 0]])
B = np.array([[0], [1], [0], [-1/le]])

# Weights: the Step 12 reward's penalties, written as Q and R
Q = np.diag([0.3/0.1**2, 0, 0.5/0.2**2, 0])   # x, v, theta, omega
R = np.array([[0.05]])                         # a

# Continuous-time design (for insight)
P = solve_continuous_are(A, B, Q, R)
K = np.linalg.solve(R, B.T @ P)
print("K (continuous):", K.round(2))
print("closed-loop poles:", np.linalg.eigvals(A - B @ K).round(2))

# Discrete-time design at 200 Hz (what the ESP32 runs)
M = np.zeros((5, 5)); M[:4, :4] = A; M[:4, 4:] = B
E = expm(M * Ts); Ad, Bd = E[:4, :4], E[:4, 4:]
Pd = solve_discrete_are(Ad, Bd, Q, R)
Kd = np.linalg.solve(R + Bd.T @ Pd @ Bd, Bd.T @ Pd @ Ad)
print("K (discrete, 5 ms):", Kd.round(2))
```

It prints:

```
K (continuous): [[-24.49 -14.93 -54.43  -7.44]]
closed-loop poles: [-8.35+4.81j -8.35-4.81j -2.78+2.28j -2.78-2.28j]
K (discrete, 5 ms): [[-23.17 -14.18 -52.37  -7.17]]
```

### Reading the gains

With u = −Kx, the discrete gain becomes a control law in the same shape as the PID's angle loop:

```latex
a = 23.2\,x + 14.2\,v + 52.4\,\theta + 7.2\,\omega \quad [\text{m/s}^2]
```

- **θ and ω gains** (52.4 and 7.2) do the balancing. 52.4 is well above g = 9.81, the same "spring must beat gravity" condition (Kp > g) as PID guide section 11.3.
- **x and v gains are positive.** A cart right of center accelerates further right for a moment, tipping the pendulum left, then follows it back. LQR discovers the broom trick on its own.
- **Poles.** A fast pair at 9.6 rad/s (balance) and a slow pair at 3.6 rad/s (return to center), a similar split to the one PID guide section 11.4 recommends placing by hand.

### How the gains move with R

Keeping Q fixed and changing R trades speed for gentleness. Each row below was simulated on the nonlinear model at 200 Hz with the real sensing chain: 12-bit angle quantization, the SPEED\_FILTER = 0.3 ω filter and the A\_MAX clamp. The test starts 3° from upright with the cart centered.

| R | a = Kₓx + Kᵥv + Kθθ + Kωω | Fast / slow poles (rad/s) | Peak a (m/s²) | Lean under 0.5° after | Quiet RMS a (m/s²) |
| --- | --- | --- | --- | --- | --- |
| 0.005 | 71.7, 37.2, 104.7, 13.4 | 16.3 / 3.8 | 15 (at A\_MAX) | never: buzzes | 11.4 |
| 0.02 | 36.4, 20.6, 67.1, 9.0 | 11.7 / 3.7 | 4.2 | 0.50 s | 0.34 |
| **0.05** | **23.2, 14.2, 52.4, 7.2** | **9.6 / 3.6** | **3.1** | **0.57 s** | **0.22** |
| 0.2 | 11.7, 8.3, 39.0, 5.5 | 7.9 / 3.1 | 2.3 | 0.71 s | 0.19 |
| 1.0 | 5.2, 4.7, 30.7, 4.4 | 7.2 / 2.3 | 1.8 | 0.89 s | 0.16 |

Two things to notice. As R grows the fast poles never drop below 7.0 rad/s, the fall rate: the cheapest stabilizing controller still has to mirror the unstable pole, as in the one-state example. And as R shrinks the design gets faster on paper, until somewhere above about 12-15 rad/s the quantized, filtered ω makes it buzz against A\_MAX. That is the same "not much faster than about 20 rad/s" limit as PID guide section 11.3, and it is the main reason not to trust a small R.

### Where are the derivative and integral terms?

**The derivative terms are already there.** The state holds v = ẋ and ω = θ̇, so K\_v and K\_ω are derivative gains. The law a = Kₓx + Kᵥv + K\_θθ + K\_ωω is a PD controller on x and θ at the same time, with all four gains chosen together. Nothing higher is needed. A state is the smallest set of numbers that predicts the future, and each second-order coordinate needs only its position and its speed. The angular acceleration is not new information: l\_e·θ̈ = gθ − a already fixes it from the state and the input.

**The integral term is missing on purpose.** An integral is not part of the physics, since the cart-pole does not remember its past. It is memory the controller adds. Plain LQR on the physical state is therefore PD only, and PD leaves a steady offset under any constant disturbance.

### Why constant disturbances leave an offset

At rest the true lean, the speed and the acceleration are all zero. Set them to zero in the control law and see where the cart has to sit:

| Disturbance | Where it comes from | Plain LQR comes to rest at | With the gains above |
| --- | --- | --- | --- |
| Angle offset δ | Encoder zero error, magnet misalignment, a tilted rail (tilt α moves the balance point by α relative to the rail) | x = −(K\_θ / Kₓ)·δ | 39 mm per degree |
| Acceleration bias d | On a force-driven cart: rail friction, motor deadband, the cart sliding down a tilted rail | x = −d / Kₓ | 8.6 mm for 0.2 m/s² |

On the course's stepper cart, the angle offset is the one that matters. Rail friction and motor deadband do not shift x unless the motor skips steps, because the cart goes exactly where the steps say. The acceleration-bias row is still worth knowing if you ever move this design to a DC-motor cart.

### LQI: adding an integral of cart position

Add a fifth state z = ∫x dt, so ż = x, and solve the same LQR problem on the larger system:

```latex
\frac{d}{dt}\begin{bmatrix} x \\ v \\ \theta \\ \omega \\ z \end{bmatrix}
= \begin{bmatrix} 0 & 1 & 0 & 0 & 0 \\ 0 & 0 & 0 & 0 & 0 \\ 0 & 0 & 0 & 1 & 0 \\ 0 & 0 & g/l_e & 0 & 0 \\ 1 & 0 & 0 & 0 & 0 \end{bmatrix}
\begin{bmatrix} x \\ v \\ \theta \\ \omega \\ z \end{bmatrix}
+ \begin{bmatrix} 0 \\ 1 \\ 0 \\ -1/l_e \\ 0 \end{bmatrix} a,
\qquad Q_i = \mathrm{diag}(30,\ 0,\ 12.5,\ 0,\ q_z),\quad R = 0.05
```

The Riccati solve returns five gains, and the control law gains one term:

```latex
a = K_x x + K_v v + K_\theta \theta + K_\omega \omega + K_z z
```

**Why it removes the offset, whatever the disturbance.** At any resting point ż = 0, and ż = x, so the cart must be at x = 0. While the cart sits off center, z keeps growing until K\_z·z supplies exactly the lean or acceleration the disturbance needs. The integrator does not need to know what the disturbance is, only that it is constant.

**Why integrate x and not θ.** Three reasons, from physical to mathematical:

1. The physics already forces the true lean to zero at rest, so θ needs no help.
2. With an encoder zero error, the measured θ at rest is δ, not 0. An integral of measured θ would ask for something impossible and fight the integral of x.
3. With both integrals the 6-state system has controllability rank 5 of 6. One input can drive at most one integrated output to zero.

The integral weight q\_z mostly adds one new slow pole and leaves the others where they were. Each row below was simulated on the nonlinear model at 200 Hz with the real sensing chain and I\_MAX anti-windup. The cart starts centered and upright with the disturbance already present.

| q\_z | Gains (x, v, θ, ω, z) | New pole (rad/s) | Offset at 3 s, 1° angle error | At 10 s | Offset at 3 s, 0.2 m/s² bias |
| --- | --- | --- | --- | --- | --- |
| none (LQR) | 23.2, 14.2, 52.4, 7.2, – | – | 39.9 mm | 39.8 mm | 8.5 mm |
| 10 | 31.3, 16.6, 56.3, 7.8, 13.4 | 0.58 | 10.9 mm | 0.5 mm | 1.8 mm |
| 30 | 37.2, 18.3, 59.1, 8.2, 23.1 | 1.0 | 4.3 mm | 0.4 mm | 1.1 mm |
| 100 | 48.4, 21.4, 64.2, 8.9, 42.1 | 1.77 | 0.5 mm | 0.1 mm | 0.4 mm |

The last half millimeter that never goes away is the 12-bit angle quantization, not the controller. For comparison, the PID's ∫x path has gain Kp·Kix = 53.9 × 0.10 ≈ 5.4, gentler than any row here.

### Using the integral safely

- **Anti-windup.** Clamp z after each update, as int\_x is clamped to I\_MAX = 0.5 m·s in BalancePID. Check K\_z·I\_MAX against A\_MAX: at q\_z = 100 it is 21 m/s², more than the motor can give. Pick I\_MAX so that K\_z·I\_MAX covers about twice the largest offset you expect. A 1° error needs only z ≈ 0.045 m·s at q\_z = 30.
- **Reset z** whenever control starts or takes over, such as at the swing-up catch. A leftover integral is an instant kick.
- **Keep q\_z moderate.** A fast integral fights the slow position pole and can make the cart hunt slowly back and forth. This is worse with dry pivot friction or a stuck magnet reading. q\_z = 10 to 30 keeps the new pole at or below 1 rad/s, well below the 3.6 rad/s position pair.
- **Script.** lqi\_gains.py prints the gains, the pole speeds and the controllability ranks, and runs both disturbance tests. Change q\_z, l\_e or the disturbance sizes at the top and run python lqi\_gains.py.

## Running LQR on the real cart-pole

### The code is a four-term sum

LQR needs no new firmware structure. It slots into the same 5 ms step as BalancePID, using the same limits, so the comparison with PID and the network stays fair (RL deploy guide section 13.9):

```python
# every 5 ms, s = {"x", "v", "theta", "omega"}
self.int_x = clamp(self.int_x + s["x"] * dt, I_MAX)          # only for LQI
a = (KX * s["x"] + KV * s["v"] + KT * s["theta"] + KW * s["omega"]
     + KI * self.int_x)
a = clamp(a, A_MAX)                                           # 15 m/s^2
self.v_cmd = clamp(self.v_cmd + a * dt, V_MAX)                 # 0.8 m/s
```

The gains are the negated entries of K, since the course writes a = +Kₓx + … and LQR writes u = −Kx. A sign error here shows up instantly: the cart runs away from the lean instead of under it.

### Where the guarantees stop

- **Linearization.** The model assumed sin θ ≈ θ and cos θ ≈ 1. In the nonlinear simulation the R = 0.05 design recovers from starts up to 24° with no rail, but only up to 12° within the ±100 mm soft limit. The rail, not the controller, sets the region of attraction. The swing-up challenge hands over at CATCH\_ANGLE = 0.15 rad (8.6°), comfortably inside it.
- **Saturation.** LQR knows nothing about A\_MAX or V\_MAX. A design that needs more than 15 m/s² for a typical disturbance is not "optimal" in practice; it is clipped. The 12° start already peaks at 12 m/s².
- **Sensing.** LQR assumes it sees the true state. On the real cart ω is a filtered difference of a quantized angle, which delays it by about 12 ms (sim-to-real guide), and the AS5600 adds its own filter delay. Those delays eat the 60° phase margin, which is why small R buzzes in the table above.
- **x and v are commanded, not measured.** They come from counting steps. If the motor skips, LQR keeps acting on a cart position that is no longer true, exactly as the PID and the network do.

### A safe order of work

1. Compute K with your own l\_e. Simulate in pid\_balance.py's harness by replacing step() with the four-term sum.
2. Start with R = 0.05 to 0.2. Check the closed-loop poles: the fast pair should stay under about 12 rad/s.
3. Check the quiet RMS acceleration and jitter in simulation (sway\_jitter.py's method) before touching hardware.
4. On the real cart, run the same shadow check and 30 s quiet run as the network's run sheet, then the kick ladder. Compare with a same-day PID run.
5. Add the ∫x state only once the plain LQR balances, then tune its weight for the encoder zero error you measure.

## How LQR compares with the course's PID and RL controllers

All three controllers in this course do one job: every 5 ms they turn x, v, θ and ω into a cart acceleration. PID and LQR are both linear rules of the same form, and LQR solves almost the same problem the RL reward poses, minus the nonlinear parts.

### The Step 11 PID is already state feedback

Substitute the position loop into the angle loop (ignoring the integrals and the θ\_ref clamp):

```latex
a = K_p(\theta - \theta_{ref}) + K_d\,\omega,\quad \theta_{ref} = -(K_{px}x + K_{dx}v)
\;\Rightarrow\; a = K_pK_{px}\,x + K_pK_{dx}\,v + K_p\,\theta + K_d\,\omega
```

The cascade is a four-gain state-feedback law, written in a form people can tune one loop at a time. Side by side, both at l\_e = 0.20 m, simulated with the real sensing chain from a 3° start:

|  | PID (section 11.4 example) | LQR (Q from the RL reward, R = 0.05) |
| --- | --- | --- |
| Gains on x, v, θ, ω | 11.8, 12.0, 53.9, 6.5 | 23.2, 14.2, 52.4, 7.2 |
| Fast / slow poles (rad/s) | 12.0 (ζ 0.7) / 2.0 (ζ 0.9) | 9.6 (ζ 0.87) / 3.6 (ζ 0.77) |
| How the gains were chosen | Four poles placed by hand | Q and R, then the Riccati equation |
| Peak a (m/s²) | 3.1 | 3.1 |
| Lean under 0.5° after | 0.51 s | 0.57 s |
| Cart within 5 mm of center after | 1.76 s | 1.04 s |
| Largest start angle within ±100 mm | 12° | 12° |
| Quiet RMS a (m/s²) | 0.19 | 0.22 |

The balance itself is nearly identical. LQR chose a faster position loop because Q weights x heavily, and it pays for it with slightly more acceleration noise at rest. Neither is "better": they sit at different points on the same trade-off, and LQR lets you move along it with one number.

**Is the PID optimal for some Q?** A single-input K is LQR-optimal for some Q exactly when |1 + K(jωI − A)⁻¹B| ≥ 1 at every frequency (Kalman's return-difference condition). For the example PID gains it dips to 0.95 near 21 rad/s, so it is close to, but not quite, an LQR design. Every LQR gain meets the condition by construction, which is where its guaranteed margins come from.

### The Step 12 reward is an LQR cost with extras

| Reward term (RL guide 12.4) | LQR equivalent | What LQR cannot express |
| --- | --- | --- |
| 0.5(θ/0.2)² | Q\_θθ = 12.5 |  |
| 0.3(x/0.1)² | Q\_xx = 30 |  |
| 0.05a² | R = 0.05 |  |
| 0.5(a − a\_prev)² | Possible only by adding a\_prev as a state | Requires reformulating |
| +1 per step, −10 for a fall | None | Survival, episode ends, hard limits |
| Discount factor | None (LQR is undiscounted) | Short horizon |

So the LQR gain above is the linear answer to nearly the network's own training problem, found in milliseconds instead of hours. That makes it a useful baseline and sanity check: a trained network that balances quietly should behave, near upright, much like a K of this size. The course's network-gain comparisons (kpx, kdx, kix fitted to a network's behavior) are exactly this kind of check.

### When to use which

|  | PID cascade | LQR | RL network |
| --- | --- | --- | --- |
| Needs a model? | Only l\_e, for pole placement | A and B (l\_e) | A full simulation, verified (Step 10) |
| Design effort | Hand tuning, loop by loop | One Riccati solve; tune Q and R | Hours of training, reward design |
| Handles A\_MAX, rail, large angles | No, clamps added by hand | No, clamps added by hand | Yes, learned from experience |
| Robustness to delay and noise | Tuned by trial | Guaranteed only with ideal sensing | Learned through randomization |
| Explainable gains | Yes, per loop | Yes, per state | No, 2 × 32 tanh neurons |
| Best for | Teaching feedback, quick start | Principled linear baseline, trade-off studies | Nonlinear behaviour, swing-up, hard limits |

## Exercises

1. **By hand.** For ẋ = 7x + u (the cart-pole's fall rate), find K for q/r = 0, 49 and 196. Where does the closed-loop pole land each time?
2. **Your own model.** Put your l\_e from Step 10 into the script. How much do the gains change from the l\_e = 0.20 m values? Which gain is most sensitive?
3. **Bryson's rule.** Build Q and R from x\_max = 0.10 m, θ\_max = 0.10 rad, v\_max = 0.5 m/s, ω\_max = 1 rad/s and a\_max = 3 m/s². Compare the poles with the RL-reward design. Is the fast pair under 12 rad/s?
4. **Recover the PID.** Convert your own Step 11 gains to a four-gain K. Compute A − BK's poles and check them against pid\_poles.py.
5. **Find the buzz.** In simulation, lower R until the controller buzzes at rest. Record the fast pole speed where it starts, then repeat with SPEED\_FILTER changed. What does this say about the ω filter's delay?
6. **LQI.** Add ∫x as a fifth state. Set an encoder zero error of 1° and find the smallest integral weight that brings the cart within 5 mm of center in 3 s.
7. **Fair comparison.** Run LQR, PID and the network through the kick ladder in RL deploy guide section 13.9 and fill in its table. Which controller has the largest kick margin, and what ended each ladder?

## Further reading

- Course documents: PID guide sections 11.1-11.4 (model and pole placement), RL guide section 12.4 (reward), RL deploy guide section 13.9 (comparison table), sim-to-real guide (delays and filters), model verification sections 10.2-10.3 (l\_e).
- K. J. Åström and R. M. Murray, *Feedback Systems*, chapters 6-7 (state feedback, LQR).
- B. D. O. Anderson and J. B. Moore, *Optimal Control: Linear Quadratic Methods* (return difference and robustness).
