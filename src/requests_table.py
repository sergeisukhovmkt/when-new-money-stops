"""Turns data/requests.csv into request ratios. kind: S shares requested and offered; P percent of shares requested; R percent bought, all requests met;
F percent of requests filled and percent bought; D dollars bought and percent filled; T shares requested and bought, percent bought; C the same by share class; ? requests not stated."""
from collections import defaultdict
from datetime import date
import funds
num = lambda s: float(s.strip("=").replace(",", ""))

def rows():
    P = funds.panel(); out = []
    for r in funds.read("requests.csv"):
        c, d, k = int(r["cik"]), date.fromisoformat(r["deadline"]), r["kind"]; o = float(r["offer"]) / 100 if r["offer"] else None; a = [num(x) for x in r["a"].split("|")]; x = bought = None
        near = [q for q in P[c] if abs((date.fromisoformat(q["period"]) - d).days) <= 100]; nav = min(near, key=lambda q: abs((date.fromisoformat(q["period"]) - d).days))["nav"] if near else None
        if k == "S": x = a[0] / num(r["b"])
        elif k == "P": x = a[0] / 100 / o
        elif k == "R": bought = a[0] / 100; x = bought / o
        elif k == "?": bought = a[0] / 100
        elif k == "F": bought = num(r["b"]) / 100; x = bought / (a[0] / 100) / o
        elif k == "T": bought = num(r["c"]) / 100; x = a[0] / (num(r["b"]) if d != date(2023, 10, 18) else a[0]) * bought / o   # this report misprints 3,586,144 as 3,586.144
        elif k == "C": x = sum(a) / sum(t / (num(p) / 100) for t, p in zip(a, r["b"].split("|"))) / o
        elif k == "D" and nav: bought = sum(a) / nav; x = bought / (num(r["b"]) / 100) / o
        exact = x is not None and .995 <= x <= 1.03 and k in "SP"          # requests "equal to" the offer: the report may be giving shares bought
        out.append(dict(cik=c, deadline=d, offer=o, kind=k, x=None if exact else x, bought=bought, exact=exact))
    return sorted(out, key=lambda r: (r["cik"], r["deadline"]))
