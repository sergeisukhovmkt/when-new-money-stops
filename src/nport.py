"""Downloads public N-PORT reports and reduces each to one row of data/nport.csv. Raw files stay in data/raw (not for publication)."""
import csv, gzip, sys, xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from sec import ROOT, RAW, get

def url(r): return f"https://www.sec.gov/Archives/edgar/data/{r['cik']}/{r['accession'].replace('-', '')}/primary_doc.xml"
def local(r): return RAW / "nport" / f"{r['accession']}.xml.gz"
def num(x):
    try: return float(x)
    except (TypeError, ValueError): return 0.0

def classes(R):
    """Monthly returns by share class, without classes whose returns are net of a sales load charged again every month, or that had not started yet.
    A class is dropped if it trails the best class by more than 0.5 points a month on average over the report's three months."""
    R = [[None if v in (None, "", "N/A") else float(v) for v in r] for r in R]; mean = lambda x: sum(x) / len(x) if x else 0.0
    if any(v for r in R for v in r): R = [r for r in R if any(r)]
    R = [r for r in R if any(v is not None for v in r)]
    if not R: return R
    best = max(R, key=lambda r: mean([v for v in r if v is not None])); return [r for r in R if mean([b - v for v, b in zip(r, best) if v is not None and b is not None]) <= .5]

def parse(xml):
    """Aggregates of one report; amounts in US dollars."""
    root = ET.fromstring(xml)
    for e in root.iter(): e.tag = e.tag.rsplit("}", 1)[-1]
    g, f = root.find(".//genInfo"), root.find(".//fundInfo"); t = lambda e, k: (e.findtext(k) or "").strip()
    end = date.fromisoformat(t(g, "repPdDate"))
    o = dict(name=t(g, "regName"), period=end.isoformat(), assets=num(t(f, "totAssets")), liabilities=num(t(f, "totLiabs")), nav=num(t(f, "netAssets")), cash=num(t(f, "cshNotRptdInCorD")))
    o["borrowed"] = sum(num(e.text) for e in f if e.tag.startswith(("amtPayOneYr", "amtPayAftOneYr")))
    for k in ("mmf", "repo", "reverse_repo", "ust", "level1", "level2", "level3", "nolevel", "debt", "debt_12m", "total"): o[k] = 0.0
    o["holdings"] = 0
    for s in root.iter("invstOrSec"):
        v = num(t(s, "valUSD")); c = t(s, "assetCat"); i = t(s, "issuerCat"); lv = t(s, "fairValLevel"); d = s.find("debtSec"); o["holdings"] += 1; o["total"] += v
        if s.find("derivativeInfo") is not None and c not in ("STIV", "RA"): continue
        if c == "STIV": o["mmf"] += v; continue
        if c == "RA":                       # category RA holds both sides: reverse repurchase agreements are secured borrowing
            rev = v < 0 or (s.findtext(".//transCat") or "").lower().startswith("reverse"); o["reverse_repo" if rev else "repo"] += abs(v); continue
        if i == "UST" and d is not None: o["ust"] += v
        else: o[{"1": "level1", "2": "level2", "3": "level3"}.get(lv, "nolevel")] += v
        if d is not None and i != "UST":
            o["debt"] += v
            try: days = (date.fromisoformat(t(d, "maturityDt")) - end).days
            except ValueError: days = 10**6
            if 0 <= days <= 365: o["debt_12m"] += v
    R = classes([[e.get(f"rtn{k}") for k in (1, 2, 3)] for e in f.iter("monthlyTotReturn")])
    for k in range(3):
        x = sorted(r[k] for r in R if r[k] is not None); o[f"ret{k+1}"] = x[len(x) // 2] if x else ""
        m = f.find(f"mon{k+1}Flow"); m = m.attrib if m is not None else {}
        for a in ("sales", "reinvestment", "redemption"): o[f"{a}{k+1}"] = num(m.get(a))
    return o

def job(r):
    try: return dict(cik=r["cik"], accession=r["accession"], form=r["form"], filed=r["filed"], **parse(gzip.decompress(local(r).read_bytes())))
    except Exception as e: return dict(error=f"{r['accession']} {type(e).__name__} {e}")

if __name__ == "__main__":
    L = sorted(csv.DictReader(open(ROOT / "data" / "nport_list.csv", encoding="utf-8")), key=lambda r: r["period"], reverse=True); (RAW / "nport").mkdir(parents=True, exist_ok=True); bad = []
    for n, r in enumerate(L):
        if not local(r).exists():
            try: b = gzip.compress(get(url(r)), 6)
            except Exception as e: bad.append((r["accession"], str(e))); print("failed", bad[-1], flush=True); continue
            p = local(r); q = p.with_suffix(".part"); q.write_bytes(b); q.replace(p)
        if n % 100 == 0: print(n, "of", len(L), flush=True)
    with ProcessPoolExecutor(6) as ex: rows = list(ex.map(job, [r for r in L if local(r).exists()], chunksize=4))
    err = [r["error"] for r in rows if "error" in r]; rows = [r for r in rows if "error" not in r]
    with open(ROOT / "data" / "nport.csv", "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
    print(len(rows), "reports parsed,", len(bad), "not downloaded,", len(err), "not parsed", err[:5])
