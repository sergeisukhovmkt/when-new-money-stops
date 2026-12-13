"""Symbolic check of every identity in the proof of Theorem 2(i) (needs sympy; run_all runs it when sympy is installed). Prints one line per step."""
import sympy as sp
k, K, mu, mh, b, s, eta, th, y, n, a, t, m1, be, de, m, nu = sp.symbols("k kappa mu muhat b s eta theta y n a t m1 beta delta m nu", positive=True)
ok = lambda name, e: print(("ok   " if sp.simplify(sp.expand(e)) == 0 else "FAIL ") + name, "" if sp.simplify(sp.expand(e)) == 0 else sp.simplify(e))
# primitives -> derived constants of the paper
P = {eta: (1 + be) * (1 + de) - 1, nu: mu + be * m, m1: m / (1 + de)}; P = {**P, mh: mu - de * P[m1]}; P.update({k: K - P[m1], s: P[eta] * K - P[nu]}); P.update({b: P[k] + P[mh], th: P[m1] - P[mh]})
D = lambda e: e.subs(P)
ok("nu - eta m' = muhat", D(nu - eta * m1 - mh)); ok("b - kappa = -theta", D(b - K + th)); ok("s = eta k - muhat", D(s - eta * k + mh))
A = K + mu - m                                                          # a' = (A - n) a - (1 + eta) sigma, c' = -(k - n) a + sigma
ok("A - k = muhat (cash paid first)", D(A - k - mh)); ok("a' at y=0, n<k: eta n - s", D((A - n) - (1 + eta) * (k - n) - (eta * n - s)))
v, vp = sp.Function("v")(y), sp.Function("v")(y).diff(y); V, VP = sp.symbols("V VP")
adot = (A - n) * a; ydot = (-(k - n) * a) / a - y * adot / a
ok("subscriptions add n(1+y) to y'", D(sp.expand(ydot - ydot.subs(n, 0) - n * (1 + y)))); ok("y' without subscriptions = -(k + b y)", D(ydot.subs(n, 0) + k + (A) * y)); ok("A = b", D(A - b))
pdot = adot - (k - n) * a; ok("p' = muhat a while cash lasts", D(pdot - mh * a))
Md = mh * a - K * a * V + adot * V + a * VP * ydot                       # e^{kappa t} times the derivative of G + e^{-kappa t} a v
ode = sp.solve(sp.Eq((k + b * y) * VP, mh - th * V), VP)[0]
ok("0<y<y*: M' = a n ((1+y)v' - v)", D(sp.expand((Md - a * n * ((1 + y) * VP - V)).subs(VP, ode))))
v0 = -s / (K + s); ok("s(1+v0) + kappa v0 = 0", s * (1 + v0) + K * v0)
ok("y=0, n<k: M' = a eta n (1+v0)", sp.expand(((eta * n - s) - K * v0 + (eta * n - s) * v0) - eta * n * (1 + v0)))
ok("y=0, n=k: M' = a(muhat(1+v0) - kappa v0)", D(((A - k) - K * v0 + (A - k) * v0) - (mh * (1 + v0) - K * v0)))
# closed form of v: cash lasts T with y = k (e^{bT} - 1)/b, then the price falls at rate s
T = sp.symbols("T", positive=True); Y = k * (sp.exp(b * T) - 1) / b
val = mh * (1 - sp.exp((b - K) * T)) / (K - b) - sp.exp((b - K) * T) * s / (K + s)     # G over the cash phase plus the discounted loss after it, per unit of a(0)
ok("closed form: ODE", D(sp.simplify((k + b * Y) * val.diff(T) / Y.diff(T) - (mh - (K - b) * val)))); ok("closed form: v(0)", val.subs(T, 0) - v0)
print("v' > 0 iff muhat + theta s/(kappa+s) > 0:", sp.simplify(D(sp.simplify(val.diff(T) * sp.exp((K - b) * T) - (mh + (K - b) * s / (K + s))))))
w = D(mh + th * s / (K + s)); print("numerator of that condition:", sp.factor(sp.numer(sp.together(w))))
