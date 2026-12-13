"""Extension: subscriptions at rate n (share of shares per quarter, at reported NAV) continue during the run.
Fund-level drain is kappa-n, the line still clears at kappa. Closed form against raw balance-sheet integration."""
import math, numpy as np
from model import *
def pars(f, n):
    x = f.kappa - n; k = x - f.m1
    return x, k, k + f.muhat, f.eta * x - f.nu, f.m1 - f.muhat + n
def T_star_n(f, n):
    x, k, b, s, th = pars(f, n)
    return 0.0 if s <= 0 else math.log1p(th * s / (f.muhat * (f.kappa + s))) / th
def omega_n(f, n):
    x, k, b, s, th = pars(f, n); y = k / b * math.expm1(b * T_star_n(f, n)); return y / (1 + y)
def raw(f, n, w, dt=.002):
    N, C, A, W, S = 1.0, w, (1 - w) / (1 + f.delta), 0.0, 1.0
    for _ in range(int(320 / dt)):
        p = (C + (1 + f.delta) * A) / N
        W += S * -math.expm1(-f.kappa * dt) * p; S *= math.exp(-f.kappa * dt)
        need = (f.kappa - n) * N * p * dt; rep = f.m * A * dt
        sale = max(need - rep - C, 0); C = max(C + rep - need, 0)
        A += f.mu * A * dt - rep - (1 + f.beta) * sale; N *= math.exp((n - f.kappa) * dt)
        if S < 1e-8: break
    return W + S * p - 1
if __name__ == "__main__":
    for mu in (.0032, .004):
        f = Fund(mu=mu)
        for n in (0, .005, .01): print(f"mu={mu:.2%} inflow={n:.1%}: T*={T_star_n(f,n):.2f} w*={omega_n(f,n):.1%}  raw value-1 at w*: {raw(f,n,omega_n(f,n)):.1e}")
