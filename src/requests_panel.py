"""Did cash help when requests exceeded the offer? Rules fixed in DATA.md before the relation was computed. Writes results/requests_panel.json and data/request_pairs.csv."""
import csv, json, math
from collections import defaultdict
from datetime import date
import numpy as np
from scipy.stats import fisher_exact, t as T
import funds, requests_table
from sec import ROOT

def fit(y, X, g):
    """OLS with standard errors clustered by fund (CR1); the interval uses t with (funds - 1) degrees of freedom."""
    X = np.column_stack([np.ones(len(y)), X]); B = np.linalg.pinv(X.T @ X); b = B @ X.T @ y; u = y - X @ b; G = sorted(set(g)); g = np.array(g)
    S = sum(np.outer(v, v) for v in (X[g == c].T @ u[g == c] for c in G)); n, k = X.shape; V = B @ S @ B * len(G) / (len(G) - 1) * (n - 1) / (n - k); return b, np.sqrt(np.diag(V)), len(G)

def wild(y, X, g, j=1, n=9999, seed=7):
    """Two-sided p-value for coefficient j = 0: wild cluster bootstrap with the null imposed."""
    rng = np.random.default_rng(seed); Z = np.delete(X, j - 1, 1); Z1 = np.column_stack([np.ones(len(y)), Z]); f = Z1 @ np.linalg.lstsq(Z1, y, rcond=None)[0]; u = y - f
    G, ix = np.unique(g, return_inverse=True); b, s, _ = fit(y, X, g); t0 = abs(b[j] / s[j]); c = 0
    for _ in range(n): b, s, _ = fit(f + u * rng.choice((-1., 1.), len(G))[ix], X, g); c += abs(b[j] / s[j]) >= t0 - 1e-12
    return float((c + 1) / (n + 1))

def est(D, cov, y="dx", boot=False):
    D = [d for d in D if d[y] is not None and all(d[c] is not None for c in cov)]
    if len(D) < 12 or len({d["cik"] for d in D}) < 5: return None
    Y = np.array([d[y] for d in D]); X = np.array([[d[c] for c in cov] for d in D]); g = [d["cik"] for d in D]; b, s, G = fit(Y, X, g); q = T.ppf(.975, G - 1)
    r = dict(pairs=len(D), funds=G, coef={c: [round(float(b[i + 1]), 3), round(float(s[i + 1]), 3), round(float(b[i + 1] - q * s[i + 1]), 2), round(float(b[i + 1] + q * s[i + 1]), 2)] for i, c in enumerate(cov)})
    if boot: r["p_wild"] = round(wild(Y, X, g), 3)
    return r

def build(floor=.2):
    P = funds.panel(); H = defaultdict(list); out = []
    for r in requests_table.rows(): H[r["cik"]].append(r)
    for c, L in H.items():
        for i, r in enumerate(L):
            if r["x"] is None or r["x"] <= 1: continue
            old = [q for q in P[c] if date.fromisoformat(q["period"]) < r["deadline"]]
            if not old or (r["deadline"] - date.fromisoformat(old[-1]["period"])).days > 150: continue
            q = old[-1]; n = L[i + 1] if i + 1 < len(L) and 20 <= (L[i + 1]["deadline"] - r["deadline"]).days <= 130 else None; z = n["x"] if n else None
            ln = lambda v: math.log(max(v, floor)); ret = [q[f"ret{k}"] for k in (1, 2, 3)]; k = r["offer"] or .05
            out.append(dict(cik=c, name=q["name"], deadline=str(r["deadline"]), x=r["x"], next=z, offer=r["offer"], omega=funds.liquid(q) / q["nav"], broad=(funds.liquid(q) + (q["ust"] or 0) + (q["level1"] or 0)) / q["nav"], debt=funds.debt(q) / q["nav"],
                       nomark=((q["level3"] or 0) + (q["nolevel"] or 0)) / q["nav"], ret=sum(ret) / 100 if None not in ret else None, filled=min(1, (r["bought"] or k) / (r["x"] * k)), lnx=math.log(r["x"]),
                       dx=ln(z) - math.log(r["x"]) if z is not None else None, dq=ln(z * n["offer"] / .05) - math.log(r["x"] * r["offer"] / .05) if z is not None and r["offer"] else None, first=i == 0 or (L[i - 1]["x"] is not None and L[i - 1]["x"] <= 1), i=i))
            if out[-1]["first"]:                      # does the wave end (requests at or below the offer) within the next four offers?
                f = [(v["x"], (v["deadline"] - r["deadline"]).days) for v in L[i + 1:i + 5]]; e = next((j for j, v in enumerate(f) if v[0] is not None and v[0] <= 1), None)
                out[-1]["ends"] = 1 if e is not None else (0 if len(f) == 4 else None)   # bought at the limit with requests not stated: not ended
            else: out[-1]["ends"] = None
    return out

if __name__ == "__main__":
    D = build(); A = [d for d in D if d["dx"] is not None]; w = np.array([d["omega"] for d in A]); H = [d for d in A if d["x"] > 1.4]
    with open(ROOT / "data" / "request_pairs.csv", "w", newline="", encoding="utf-8") as f: wr = csv.DictWriter(f, D[0].keys()); wr.writeheader(); wr.writerows(D)
    pc = lambda v: [round(float(q), 3) for q in np.percentile(v, (10, 25, 50, 75, 90))]
    R = dict(oversubscribed=len(D), funds=len({d["cik"] for d in D}), pairs=len(A), omega=pc(w), x=pc([d["x"] for d in A]), next_over_this=pc([math.exp(d["dx"]) for d in A]), rose=sum(d["dx"] > 0 for d in A), large_effect=round(-math.log(2) / .1, 2))
    R["main"] = est(A, ["omega", "lnx"], boot=True); R["above 140%"] = est(H, ["omega", "lnx"], boot=True); R["requests per share"] = est(A, ["omega", "lnx"], "dq"); R["broad"] = est(A, ["broad", "lnx"], boot=True); R["no floor"] = est([d for d in build(1e-4) if d["next"]], ["omega", "lnx"])
    R["omega below 20%"] = est([d for d in A if d["omega"] < .2], ["omega", "lnx"], boot=True)
    for c in ("ret", "nomark", "debt", "filled"): R["with " + c] = est(A, ["omega", "lnx", c])
    R["all"] = est(A, ["omega", "lnx", "ret", "nomark", "debt"]); L = {}
    for c in sorted({d["cik"] for d in A}): r = est([d for d in A if d["cik"] != c], ["omega", "lnx"]); L[c] = r["coef"]["omega"][0]
    R["leave one fund out"] = [min(L.values()), max(L.values())]
    R["by buffer"] = {f"{a:.0%}-{b:.0%}": dict(pairs=len(S), funds=len({d["cik"] for d in S}), next_over_this=round(float(np.median([d["next"] / d["x"] for d in S])), 2), fell_below_offer=sum(d["next"] <= 1 for d in S)) for a, b in ((0, .02), (.02, .05), (.05, .1), (.1, .2), (.2, 1)) for S in [[d for d in A if a <= d["omega"] < b]]}
    Q = [d for d in A if d["x"] <= 1.6]; hi = [d for d in Q if d["omega"] >= .2]; lo = [d for d in Q if d["omega"] < .2]; a, b = sum(d["next"] <= 1 for d in hi), sum(d["next"] <= 1 for d in lo)
    R["mild waves (requests up to 160% of the offer)"] = dict(high=[a, len(hi)], low=[b, len(lo)], fisher_p=round(float(fisher_exact([[a, len(hi) - a], [b, len(lo) - b]])[1]), 3)); R["omega 20% and above"] = [dict(fund=d["name"], deadline=d["deadline"], omega=round(d["omega"], 3), x=round(d["x"], 2), next=round(d["next"], 2)) for d in A if d["omega"] >= .2]
    E = [d for d in D if d["ends"] is not None]; m = float(np.median([d["omega"] for d in E])) if E else None
    R["waves"] = dict(n=len(E), funds=len({d["cik"] for d in E}), ended=sum(d["ends"] for d in E), median_omega=m, above=[sum(d["ends"] for d in E if d["omega"] > m), sum(d["omega"] > m for d in E)], below=[sum(d["ends"] for d in E if d["omega"] <= m), sum(d["omega"] <= m for d in E)])
    json.dump(R, open(ROOT / "results" / "requests_panel.json", "w"), indent=1); print(json.dumps(R, indent=None).replace('}, "', '},\n"'))
