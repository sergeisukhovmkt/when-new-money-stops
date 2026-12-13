"""Sell-ahead rule: sufficient condition for no run from a small buffer, against raw price paths and the discrete solver."""
import math
import numpy as np
from model import *
from check_review import growth_kept

def growth(f, w, lam):
    """Slowest price growth at liquid share w or below when no strategic investor is in line."""
    return min(f.muhat * (1 - w), growth_kept(f, w, lam))

def margin(f, w0, w1, lam, dur=0.0):
    """Lower bound on (value of waiting) / (exit price) - 1 while the fund climbs from w0 to w1 in at most dur quarters."""
    g = growth(f, w1, lam)
    if g >= lam: return math.inf
    return lam / (lam - g) * math.exp(-(max(f.s, 0) + g) * dur) * (1 + f.eta * w0) / (1 + f.eta * w1) - 1

def smallest_start(f, lam, w1=None):
    """Smallest liquid share from which the sell-ahead promise is run-proof in the fast-sale limit."""
    w1 = omega_C(f) if w1 is None else w1
    if margin(f, 0, w1, lam) > 0: return 0.0
    g = growth(f, w1, lam)
    return ((1 + f.eta * w1) * (lam - g) / lam - 1) / f.eta

def raw_drop(f, w0, w1, dur, n=20000):
    """Raw dynamics (1) with the cap binding and constant extra sales; returns price ratio p1/p0."""
    def run(sig):
        a, c, dt = 1 - w0, w0, dur / n
        for _ in range(n):
            a, c = a + ((f.kappa + f.mu - f.m) * a - (1 + f.eta) * sig) * dt, c + (-f.k * a + sig) * dt
        return a, c
    lo, hi = 0.0, 2 / dur
    for _ in range(40):
        mid = (lo + hi) / 2; a, c = run(mid)
        if c / (a + c) < w1: lo = mid
        else: hi = mid
    a, c = run(hi); return a + c

if __name__ == "__main__":
    for mu in (.0032, .0040):
        for nm, K, D in (("5%/q", .05, 1), ("2%/mo", .02, 1/3), ("5%/mo", .05, 1/3)):
            f = Fund(mu=mu, cap=K, window=D); l = -math.log(1 - f.lam); w = omega_C(f)
            print(f"mu={mu:.2%} {nm}: omega*={w:.1%} franchise={l/(l-growth(f,w,l))-1:.2%} drop={f.eta*w:.2%} margin(0)={margin(f,0,w,l):+.2%} smallest start={smallest_start(f,l):.1%}")
    f = Fund(mu=.004); w = omega_C(f) + .02
    for dur in (.01, 1, 4):
        r = raw_drop(f, 0.0, w, dur, 4000); b = math.exp(-f.s * dur) / (1 + f.eta * w)
        print(f"dur {dur}: raw p1/p0 {r:.6f} bound {b:.6f} ok={r >= b - 1e-6}")
