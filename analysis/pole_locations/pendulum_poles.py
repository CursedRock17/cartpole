"""How the 16 Dec 2026 pendulum rebuild moves the cart-pole's poles.

Old pendulum: 21 g end mass at 303 mm, old bearings, measured l_e 265 mm.
New pendulum: 20 g end mass at 270 mm, low-friction bearings, measured l_e 241.4 mm
(T0 0.9856 s). Same rod (26 g, capsule -12.5..293.5 mm) and hub (7 g) in both.

Model (course convention): input = cart acceleration a, state [x, v, theta, omega],
  theta'' = (g/l_e) theta - a/l_e - (c/J) omega        (c = pivot viscous damping)
Cart mass never appears: the stepper sets a directly, so the pendulum enters only
through l_e = J/(m*l_cg) and the friction ratio c/J.

Prints: pendulum inertia check, open-loop poles, closed-loop poles for the PID default
gains and the handout LQR gains (continuous, and discrete at 200 Hz with the
SPEED_FILTER 0.3 omega filter), and the same designs redone for the new l_e.
Writes pole_map.png (continuous closed-loop poles). Run: python pendulum_poles.py
"""
import numpy as np
from scipy.linalg import expm, solve_discrete_are
from scipy.signal import place_poles

g, Ts, ALPHA = 9.81, 0.005, 0.3          # 200 Hz loop, SPEED_FILTER


# ---------- pendulum inertia from the parts (cartpole.xml geometry) ----------
def pendulum(m_end, d_end, r_end=0.0125):
    parts = []                                   # (mass, J about pivot, m*l_cg)
    a, b, m = -0.0125, 0.2935, 0.026             # rod as a thin rod from a to b
    parts.append((m, m * (b**3 - a**3) / (3 * (b - a)), m * (a + b) / 2))
    parts.append((0.007, 0.5 * 0.007 * 0.0125**2, 0.0))          # hub
    parts.append((m_end, m_end * (d_end**2 + 0.4 * r_end**2), m_end * d_end))
    M = sum(p[0] for p in parts); J = sum(p[1] for p in parts); S = sum(p[2] for p in parts)
    return dict(m=M, J=J, mlcg=S, le=J / S)


OLD = dict(name="old", le=0.265, **{k: v for k, v in pendulum(0.021, 0.303).items() if k != "le"})
NEW = dict(name="new", le=0.2414, **{k: v for k, v in pendulum(0.020, 0.270).items() if k != "le"})
# pivot damping c (N m s): old free-swing fit 7.03e-5 but real runs lost ~5x that;
# new real swing-ups behave below the lowest trained value (~2e-5).
OLD["c"], NEW["c"] = 3.5e-4, 2e-5


def AB(p, c=None):
    c = p["c"] if c is None else c
    le, J = p["le"], p["J"]
    A = np.array([[0, 1, 0, 0], [0, 0, 0, 0], [0, 0, 0, 1], [0, 0, g / le, -c / J]], float)
    B = np.array([[0], [1], [0], [-1 / le]], float)
    return A, B


def c2d(A, B):
    n = A.shape[0]; M = np.zeros((n + 1, n + 1)); M[:n, :n] = A; M[:n, n:] = B
    E = expm(M * Ts); return E[:n, :n], E[:n, n:]


def pid_K(kp, kd, kpx, kdx):
    # a = Kp (theta - theta_ref) + Kd omega, theta_ref = -(Kpx x + Kdx v)  ->  a = -K s
    return -np.array([[kp * kpx, kp * kdx, kp, kd]])


def pid_design(le, w1=12, z1=0.7, w2=2, z2=0.9):
    """Section 11.4 of the PID guide: place le(s^2+2z1w1 s+w1^2)(s^2+2z2w2 s+w2^2)."""
    A, B = AB(dict(le=le, J=1, c=0))
    r = np.roots(np.polymul([1, 2 * z1 * w1, w1**2], [1, 2 * z2 * w2, w2**2]))
    K = place_poles(A, B, r).gain_matrix
    kp, kd = -K[0, 2], -K[0, 3]
    return kp, kd, -K[0, 0] / kp, -K[0, 1] / kp


def lqr_design(le):
    A, B = AB(dict(le=le, J=1, c=0)); Ad, Bd = c2d(A, B)
    Q, R = np.diag([30, 0, 12.5, 0]), np.array([[0.05]])
    P = solve_discrete_are(Ad, Bd, Q, R)
    return np.linalg.solve(R + Bd.T @ P @ Bd, Bd.T @ P @ Ad)


def cl_cont(p, K):
    A, B = AB(p); return np.linalg.eigvals(A - B @ K)


def cl_disc(p, K):
    """200 Hz, ZOH on a, omega from the filtered encoder difference (SPEED_FILTER).
    Extra states: theta_prev, omega_f. Returns equivalent s-plane poles log(z)/Ts."""
    Ad, Bd = c2d(*AB(p))
    kx, kv, kt, kw = K[0]
    # u = -(kx x + kv v + kt th + kw omf_new), omf_new = a*(th-thp)/Ts + (1-a)*omf
    F = np.zeros((6, 6))
    lu = np.array([-kx, -kv, -kt - kw * ALPHA / Ts, 0, kw * ALPHA / Ts, -kw * (1 - ALPHA)])
    F[:4, :4] = Ad; F[:4, :] += Bd @ lu[None, :]
    F[4, 2] = 1                                            # theta_prev <- theta
    F[5, 2], F[5, 4], F[5, 5] = ALPHA / Ts, -ALPHA / Ts, 1 - ALPHA
    z = np.linalg.eigvals(F)
    return np.log(z.astype(complex)) / Ts


def fmt(poles):
    out = []
    for s in sorted(poles, key=lambda s: (abs(s), s.imag)):
        if abs(s.imag) < 1e-6: out.append(f"{s.real:7.2f}")
        elif s.imag > 0: out.append(f"{s.real:6.2f}±{s.imag:.2f}j (wn {abs(s):.2f}, z {-s.real/abs(s):.2f})")
    return ", ".join(out)


if __name__ == "__main__":
    print("Pendulum from parts:")
    for p in (OLD, NEW):
        le_parts = p["J"] / p["mlcg"]
        print(f"  {p['name']}: m {p['m']*1000:.0f} g, J {p['J']*1e3:.3f} g m^2 (x1e-3 kg m^2), "
              f"l_cg {p['mlcg']/p['m']*1000:.0f} mm, l_e parts {le_parts*1000:.0f} mm, measured {p['le']*1000:.1f} mm")

    print("\nOpen loop (a = 0):")
    for p in (OLD, NEW):
        for c in (0.0, p["c"]):
            A, _ = AB(p, c); ev = np.linalg.eigvals(A)
            print(f"  {p['name']}, c={c:.1e}: {fmt(ev)}   sqrt(g/le)={np.sqrt(g/p['le']):.3f}, "
                  f"time to double {np.log(2)/max(ev.real):.3f} s")

    K_pid = pid_K(53.9, 6.47, 0.218, 0.222)          # firmware defaults (guide, le 0.20)
    K_lqr = lqr_design(0.20)                          # handout LQR (le 0.20)
    print("\nHandout LQR K (le 0.20):", K_lqr.round(2))
    for name, K in (("PID defaults 53.9/6.47/0.218/0.222", K_pid), ("handout LQR (le 0.20)", K_lqr)):
        print(f"\n{name}")
        for p in (dict(name="design 0.20", le=0.20, J=1, c=0), OLD, NEW):
            print(f"  {p['name']:11s} cont: {fmt(cl_cont(p, K))}")
            print(f"  {'':11s} 200Hz: {fmt(cl_disc(p, K))}")

    print("\nRedesigned for the new l_e:")
    g_new = pid_design(NEW["le"]); g_old = pid_design(OLD["le"])
    print("  PID (w1 12/0.7, w2 2/0.9) old le: Kp %.1f Kd %.2f Kpx %.3f Kdx %.3f" % g_old)
    print("  PID (w1 12/0.7, w2 2/0.9) new le: Kp %.1f Kd %.2f Kpx %.3f Kdx %.3f" % g_new)
    print("  PID new, 200Hz:", fmt(cl_disc(NEW, pid_K(*g_new))))
    for p in (OLD, NEW):
        K = lqr_design(p["le"])
        print(f"  LQR {p['name']} le: K {K.round(2)}  cont {fmt(cl_cont(p, K))}")
        print(f"  {'':16s}200Hz {fmt(cl_disc(p, K))}")

    # pole map
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 3, figsize=(15, 5))
    col = {"design 0.20": "#888888", "old": "#2a6fdb", "new": "#e0602b"}
    mk = {"design 0.20": "s", "old": "o", "new": "x"}
    ax = axs[0]
    for p in (OLD, NEW):
        ev = np.linalg.eigvals(AB(p)[0])
        ax.scatter(ev.real, ev.imag, c=col[p["name"]], marker=mk[p["name"]], s=80, label=f"{p['name']} (l_e {p['le']*1000:.0f} mm)")
    ax.set_title("Open loop"); ax.set_xlim(-8, 8); ax.set_ylim(-3, 3)
    for ax, (name, K) in zip(axs[1:], (("PID defaults", K_pid), ("Handout LQR", K_lqr))):
        for p in (dict(name="design 0.20", le=0.20, J=1, c=0), OLD, NEW):
            ev = cl_cont(p, K)
            ax.scatter(ev.real, ev.imag, c=col[p["name"]], marker=mk[p["name"]], s=70,
                       label=p["name"] if p["name"] != "design 0.20" else "l_e 0.20 (design)")
        ax.set_title(f"Closed loop, {name} (continuous model)"); ax.set_xlim(-10, 1); ax.set_ylim(-11, 11)
    for ax in axs:
        ax.axvline(0, c="k", lw=0.8); ax.axhline(0, c="k", lw=0.5); ax.grid(alpha=0.3)
        ax.set_xlabel("Re (1/s)"); ax.set_ylabel("Im (rad/s)"); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig("pole_map.png", dpi=130)
    print("\nwrote pole_map.png")
