"""Debt positions of every N-PORT report, one row each: data/raw/holdings.csv.gz (large, needs the raw downloads; not part of run_all)."""
import csv, gzip, re, xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
from sec import ROOT, RAW
from nport import local

K = ("cik", "period", "issuer", "title", "cusip", "maturity", "rate", "kind", "cat", "level", "default", "balance", "value", "restricted")
def job(r):
    root = ET.fromstring(gzip.decompress(local(r).read_bytes()))
    for e in root.iter(): e.tag = e.tag.rsplit("}", 1)[-1]
    end = root.findtext(".//genInfo/repPdDate"); out = []
    for s in root.iter("invstOrSec"):
        d = s.find("debtSec"); t = lambda k: (s.findtext(k) or "").strip()
        if d is None or t("units") != "PA" or t("payoffProfile") != "Long" or t("curCd") not in ("USD", ""): continue
        if t("assetCat") in ("RA", "STIV") or t("issuerCat") == "UST": continue
        try: b, v = float(t("balance")), float(t("valUSD"))
        except ValueError: continue
        if b <= 0 or v <= 0: continue
        g = lambda k: (d.findtext(k) or "").strip()
        out.append((r["cik"], end, re.sub(r"\s+", " ", t("name"))[:120], re.sub(r"\s+", " ", t("title"))[:160], t("cusip"), g("maturityDt"), g("annualizedRt"), g("couponKind"), t("assetCat"), t("fairValLevel"), g("isDefault"), b, v, t("isRestrictedSec")))
    return out

if __name__ == "__main__":
    L = [r for r in csv.DictReader(open(ROOT / "data" / "nport_list.csv", encoding="utf-8")) if local(r).exists()]; n = 0
    with gzip.open(RAW / "holdings.csv.gz", "wt", newline="", encoding="utf-8") as f, ProcessPoolExecutor(6) as ex:
        w = csv.writer(f); w.writerow(K)
        for rows in ex.map(job, L, chunksize=4): w.writerows(rows); n += len(rows)
    print(n, "positions,", len(L), "reports")
