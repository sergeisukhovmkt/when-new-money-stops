"""Cash flow statements of funds at their cap, from Forms N-CSR and N-CSRS. Rules in REALITY.md. Needs the downloaded reports (tenders.py). Writes data/cashflows.csv."""
import csv, gzip, json, re
from datetime import date
from funds import panel
from sec import ROOT, RAW

N = r"\$?\s*(\(?\s*\$?\s*[\d,]{3,}(?:\.\d+)?|[—–-](?=\s))"
LAB = dict(
    buy=r"(?:purchases?|payments? (?:for|to)(?: the)? purchases?|cost of (?:purchases|investments purchased)|acquisitions?)(?: of| to acquire)? (?:of )?(?:long-term |portfolio |private |real estate |underlying |other )*(?:investments?|securities|investment securities|investment funds|loans?|private investment funds)[^$\d]{0,90}?",
    sell=r"(?:proceeds (?:from|received from)[^$\d]{0,40}?(?:sales?|dispositions?|disposals?|paydowns?|investments|redemptions?|maturit)[^$\d]{0,120}?|sales? (?:and \w+ )?of (?:long-term |portfolio )?(?:investments?|securities)[^$\d]{0,90}?)",
    sold=r"(?:proceeds (?:from|on)[^$\d]{0,30}?(?:shares?|subscriptions|capital)[^$\d]{0,90}?|subscriptions? (?:received|proceeds)?[^$\d]{0,60}?|(?:common )?shares (?:sold|issued)[^$\d]{0,60}?)",
    red=r"(?:(?:payments?|cost|cash paid|payouts?)[^$\d]{0,30}?shares? (?:of beneficial interest )?(?:redeemed|repurchased|tendered)[^$\d]{0,80}?|(?:payments?|cash paid)[^$\d]{0,20}?(?:repurchases?|redemptions?|tenders?)[^$\d]{0,80}?|repurchases? of (?:common )?shares[^$\d]{0,80}?|(?:shareholder )?redemptions paid[^$\d]{0,60}?|shares (?:redeemed|repurchased)[^$\d]{0,60}?|cost of shares (?:redeemed|repurchased)[^$\d]{0,60}?)",
    dist=r"(?:(?:cash )?(?:distributions?|dividends?)[^$\d]{0,30}?(?:paid|shareholders)[^$\d]{0,80}?)",
    draw=r"(?:(?:proceeds from|borrowings? (?:on|from|under)|advances? (?:from|on)|draws? on)[^$\d]{0,30}?(?:credit facilit\w+|lines? of credit|borrowings?|loan|revolv\w+|notes?|facility)[^$\d]{0,60}?|(?:increase in )?borrowings[^$\d]{0,30}?)",
    repay=r"(?:(?:repayments?|payments?|paydowns?)[^$\d]{0,30}?(?:credit facilit\w+|lines? of credit|borrowings?|loan|revolv\w+|notes?|facility)[^$\d]{0,60}?)")
val = lambda s: 0.0 if not re.search(r"\d", s) else float(re.sub(r"[^\d.]", "", s))

def statement(s):
    """Operating and financing parts of the first usable cash flow statement."""
    for m in re.finditer(r"(?i)cash flows?\s*(?:provided by|used in|from|used for|\(used in\)|/|\(|\)|and|\s)*operating activities", s):
        t = s[m.start():m.start() + 7000]; k = re.search(r"(?i)cash flows?\s*(?:provided by|used in|from|used for|\(used in\)|/|\(|\)|and|\s)*financing activities", t)
        if k and 500 < k.start(): return t[:k.start()], t[k.start():k.start() + 1900]
    return None

def scale(s, i): return 1000.0 if re.search(r"(?i)(?:in|\$) ?thousands|000s", s[max(0, i - 1500):i + 200]) else 1.0

def first(lab, t):
    m = re.search("(?i)" + LAB[lab] + N, t); return val(m.group(1)) if m else None
def total(lab, t): return sum(val(m.group(1)) for m in re.finditer("(?i)" + LAB[lab] + N, t))

def rows():
    P = panel(); D = json.load(open(ROOT / "data" / "csr_list.json")); out = []; seen = [0, 0]
    for c, v in D.items():
        Q = P.get(int(c), [])
        for f, form, acc, doc, size in sorted(v):
            p = RAW / "csr" / f"{acc}.txt.gz"
            if not p.exists() or not form.startswith("N-CSR") or "/A" in form: continue
            seen[0] += 1; s = re.sub(r"\s+", " ", gzip.decompress(p.read_bytes()).decode("utf-8")); a = statement(s)
            if not a: continue
            seen[1] += 1; op, fin = a; fin = re.split(r"(?i)net (?:increase|decrease|change)[^.]{0,40} in (?:cash|restricted)", fin)[0]
            n = 2 if form.startswith("N-CSRS") else 4; q = [x for x in Q if 25 <= (date.fromisoformat(f) - date.fromisoformat(x["period"])).days <= 110]
            if not q: continue
            e = max(q, key=lambda x: x["period"]); i = Q.index(e); W = Q[max(0, i - n + 1):i + 1]
            if len(W) < n or not (n - 1) * 80 <= (date.fromisoformat(e["period"]) - date.fromisoformat(W[0]["period"])).days <= (n - 1) * 100: continue
            fl = lambda k: sum(x[f"{k}{j}"] or 0 for x in W for j in (1, 2, 3)); R, S = fl("redemption"), fl("sales"); g = {k: first(k, op) for k in ("buy", "sell")}; g.update({k: first(k, fin) for k in ("red", "sold", "dist")}); g.update({k: total(k, fin) for k in ("draw", "repay")})
            if not R or not g["red"] or g["buy"] is None or g["sell"] is None: continue
            u = min((1.0, 1000.0), key=lambda u: abs(g["red"] * u / R - 1)); g = {k: None if x is None else x * u for k, x in g.items()}
            ok = abs(g["red"] / R - 1) <= .15 and g["sold"] is not None and abs(g["sold"] - S) <= .15 * max(S, R)
            out.append(dict(cik=int(c), name=e["name"], accession=acc, end=e["period"], quarters=n, nav=e["nav"], nport_red=R, nport_sold=S, ok=int(ok), **g))
    print(seen, "reports, statements;", len(out), "parsed;", sum(r["ok"] for r in out), "agree with N-PORT"); return out

if __name__ == "__main__":
    R = rows()
    with open(ROOT / "data" / "cashflows.csv", "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, R[0].keys(), lineterminator="\n"); w.writeheader(); w.writerows(R)
