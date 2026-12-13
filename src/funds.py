"""Applies the theory to interval-fund filings. Rules are fixed in DATA.md (written before any report was opened). Writes results/funds.json and data/fund_results.csv."""
import csv, json, math, statistics as st
from collections import Counter, defaultdict
from datetime import date
import numpy as np
from model import *
from sec import ROOT, cached

MUS, DELTAS = (.0032, .004, .006), (0.0, .01, .03)
read = lambda p: list(csv.DictReader(open(ROOT / "data" / p, encoding="utf-8")))
fl = lambda x: float(x) if x not in ("", None) else None

def bills():
    """Average 13-week Treasury bill yield by month, percent per month (Treasury daily file)."""
    p = ROOT / "data" / "bills.csv"            # saved copy, so that the analysis runs without the raw downloads
    if p.exists(): return {r["month"]: float(r["pct"]) for r in read("bills.csv")}
    d = defaultdict(list)
    for y in (2023, 2024, 2025, 2026):
        t = cached(f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{y}/all?type=daily_treasury_bill_rates&field_tdr_date_value={y}&page&_format=csv", f"bills_{y}.csv").decode()
        for r in csv.DictReader(t.splitlines()): m, _, yy = r["Date"].split("/"); d[f"{yy}-{m}"].append(float(r["13 WEEKS COUPON EQUIVALENT"]))
    out = {k: st.mean(v) / 12 for k, v in sorted(d.items())}; p.write_text("month,pct\n" + "\n".join(f"{k},{v!r}" for k, v in out.items()), encoding="utf-8"); return out

def offers():
    """Latest offer size (percent), spacing (quarters) and the history of offer sizes per fund. Repayments m are per unit of non-cash assets, as in runway.py."""
    D = defaultdict(dict)
    for r in read("offers.csv"):
        if "/A" in r["form"]: continue
        D[int(r["cik"])].setdefault(r["filed"], []).append(fl(r["offer"]))
    out = {}
    for c, v in D.items():
        days = sorted(v); last = [x for d in days[-4:] for x in v[d] if x is not None]
        gaps = [(date.fromisoformat(b) - date.fromisoformat(a)).days for a, b in zip(days, days[1:])]; gaps = [g for g in gaps if g > 14][-6:]
        if not last or not gaps: continue
        g = st.median(gaps); freq = min((1/3, 1.0, 2.0, 4.0), key=lambda q: abs(math.log(g / (91.3 * q))))
        hist = [(d, Counter(x for x in v[d] if x is not None).most_common(1)[0][0] / 100) for d in days if any(x is not None for x in v[d])]
        out[c] = dict(offer=Counter(last).most_common(1)[0][0] / 100, window=freq, history=hist)
    return out

def offer_in_force(o, day):
    """Offer size (share of shares) from the latest notice filed no later than `day`; before the first notice in the data, the first one."""
    h = o["history"]; past = [x for d, x in h if d <= day]
    return past[-1] if past else h[0][1]

def panel():
    """One report per fund and period (latest filed; if it was filed in parts, the part with most assets), in time order."""
    D = {}
    for r in sorted(read("nport.csv"), key=lambda r: (r["filed"], float(r["total"]))): D[(int(r["cik"]), r["period"])] = r
    P = defaultdict(list)
    for (c, p), r in sorted(D.items()):
        q = {k: (r[k] if k in ("name", "period", "form", "filed", "accession", "cik") else fl(r[k])) for k in r}; P[c].append(q)
        for k in q:                            # flows are amounts; some filers write redemptions with a minus sign
            if k.startswith(("sales", "reinvestment", "redemption")) and q[k] is not None: q[k] = abs(q[k])
    return P

liquid = lambda r: r["cash"] + r["mmf"] + r["repo"]
debt = lambda r: r["borrowed"] + r["reverse_repo"]
def months(p):
    y, m = int(p[:4]), int(p[5:7]); return [f"{y - (m <= k)}-{(m - k - 1) % 12 + 1:02d}" for k in (2, 1, 0)]

def mu_hat(rows, tb):
    """Mean quarterly excess return per unit of illiquid assets, with a Newey-West (3 lags) standard error. Reports with more than half of net assets in cash say little about illiquid assets and are skipped."""
    x = {}
    for r in rows:
        w = max(liquid(r) / r["nav"], 0) if r["nav"] else 1
        if w > .5: continue
        for k, m in enumerate(months(r["period"])):
            v = r[f"ret{k+1}"]
            if v is not None and m in tb and abs(v) < 50: x[m] = (v - tb[m]) / 100 / (1 - w)
    v = np.array([x[k] for k in sorted(x)]); n = len(v)
    if n < 12: return None, None, n
    e = v - v.mean(); s2 = e @ e / n + 2 * sum((1 - j / 4) * (e[j:] @ e[:-j]) / n for j in (1, 2, 3))
    return 3 * v.mean(), 3 * math.sqrt(max(s2, 0) / n), n

def need(K, D, mu, delta, m=.015, h=.08):
    f = Fund(cap=K, window=D, mu=mu, delta=delta, m=m, h=h)
    if f.muhat <= 0: return 1.0
    return omega_C(f) if f.kappa > f.floor else 0.0

def breakeven(K, D, w, delta, m=.015):
    """Excess return at which the liquid share w is exactly run-proof."""
    lo, hi = delta * m / (1 + delta) + 1e-9, .2
    for _ in range(60):
        mid = (lo + hi) / 2; lo, hi = (lo, mid) if need(K, D, mid, delta, m) <= w else (mid, hi)
    return hi

def ols(x, y, g):
    """Slope with intercept and fund-clustered standard error."""
    X = np.column_stack([np.ones(len(x)), x]); A = np.linalg.inv(X.T @ X); b = A @ X.T @ y; e = y - X @ b; M = np.zeros((2, 2)); G = sorted(set(g))
    for c in G: i = np.array([q == c for q in g]); u = X[i].T @ e[i]; M += np.outer(u, u)
    V = A @ M @ A * len(G) / max(len(G) - 1, 1); return b[1], math.sqrt(V[1, 1]), b[0]

if __name__ == "__main__":
    P, O, tb = panel(), offers(), bills(); F, drop = [], Counter()
    for c, rows in P.items():
        r = rows[-1]
        if r["period"] < "2026-06": drop["no report since June 2026"] += 1; continue
        if r["nav"] < 25e6: drop["net assets below 25m"] += 1; continue
        if c not in O: drop["no offer size or spacing"] += 1; continue
        K, D = O[c]["offer"], O[c]["window"]; w = liquid(r) / r["nav"]; m = r["debt_12m"] / 4 / max(r["level1"] + r["level2"] + r["ust"] + r["level3"] + r["nolevel"], 1) if r["debt"] > .5 * r["nav"] else None; mu, se, n = mu_hat(rows, tb)
        f = Fund(cap=K, window=D); wc = min(max(w, 0), .999)
        q = dict(cik=c, name=r["name"], period=r["period"], nav=r["nav"], offer=K, window=D, omega=w, broad=(liquid(r) + r["ust"] + r["level1"]) / r["nav"], borrowed=debt(r) / r["nav"], debt=r["debt"] / r["nav"], level3=(r["level3"] + r["nolevel"]) / r["nav"],
                 m=m, mu=mu, mu_se=se, months=n, lasts=survival_time(f, wc) if f.k > 0 else None)
        for mm in MUS:
            for d in DELTAS: q[f"need_{mm*1e4:.0f}_{d*100:.0f}"] = need(K, D, mm, d)
        for d in DELTAS: q[f"even_{d*100:.0f}"] = breakeven(K, D, wc, d)
        F.append(q)
    with open(ROOT / "data" / "fund_results.csv", "w", newline="", encoding="utf-8") as fh: wr = csv.DictWriter(fh, F[0].keys()); wr.writeheader(); wr.writerows(F)
    qt = lambda k, S=F: [round(float(x), 4) for x in np.percentile([q[k] for q in S if q[k] is not None], (10, 25, 50, 75, 90))]
    R = dict(funds=len(F), dropped=dict(drop), offers=dict(Counter(f"{q['offer']:.1%} every {q['window']:.2f}q" for q in F).most_common()), omega=qt("omega"), broad=qt("broad"), lasts=qt("lasts"), borrowed=qt("borrowed"), m=qt("m"), nav=sum(q["nav"] for q in F))
    R["below_one_offer"] = sum(q["omega"] < q["offer"] for q in F); R["se_above_8bp"] = sum(q["mu_se"] > .0008 for q in F if q["mu"] is not None)
    R["even"] = {f"{d:.0%}": st.median(q[f"even_{d*100:.0f}"] for q in F) for d in DELTAS}
    R["safe"] = {f"mu {mm:.2%} delta {d:.0%}": [sum(q["omega"] > q[f"need_{mm*1e4:.0f}_{d*100:.0f}"] or q[f"need_{mm*1e4:.0f}_{d*100:.0f}"] == 0 for q in F), sum(q[f"need_{mm*1e4:.0f}_{d*100:.0f}"] == 0 for q in F), round(st.median(q[f"need_{mm*1e4:.0f}_{d*100:.0f}"] for q in F), 4)] for mm in MUS for d in DELTAS}
    M = [q for q in F if q["mu"] is not None]; R["mu"] = dict(funds=len(M), mean=qt("mu", M), se=qt("mu_se", M))
    for d in DELTAS:
        z = [(q["mu"] - q[f"even_{d*100:.0f}"]) / max(q["mu_se"], 1e-9) for q in M]; R["mu"][f"delta {d:.0%}"] = dict(above=sum(x > 1.96 for x in z), below=sum(x < -1.96 for x in z), unknown=sum(abs(x) <= 1.96 for x in z))
    E, allq, used = [], 0, set()
    for c, rows in P.items():
        if c not in O: continue
        if O[c]["window"] > 1: continue                                  # offers every six months or less often: no quarterly cap to compare with
        for a, b in zip(rows, rows[1:]):
            gap = (date.fromisoformat(b["period"]) - date.fromisoformat(a["period"])).days
            if not 80 <= gap <= 100 or a["nav"] < 25e6: continue
            capq = offer_in_force(O[c], b["period"]) * max(1 / O[c]["window"], 1)
            allq += 1; used.add(c); red = sum(b[f"redemption{k}"] for k in (1, 2, 3)); sal = sum(b[f"sales{k}"] + b[f"reinvestment{k}"] for k in (1, 2, 3)); n0 = a["nav"]
            if red / n0 >= .95 * capq: E.append(dict(cik=c, name=b["name"], period=b["period"], cap=capq, red=red / n0, net=(sal - red) / n0, w0=liquid(a) / n0, w1=liquid(b) / b["nav"], dL=(liquid(b) - liquid(a)) / n0, dB=(debt(b) - debt(a)) / n0))
    Z = [e for e in E if e["net"] < 0]; R["limit"] = dict(quarters=allq, all_funds=len(used), at_limit=len(E), funds=len({e["cik"] for e in E}), net_outflow=len(Z), net_outflow_funds=len({e["cik"] for e in Z}), by_period=dict(sorted(Counter(e["period"][:7] for e in E).items())))
    if len(Z) >= 20:
        x, g = np.array([e["net"] for e in Z]), [e["cik"] for e in Z]
        for k in ("dL", "dB"): b, s, i = ols(x, np.array([e[k] for e in Z]), g); R["limit"]["slope_" + k] = [round(b, 3), round(s, 3), round(i, 4)]
        R["limit"]["w0"] = [round(float(v), 4) for v in np.percentile([e["w0"] for e in Z], (10, 25, 50, 75, 90))]; R["limit"]["w1"] = [round(float(v), 4) for v in np.percentile([e["w1"] for e in Z], (10, 25, 50, 75, 90))]
    with open(ROOT / "data" / "limit_quarters.csv", "w", newline="", encoding="utf-8") as fh: wr = csv.DictWriter(fh, E[0].keys()); wr.writeheader(); wr.writerows(E)
    json.dump(R, open(ROOT / "results" / "funds.json", "w"), indent=1, default=int); print(json.dumps(R, default=int))
