"""Interval funds = every filer of a repurchase notice (Form N-23C3A/B/C) since 2024, with their public N-PORT reports.
Uses open endpoints only. Writes data/notices.csv, data/funds.csv and data/nport_list.csv."""
import csv, json, sys
from sec import ROOT, cached

START, END = "2024-01-01", "2026-12-10"

def notices():
    out = {}
    for fm in ("N-23C3A", "N-23C3B", "N-23C3C"):
        for y in (2024, 2025, 2026):
            for a, b in ((f"{y}-01-01", f"{y}-06-30"), (f"{y}-07-01", f"{y}-12-31")):
                b = min(b, END); k = 0
                while True:
                    j = json.loads(cached(f"https://efts.sec.gov/LATEST/search-index?q=&forms={fm}&startdt={a}&enddt={b}&from={k}", f"search/{fm}_{a}_{k}.json"))
                    H = j["hits"]["hits"]
                    for h in H:
                        s = h["_source"]; acc, doc = h["_id"].split(":")
                        for c, n in zip(s["ciks"], s["display_names"]):
                            out[(acc, doc, c)] = dict(cik=int(c), name=n.split("  (CIK")[0], form=s["form"], filed=s["file_date"], period=s.get("period_ending") or "", accession=acc, doc=doc, type=s.get("file_type") or "")
                    k += 100
                    if k >= j["hits"]["total"]["value"] or not H: break
    return sorted(out.values(), key=lambda r: (r["cik"], r["filed"], r["doc"]))

def save(path, rows):
    with open(ROOT / "data" / path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)

if __name__ == "__main__":
    N = notices(); save("notices.csv", N); ciks = sorted({r["cik"] for r in N}); F, P = [], []
    for c in ciks:
        s = json.loads(cached(f"https://data.sec.gov/submissions/CIK{c:010d}.json", f"submissions/{c}.json")); blocks = [s["filings"]["recent"]]
        for x in s["filings"]["files"]: blocks.append(json.loads(cached("https://data.sec.gov/submissions/" + x["name"], "submissions/" + x["name"])))
        mine = []
        for r in blocks:
            for i, fm in enumerate(r["form"]):
                if fm in ("NPORT-P", "NPORT-P/A") and r["reportDate"][i] >= "2023-10-01":
                    mine.append(dict(cik=c, form=fm, period=r["reportDate"][i], filed=r["filingDate"][i], accession=r["accessionNumber"][i], size=r["size"][i]))
        P += mine
        F.append(dict(cik=c, name=s["name"], notices=len({r["accession"] for r in N if r["cik"] == c}), last_notice=max(r["filed"] for r in N if r["cik"] == c), nport=len(mine), last_nport=max((m["period"] for m in mine), default="")))
    save("funds.csv", F); save("nport_list.csv", P)
    print(len(N), "notice documents,", len({r["accession"] for r in N}), "notices,", len(ciks), "filers,", len(P), "N-PORT reports,", round(sum(p["size"] for p in P) / 1e6), "MB of filings")
    print("filers without N-PORT:", [f["name"] for f in F if not f["nport"]])
