"""Second, independent reading of the latest reports (regular expressions, not the XML tree) and a search for cash-like holdings outside the cash categories."""
import csv, gzip, random, re
from collections import Counter, defaultdict
from sec import ROOT, RAW
import funds
CASHLIKE = re.compile(r"money\s*market|government\s+(portfolio|obligations|select|cash)|treasury\s+(obligations|instruments|portfolio|money|trust|only)|liquid(ity)?\s+(assets|reserve|funds?)|cash\s+(reserve|management|trust|portfolio)|first american|fidelity inv|short[- ]term (inv|fund|government)|sweep|demand deposit", re.I)
tag = lambda s, k: (re.search(rf"<(?:\w+:)?{k}>([^<]*)<", s) or [None, ""])[1]
if __name__ == "__main__":
    P = funds.panel(); L = [r[-1] for r in P.values() if r[-1]["period"] >= "2026-06" and r[-1]["nav"] >= 25e6]; bad, odd = [], []
    for r in L:
        s = gzip.decompress((RAW / "nport" / f"{r['accession']}.xml.gz").read_bytes()).decode("utf-8", "replace"); H = re.findall(r"<(?:\w+:)?invstOrSec>.*?</(?:\w+:)?invstOrSec>", s, re.S)
        nav, cash = float(tag(s, "netAssets") or 0), tag(s, "cshNotRptdInCorD"); cash = float(cash) if cash not in ("", "N/A") else 0.0
        st = sum(float(tag(h, "valUSD") or 0) for h in H if re.search(r"<(?:\w+:)?assetCat>(STIV|RA)<", h) and "Reverse repurchase" not in h)
        if abs(nav - r["nav"]) > 1 or abs(cash + st - funds.liquid(r)) > 1: bad.append((r["name"], nav, r["nav"], cash + st, funds.liquid(r)))
        for h in H:
            c = tag(h, "assetCat") or (re.search(r'assetCat="(\w+)"', h) or re.search(r'desc="([^"]*)"', h) or [0, "?"])[1]; n = tag(h, "name") + " / " + tag(h, "title"); v = float(tag(h, "valUSD") or 0)
            if c not in ("STIV", "RA") and CASHLIKE.search(n) and v > .002 * nav: odd.append((round(v / nav, 4), r["name"][:36], c, n[:90]))
    print(len(L), "reports re-read; mismatches:", len(bad), bad[:3]); print("cash-like outside the categories:", len(odd))
    for o in sorted(odd, reverse=True)[:45]: print(" ", *o, sep=" | ")
    print("negative liquid:", [(r["name"], round(funds.liquid(r) / r["nav"], 3)) for r in L if funds.liquid(r) < 0]); print("liquid zero:", sum(funds.liquid(r) == 0 for r in L), [r["name"][:40] for r in L if funds.liquid(r) == 0])
