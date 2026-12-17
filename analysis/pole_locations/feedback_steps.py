"""How feedback moves the cart-pole's poles from unstable to stable (new pendulum, PID defaults).

Step 1: P on angle only, Kp 0 -> 53.9.   Step 2: add D, Kd 0 -> 6.47.
Step 3: add the position loop, Kpx/Kdx scaled 0 -> 1 (0.218, 0.222).
Panel 4: theta(t) from a 3 deg lean for each stage (linear model).
Writes feedback_steps.png. Run: python feedback_steps.py
"""
import numpy as np
from scipy.linalg import expm
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

g, le = 9.81, 0.2414
KP, KD, KPX, KDX = 53.9, 6.47, 0.218, 0.222
A = np.array([[0, 1, 0, 0], [0, 0, 0, 0], [0, 0, 0, 1], [0, 0, g / le, 0]], float)
B = np.array([[0], [1], [0], [-1 / le]], float)


def K(kp, kd, kpx, kdx):           # a = kp(theta + kpx x + kdx v) + kd omega  ->  a = -K s
    return -np.array([[kp * kpx, kp * kdx, kp, kd]])


def poles(*gains): return np.linalg.eigvals(A - B @ K(*gains))


steps = [
    ("Step 1: P on the angle, Kp 0 → 53.9", lambda t: (KP * t, 0, 0, 0)),
    ("Step 2: add D, Kd 0 → 6.47", lambda t: (KP, KD * t, 0, 0)),
    ("Step 3: add the position loop, Kpx, Kdx 0 → full", lambda t: (KP, KD, KPX * t, KDX * t)),
]
ts = np.linspace(0, 1, 400)
fig, axs = plt.subplots(2, 2, figsize=(13, 10))
BLUE, ORANGE, GRAY, RED = "#2a6fdb", "#e0602b", "#777777", "#c62828"
for ax, (title, f) in zip(axs.flat[:3], steps):
    P = np.array([np.sort_complex(poles(*f(t))) for t in ts])
    ax.axvspan(0, 20, color=RED, alpha=0.06); ax.text(0.4, 14.3, "unstable\n(Re > 0)", color=RED, fontsize=9, va="top")
    ax.scatter(P.real, P.imag, c=np.tile(ts[:, None], (1, 4)), cmap="viridis", s=4)
    p0, p1 = poles(*f(0)), poles(*f(1))
    ax.scatter(p0.real, p0.imag, marker="x", s=110, c=GRAY, lw=2, label="start of step", zorder=3)
    ax.scatter(p1.real, p1.imag, marker="o", s=70, facecolors="none", edgecolors="k", lw=1.8, label="end of step", zorder=3)
    ax.set_title(title, fontsize=11); ax.set_xlim(-15, 8); ax.set_ylim(-15, 15)
    ax.axvline(0, c="k", lw=0.8); ax.axhline(0, c="k", lw=0.5); ax.grid(alpha=0.3)
    ax.set_xlabel("Re (1/s): decay rate, left = faster decay"); ax.set_ylabel("Im (rad/s): oscillation")
    ax.legend(fontsize=8, loc="lower left")
ax = axs[0, 0]
ax.annotate("Kp = g = 9.81:\npoles meet at 0", xy=(0, 0), xytext=(2.0, 3.5), fontsize=9, arrowprops=dict(arrowstyle="->"))
ax.annotate("Kp > g: undamped\noscillation on the axis", xy=(0, 13.5), xytext=(-14.5, 11), fontsize=9, arrowprops=dict(arrowstyle="->"))
ax.annotate("cart: double pole at 0\n(x is not fed back yet)", xy=(0, 0), xytext=(-14.5, -5), fontsize=9, arrowprops=dict(arrowstyle="->"))
axs[0, 1].annotate("Kd pulls the pair\ninto the left half", xy=(-6.7, 11.7), xytext=(-14.5, 5), fontsize=9, arrowprops=dict(arrowstyle="->"))
axs[1, 0].annotate("position loop drags the\nangle pair back: -5.7±9.8j", xy=(-5.68, 9.77), xytext=(-14.5, 12.5), fontsize=9, arrowprops=dict(arrowstyle="->"))
axs[1, 0].annotate("cart poles leave 0:\nslow pair, 1.9 rad/s", xy=(-1.74, 0.85), xytext=(0.8, 5), fontsize=9, arrowprops=dict(arrowstyle="->"))

# theta(t) from 3 deg for each stage
ax = axs[1, 1]; T = np.linspace(0, 2.0, 801); x0 = np.array([0, 0, np.radians(3), 0])
cases = [("open loop (no feedback)", (0, 0, 0, 0), RED), ("Step 1 end: P only", (KP, 0, 0, 0), GRAY),
         ("Step 2 end: P + D", (KP, KD, 0, 0), ORANGE), ("Step 3 end: full PID cascade", (KP, KD, KPX, KDX), BLUE)]
for name, gains, c in cases:
    Acl = A - B @ K(*gains)
    th = np.array([(expm(Acl * t) @ x0)[2] for t in T])
    ax.plot(T, np.degrees(th), c=c, lw=2, label=name)
ax.set_ylim(-4, 12); ax.set_xlim(0, 2); ax.axhline(0, c="k", lw=0.5); ax.grid(alpha=0.3)
ax.set_title("Pendulum angle after a 3° lean (linear model)", fontsize=11)
ax.set_xlabel("time (s)"); ax.set_ylabel("θ (deg)"); ax.legend(fontsize=9)
fig.suptitle("Adding feedback moves the poles into the left half plane (new pendulum, l_e 241 mm, PID defaults)", fontsize=13)
fig.tight_layout(rect=[0, 0, 1, 0.96]); fig.savefig("feedback_steps.png", dpi=130)
for title, f in steps: print(title, "end poles:", np.round(np.sort_complex(poles(*f(1))), 2))
