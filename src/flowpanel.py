"""Do subscriptions fall after a quarter at the cap? Rules B in INFLOW.md. Writes results/flowpanel.json."""
import json
import numpy as np
from datetime import date
from reality import quarters
from funds import ROOT, months, panel

def within(Z, *groups):
    """Remove group means by alternating projections."""
    Z = Z.astype(float).copy()
    for _ in range(500):
        old = Z.copy()
        for g in groups:
            for i in g: Z[i] -= Z[i].mean(0)
        if np.abs(Z - old).max() < 1e-12: break
    return Z

def fit(y, X, fund, time):
    idx = lambda g: [np.flatnonzero(g == v) for v in np.unique(g)]; G = idx(fund); Z = within(np.column_stack([y, X]), G, idx(time)); y, X = Z[:, 0], Z[:, 1:]
    A = np.linalg.inv(X.T @ X); b = A @ X.T @ y; e = y - X @ b; M = sum(np.outer(X[i].T @ e[i], X[i].T @ e[i]) for i in G); n = len(G); V = A @ M @ A * n / (n - 1)
    return b, np.sqrt(np.diag(V)), e

def wild(y, X, fund, time, B=1999, seed=1):
    """Wild cluster bootstrap p-value with the null imposed on the first regressor."""
    b, se, _ = fit(y, X, fund, time); t0 = abs(b[0] / se[0]); rng = np.random.default_rng(seed); U, inv = np.unique(fund, return_inverse=True)
    idx = lambda g: [np.flatnonzero(g == v) for v in np.unique(g)]; Z = within(np.column_stack([y, X]), idx(fund), idx(time)); y, X = Z[:, 0], Z[:, 1:]; G = idx(fund)
    fitted = X[:, 1:] @ np.linalg.lstsq(X[:, 1:], y, rcond=None)[0]; r = y - fitted; A = np.linalg.inv(X.T @ X); hit = 0
    for _ in range(B):
        yb = fitted + r * rng.choice([-1.0, 1.0], len(U))[inv]; bb = A @ X.T @ yb; e = yb - X @ bb; M = sum(np.outer(X[i].T @ e[i], X[i].T @ e[i]) for i in G); V = A @ M @ A * len(G) / (len(G) - 1); hit += abs(bb[0] / np.sqrt(V[0, 0])) >= t0
    return (hit + 1) / (B + 1)

if __name__ == "__main__":
    Q = sorted(quarters(), key=lambda q: (q["cik"], q["period"])); P = {(int(r["cik"]), r["period"]): r for v in panel().values() for r in v}; D = []
    for a, b in zip(Q, Q[1:]):
        if a["cik"] != b["cik"] or not 80 <= (date.fromisoformat(b["period"]) - date.fromisoformat(a["period"])).days <= 100 or a["nav"] < 25e6: continue
        r = P[(a["cik"], a["period"])]; x = [r[f"ret{k}"] for k in (1, 2, 3)]; ret = sum(v for v in x if v is not None and abs(v) < 50) / 100
        y, m = int(b["period"][:4]), int(b["period"][5:7]); D.append((b["S"] * b["red"], float(a["limit"]), a["S"] * a["red"], ret, a["cik"], y * 4 + (m - 1) // 3, float(np.log(a["nav"]))))
    Z = np.array(D); cap = np.percentile(Z[:, 0], 99); Z[:, 0] = np.minimum(Z[:, 0], cap); Z[:, 2] = np.minimum(Z[:, 2], cap); out = {}
    for name, cols in (("base", [1, 2]), ("with_return", [1, 2, 3]), ("no_lag", [1])):
        b, se, _ = fit(Z[:, 0], Z[:, cols], Z[:, 4], Z[:, 5]); out[name] = dict(n=len(Z), funds=len(np.unique(Z[:, 4])), limit=round(b[0], 4), se=round(se[0], 4), low=round(b[0] - 1.98 * se[0], 4), high=round(b[0] + 1.98 * se[0], 4), p_wild=round(wild(Z[:, 0], Z[:, cols], Z[:, 4], Z[:, 5]), 4))
    out["mean_next_inflow"] = dict(after_limit=round(Z[Z[:, 1] == 1, 0].mean(), 4), otherwise=round(Z[Z[:, 1] == 0, 0].mean(), 4), median_after_limit=round(float(np.median(Z[Z[:, 1] == 1, 0])), 4), median_otherwise=round(float(np.median(Z[Z[:, 1] == 0, 0])), 4), quarters_at_limit=int(Z[:, 1].sum()))
    def extra(name, K, cols): b, se, _ = fit(K[:, 0], K[:, cols], K[:, 4], K[:, 5]); out[name] = dict(n=len(K), funds=len(np.unique(K[:, 4])), limit=round(b[0], 4), se=round(se[0], 4), low=round(b[0] - 1.98 * se[0], 4), high=round(b[0] + 1.98 * se[0], 4))
    extra("with_size", Z, [1, 2, 6]); slow = {c for c in np.unique(Z[:, 4]) if np.median(Z[Z[:, 4] == c, 2]) <= .10}; K = Z[[z in slow for z in Z[:, 4]]]; extra("no_fast_growers", K, [1, 2, 6])      # both added after the first result
    both = {c for c in np.unique(Z[:, 4]) if 0 < Z[Z[:, 4] == c, 1].mean() < 1}; extra("funds_seen_in_both_states", Z[[z in both for z in Z[:, 4]]], [1, 2, 6]); L = Z.copy(); L[:, 0] = np.log(L[:, 0] + .005); L[:, 2] = np.log(L[:, 2] + .005); extra("log_inflow", L, [1, 2, 6])
    out = {k: {a: (b.item() if hasattr(b, "item") else b) for a, b in v.items()} for k, v in out.items()}
    (ROOT / "results" / "flowpanel.json").write_text(json.dumps(out, indent=1), encoding="utf-8"); [print(k, v) for k, v in out.items()]
