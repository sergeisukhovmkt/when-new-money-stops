"""Closed forms for a capped-repurchase fund that holds a cash buffer.

Time unit: one quarter. Values are relative to the investor's outside option.
Per share: a = reported illiquid assets, c = cash, p = c + a = exit price.
Marks overstate illiquid assets by delta; cash is reported at par.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Fund:
    cap: float = 0.05      # K, largest share of shares filled per window
    window: float = 1.0    # D, window length in quarters
    mu: float = 0.0032     # excess return of illiquid assets per quarter
    m: float = 0.015       # par repayments, share of illiquid assets per quarter
    h: float = 0.08        # haircut on forced sales
    delta: float = 0.03    # overstatement of illiquid marks
    lam: float = 0.03      # liquidity-shock hazard per quarter (hazard rate = -ln(1-lam))

    @property
    def kappa(self): return self.cap / self.window
    @property
    def beta(self): return self.h / (1 - self.h)
    @property
    def eta(self): return (1 + self.beta) * (1 + self.delta) - 1
    @property
    def nu(self): return self.mu + self.beta * self.m
    @property
    def m1(self): return self.m / (1 + self.delta)
    @property
    def muhat(self): return self.mu - self.delta * self.m1      # price drift per unit of a while cash pays
    @property
    def s(self): return self.eta * self.kappa - self.nu         # price decline once sales pay
    @property
    def floor(self): return self.nu / self.eta
    @property
    def k(self): return self.kappa - self.m1                    # cash burn per unit of a
    @property
    def b(self): return self.k + self.muhat


def survival_time(f: Fund, w: float) -> float:
    """Quarters until a cash-first buffer of reported liquid share w is exhausted, cap binding."""
    return math.inf if w >= 1 else math.log1p(f.b * w / (f.k * (1 - w))) / f.b


def buffer_for_time(f: Fund, T: float) -> float:
    x = f.k / f.b * math.expm1(f.b * T)
    return x / (1 + x)


def T_star(f: Fund) -> float:
    """Survival time that makes a cash-first fund run-proof for every investor base."""
    if f.s <= 0: return 0.0
    th = f.m1 - f.muhat
    r = f.s / (f.muhat * (f.kappa + f.s))
    if abs(th) < 1e-12: return r
    return math.inf if 1 + th * r <= 0 else math.log1p(th * r) / th


def omega_C(f: Fund) -> float:
    return buffer_for_time(f, T_star(f))


def line_value(f: Fund, w: float) -> float:
    """Closed form: value of a share in line when everybody requests, divided by today's price."""
    T, th = survival_time(f, w), f.m1 - f.muhat
    up = f.muhat * (T if abs(th) < 1e-12 else -math.expm1(-th * T) / th)
    return 1 + (1 - w) * (up - f.s * math.exp(-th * T) / (f.kappa + f.s))


CAPS = [("5%/qtr", .05, 1.0), ("2%/mo", .02, 1 / 3), ("5%/mo", .05, 1 / 3)]
if __name__ == "__main__":
    for mu in (.0032, .004, .006):
        for d in (0, .03):
            print(f"mu={mu:.2%} delta={d:.0%}", " | ".join(
                f"{n}: floor {f.floor:.2%} T*={T_star(f):.2f}q w*={omega_C(f):.1%} T(5%)={survival_time(f,.05):.2f}q"
                for n, K, D in CAPS for f in [Fund(cap=K, window=D, mu=mu, delta=d)]))
