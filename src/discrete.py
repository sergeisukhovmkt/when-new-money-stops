"""Discrete repurchase windows: exhaustive search for runs 'request in windows [0,tau), then hold'.

Inside a window: NAV struck (illiquid marks overstated by delta) -> repayments arrive at par ->
requests filled pro rata at the struck price, up to the cap -> returns accrue -> new liquidity shocks.
Buffer policies while the cap binds:
  cash_first  pay from cash, sell only when cash is gone
  slice       sell so that cash per remaining share stays constant
  reserve     pay from sales only; switch to cash once it lasts until the whole queue is cleared
  sell_ahead  while the cap binds, sell extra after the strike, with the sales lowering the price by at most
              `step` per window, until the liquid share reaches `target`; from then on cash first
  rebuild     cash first, then sell to restore the initial liquid share before the next window
When the cap does not bind every policy keeps cash per share constant.
"""
from __future__ import annotations
import numpy as np
from dataclasses import replace
from model import Fund, omega_C, T_star, CAPS


def simulate(f: Fund, phi, n, taus, w=0.0, z0=0.0, policy="cash_first", target=None, step=0.01):
    tau = np.asarray(taus); T, D = len(tau), f.window
    s = 1 - (1 - f.lam) ** D
    hz = -np.log(1 - f.lam); hb, od = 1 + f.beta, 1 + f.delta
    C = np.full(T, w); A = (1 - C) / od
    free = (1 - z0) * (1 - s)
    H = np.full(T, phi * free); I = np.full(T, (1 - phi) * free); S = np.full(T, 1 - free); N = np.ones(T)
    P = np.empty((n, T)); R = np.empty((n, T)); sold = np.zeros(T)
    climb = np.ones(T, bool)
    for i in range(n):
        on = i < tau
        P[i] = price = (C + od * A) / N
        rep = A * f.m * D; A = A - rep; c_ps = C / N
        q = S + H * on
        fill = np.minimum(f.cap * N, q); bind = q > f.cap * N * (1 + 1e-12)
        r = np.where(q > 0, fill / np.where(q > 0, q, 1), 1.0)
        pay = fill * price
        use = np.where(bind, C, C - c_ps * (N - fill))              # cash the policy may spend now
        if policy == "slice": use = C - c_ps * (N - fill)
        if policy == "reserve":
            x = np.minimum(q / N, 1 - 1e-12); cov = C / (N * price)
            clear = np.log(1 / (1 - x)) / max(f.kappa - hz, 1e-9)
            lasts = np.log1p(f.b * cov / (f.k * np.maximum(1 - cov, 1e-12))) / f.b
            use = np.where(bind, np.where(lasts >= clear, C, 0.0), use)
        need = pay - rep - use
        x = np.clip(need, 0, A / hb); A = A - x * hb; sold += x
        C = C + rep + x - pay
        ex = np.where(bind, 0.0, np.maximum(C - c_ps * (N - fill), 0)); C = np.maximum(C - ex, 0); A = A + ex
        if policy == "sell_ahead":
            V = C + od * A
            want = np.clip((target * V - C) / (1 - target + target * od * hb), 0, A / hb)
            x = np.where(climb & bind, np.minimum(want, step * V / f.eta), 0.0)
            A = A - x * hb; C = C + x; sold += x
            climb &= ~(bind & (x >= want - 1e-12))
        if policy == "rebuild":                                     # target: C = w * (C + od * A)
            x = np.clip((w * (C + od * A) - C) / (1 - w + w * od * hb), 0, A / hb)
            A = A - x * hb; C = C + x; sold += x
        A = A * (1 + f.mu * D)
        S = S * (1 - r); H = np.where(on, H * (1 - r), H); N = np.maximum(S + H + I, 1e-300)
        S = S + s * (H + I); H = H * (1 - s); I = I * (1 - s)
        N_ = S + H + I; R[i] = r
        scale = 1 / np.maximum(N_, 1e-300)                          # renormalise: one share outstanding
        C, A, S, H, I, N = C * scale, A * scale, S * scale, H * scale, I * scale, np.ones(T)
    return P, R, sold


def gains(f, P, R):
    """P_i / J_{i+1} - 1 for an unshocked holder; requesting is optimal iff positive."""
    s = 1 - (1 - f.lam) ** f.window
    # after the queue clears p = c + a with c constant and a growing at a constant rate g
    d1, d2 = P[-1] - P[-2], P[-2] - P[-3]
    g = np.clip(np.where(np.abs(d2) > 1e-14, d1 / np.where(np.abs(d2) > 1e-14, d2, 1), 1), .9, 1 + 0.9 * s / (1 - s))
    V = P[-1] + d1 * g / (1 - (1 - s) * g); W = P[-1].copy(); G = np.empty_like(P)
    for i in range(len(P) - 1, -1, -1):
        J = s * W + (1 - s) * V
        G[i] = P[i] / J - 1
        W = R[i] * P[i] + (1 - R[i]) * W
        V = np.maximum(J, R[i] * P[i] + (1 - R[i]) * J)
    return G


def horizon(f, phi, z0=0.0):
    net = max(f.kappa + np.log(1 - f.lam), 0.004)
    return int((1.2 * np.log(1 / ((1 - phi) * (1 - z0))) / net + 80) / f.window) + 20


def runs(f, phi, w=0.0, z0=0.0, policy="cash_first", eps=1e-10, **kw):
    """All tau >= 1 such that requesting in [0,tau) and holding afterwards is an equilibrium."""
    n = horizon(f, phi, z0); taus = np.arange(1, int(n * .8))
    P, R, _ = simulate(f, phi, n, taus, w, z0, policy, **kw); G = gains(f, P, R)
    i = np.arange(n)[:, None]
    inside = np.where(i < taus, G, np.inf).min(0); after = np.where(i >= taus, G, -np.inf)[: n - 5].max(0)
    return taus[(inside >= -eps) & (after <= eps)]


GRID = np.array([.05, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95, .98, .99, .995, .999])
def phi_star(f, w=0.0, policy="cash_first", it=9, z0=0.0, **kw):
    prev = 0.0
    for x in GRID:
        if len(runs(f, x, w, z0, policy, **kw)):
            lo, hi = prev, x
            for _ in range(it):
                mid = (lo + hi) / 2
                lo, hi = (lo, mid) if len(runs(f, mid, w, z0, policy, **kw)) else (mid, hi)
            return hi
        prev = x
    return None


def full_run_gain(f, w):
    """Everybody is attentive and requests forever: price today over the value of staying in line."""
    n = int(400 / f.window); P, _, _ = simulate(f, 1.0, n, [n], w); P = P[:, 0]
    k = f.cap * (1 - f.cap) ** np.arange(n - 1)
    return P[0] / (k @ P[1:] + (1 - f.cap) ** (n - 1) * P[-1]) - 1


def omega_discrete(f):
    if full_run_gain(f, 0.0) <= 0: return 0.0
    lo, hi = 0.0, .999
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if full_run_gain(f, mid) > 0 else (lo, mid)
    return hi


def tipping(f, w=0.0, policy="cash_first", **kw):
    """Largest backlog of forced sellers for which 'nobody requests strategically' is an equilibrium."""
    def ok(z):
        n = horizon(f, 0.0, z); P, R, _ = simulate(f, 0.0, n, [0], w, z, policy, **kw)
        return gains(f, P, R)[: n - 5].max() <= 1e-12
    if ok(.97): return None
    lo, hi = 0.0, .97
    for _ in range(14):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ok(mid) else (lo, mid)
    return lo


if __name__ == "__main__":
    ref = {(.0032,.05,1):.511,(.0032,.075,1):.620,(.0032,.10,1):.675,(.0032,.15,1):.663,(.0032,.20,1):.347,(.004,.05,1):.816,(.004,.10,1):.913,
           (.0032,.05/3,1/3):.535,(.0032,.05/13,1/13):.542}
    print("no buffer: thresholds against Table 2 of the companion paper")
    for (mu, K, D), v in ref.items(): print(f"  mu={mu:.2%} K/D={K/D:.1%} D={D:.2f}: {phi_star(Fund(mu=mu,cap=K,window=D)):.3f} (paper {v})")
    print("run-proof buffer, discrete windows vs closed form")
    for mu in (.0032, .004):
        for kap in (.05, .06, .15):
            print(f"  mu={mu:.2%} kappa={kap:.0%}", " ".join(f"D={D:.3f}: {omega_discrete(Fund(mu=mu,cap=kap*D,window=D)):.3f}" for D in (1, 1/3, 1/13, 1/90)), f"closed form {omega_C(Fund(mu=mu,cap=kap)):.3f}")
