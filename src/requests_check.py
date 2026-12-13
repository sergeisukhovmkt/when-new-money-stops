"""Checks data/requests.csv (typed from shareholder reports) against three sources of the same funds:
1. the report itself: every typed number stands verbatim near its date; 2. N-23C3 notices: the offer size; 3. N-PORT: shares redeemed around the deadline."""
import csv, gzip, json, re
from datetime import date
import funds
from sec import ROOT, RAW, cached, get
from notices import text
M = "January February March April May June July August September October November December".split()

def report(cik, acc):
    p = RAW / "csr" / f"{acc}.txt.gz"
    if not p.exists():
        doc = next(d for f, t, a, d, s in json.load(open(ROOT / "data" / "csr_list.json"))[cik] if a == acc)
        p.parent.mkdir(exist_ok=True); p.write_bytes(gzip.compress(text(get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{doc}")).encode("utf-8"), 6))
    return gzip.decompress(p.read_bytes()).decode("utf-8")

def date_rx(d):
    y, m, k = d.year, d.month, d.day
    return rf"{M[m-1]}\s+{k}\s*,\s*{y}|\b0?{m}/0?{k}/(?:{y}|{y % 100:02d})\b"

if __name__ == "__main__":
    R = funds.read("requests.csv"); bad = []; off = []; red = []; N = {}
    for r in funds.read("offers.csv"):
        if r["offer"] and "/A" not in r["form"]: N.setdefault(int(r["cik"]), []).append((date.fromisoformat(r["filed"]), float(r["offer"])))
    import requests_table as T
    P = funds.panel(); n = 0
    for r in R:
        s = report(r["cik"], r["accession"]); d = date.fromisoformat(r["deadline"]); at = [m.start() for m in re.finditer(date_rx(d), s)]
        if not at: bad.append((r["cik"], r["deadline"], "date")); continue
        for v in (x for k in "abc" for x in r[k].split("|") if x and x[0] != "="):
            n += 1; pos = [m.start() for m in re.finditer(r"(?<![\d.,])" + re.escape(v) + r"(?![\d])", s)]
            if not any(abs(p - a) < 2600 for p in pos for a in at): bad.append((r["cik"], r["deadline"], v))
        q = [o for f, o in N.get(int(r["cik"]), []) if 14 <= (d - f).days <= 75]
        if q and r["offer"] and abs(q[-1] - float(r["offer"])) > .01: off.append((r["cik"], r["deadline"], r["offer"], q))
    for r in T.rows():                          # purchases implied by the table against redemptions in N-PORT, months -1..+1 around the deadline
        if r["bought"] is None: continue
        w = [(x[f"redemption{k+1}"] or 0) / x["nav"] for x in P[r["cik"]] for k, m in enumerate(funds.months(x["period"])) if abs((int(m[:4]) - r["deadline"].year) * 12 + int(m[5:]) - r["deadline"].month) <= 1]
        if len(w) == 3: red.append((sum(w), r["bought"], r["cik"], str(r["deadline"])))
    big = [x for x in red if abs(x[0] - x[1]) > max(.01, .25 * x[1])]
    print(len(R), "rows,", n, "numbers; not found near the date:", bad); print("offer differs from the notice:", off); print("redemptions compared:", len(red), "differ:", len(big)); [print("  N-PORT %.3f table %.3f %s %s" % x) for x in big]
    json.dump(dict(rows=len(R), numbers=n, not_found=bad, offer_differs=off, redemptions_compared=len(red), redemptions_differ=[list(x) for x in big]), open(ROOT / "results" / "requests_check.json", "w"), indent=1)
