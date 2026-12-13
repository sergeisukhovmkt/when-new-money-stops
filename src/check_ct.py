"""Independent check of the theory: integrate the raw balance sheet (shares, cash, true assets),
never using the per-share algebra of model.py, under cash-first and under random policies."""
import numpy as np
from model import *

def raw_value(f, w, policy, dt=0.004, H=300.0):
    """Everybody requests forever. policy(t, rng-free state) -> share in [0,1] of the net payout taken
    from cash, or >1 coded as extra voluntary sales. Returns line value / price and max |Y drift error|."""
    N, C, A = 1.0, w, (1 - w) / (1 + f.delta)            # A = true value of illiquid assets
    p0 = (C + (1 + f.delta) * A) / N
    W, surv, Yerr = 0.0, 1.0, 0.0
    Y = lambda: (A + (1 + f.beta) * C) / N
    for i in range(int(H / dt)):
        p = (C + (1 + f.delta) * A) / N
        W += surv * -np.expm1(-f.kappa * dt) * p; surv *= np.exp(-f.kappa * dt)
        out, rep = f.kappa * N * p * dt, f.m * A * dt
        g, extra = policy(i * dt, C / (N * p))
        y0, a0 = Y(), A / N
        spend = min(max(g * (out - rep), 0.0), C)
        raise_ = out - rep - spend + extra * N * p * dt
        raise_ = min(raise_, (A - rep) / (1 + f.beta))
        C += rep + raise_ - out
        A += f.mu * A * dt - rep - (1 + f.beta) * raise_
        N *= np.exp(-f.kappa * dt); C = max(C, 0.0)
        Yerr = max(Yerr, abs((Y() - y0) / dt + f.s * a0))
        if surv < 1e-7: break
    return (W + surv * p) / p0, Yerr

if __name__ == "__main__":
    rng = np.random.default_rng(1)
    print("cash-first: raw integration vs closed form; conservation-law residual")
    for mu in (.0032, .004):
        for w in (0, .05, .15, .3, .6):
            f = Fund(mu=mu); v, e = raw_value(f, w, lambda t, x: (1, 0))
            print(f"  mu={mu:.2%} w={w:.0%} raw {v:.6f} formula {line_value(f,w):.6f} residual {e:.1e}")
    worst = -1; n = 0
    for _ in range(150):
        f = Fund(cap=rng.uniform(.045, .15), mu=rng.uniform(.002, .006), delta=rng.uniform(0, .05), h=rng.uniform(.05, .15), m=rng.uniform(.005, .02))
        if f.s <= 0 or f.muhat <= 0: continue
        w = rng.uniform(.02, .6); g = rng.uniform(0, 1, 40); ex = rng.uniform(0, .05, 40) * (rng.random() < .5)
        v, e = raw_value(f, w, lambda t, x: (g[min(int(t / 3), 39)], ex[min(int(t / 3), 39)]), dt=.02)
        worst = max(worst, v - line_value(f, w)); n += 1
    print(f"random policies: {n} draws, largest (policy value - cash-first value) = {worst:.2e} (theory: < 0)")
