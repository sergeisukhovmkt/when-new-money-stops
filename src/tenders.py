"""How much did investors ask for? Reads annual and semi-annual shareholder reports (N-CSR, N-CSRS) of funds that reached their cap and
collects the passages that disclose tendered amounts. Writes data/tender_passages.csv for reading by eye."""
import csv, gzip, json, re
from sec import ROOT, RAW, get
from notices import text

NUM = r"\d[\d,]*(?:\.\d+)?"
KIND = (("fraction", r"(?i)(?:repurchased|accepted|fulfilled|satisfied|purchased|honou?red)[^.]{0,80}?\d[\d.]*\s*%[^.]{0,60}?(?:tendered|requested|requests|submitted)|(?:pro[- ]?ration|pro[- ]rat[ae])\s+(?:factor|percentage|rate|basis of)[^.]{0,40}?\d[\d.]*\s*%|\d[\d.]*\s*%\s+of\s+(?:the\s+)?(?:total\s+)?(?:number\s+of\s+)?(?:shares|repurchase\s+requests|requests)[^.]{0,30}?(?:tendered|submitted|received|requested)"),
        ("table", r"(?i)(?:shares?|amount|number|percentage|%)\s+(?:of\s+)?(?:outstanding\s+)?(?:shares\s+)?(?:that\s+were\s+)?(?:tendered|requested|submitted)\b|tendered\s+shares\s+as\s+a|repurchase\s+requests\s*(?:\(|received|\$|\d)|(?:shares|amount)\s+tendered"),
        ("exceeded", r"(?i)oversubscribed\s+(?:and|such|,)|requests?\s+(?:received\s+)?[^.]{0,120}?exceeded|tendered[^.]{0,120}?exceeded|exceeded\s+the\s+(?:number|amount|repurchase)|was\s+oversubscribed|were\s+oversubscribed"))
BOILER = re.compile(r"(?i)\bif\b[^.]{0,120}$|\bmay\b[^.]{0,60}$|in the event[^.]{0,120}$|\bwhen\b[^.]{0,60}$|possible that[^.]{0,80}$")

if __name__ == "__main__":
    D = json.load(open(ROOT / "data" / "csr_list.json")); out = []; (RAW / "csr").mkdir(exist_ok=True); n = 0; fail = []
    for c in sorted(D, key=int):
        for filed, form, acc, doc, size in D[c]:
            p = RAW / "csr" / f"{acc}.txt.gz"; n += 1
            if not p.exists():
                try: b = get(f"https://www.sec.gov/Archives/edgar/data/{c}/{acc.replace('-', '')}/{doc}")
                except Exception as e: fail.append((acc, str(e))); continue
                q = p.with_suffix(".part"); q.write_bytes(gzip.compress(text(b).encode("utf-8"), 6)); q.replace(p)
            s = gzip.decompress(p.read_bytes()).decode("utf-8")
            for kind, rx in KIND:
                last = -10**9
                for m in re.finditer(rx, s):
                    a = s[max(0, m.start() - 200):m.start()]; near = s[m.start():m.end() + 500]
                    if m.start() - last < 900 or not re.search(r"(?i)repurchase|tender offer", s[max(0, m.start() - 600):m.end() + 600]): continue
                    if kind == "table" and len(re.findall(NUM, near)) < 8: continue
                    if kind != "table" and BOILER.search(a): continue
                    last = m.start(); out.append(dict(cik=c, filed=filed, form=form, accession=acc, kind=kind, passage=s[max(0, m.start() - 500):m.end() + 1100]))
            if n % 50 == 0: print(n, flush=True)
    with open(ROOT / "data" / "tender_passages.csv", "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, out[0].keys()); w.writeheader(); w.writerows(out)
    from collections import Counter
    print(n, "reports,", len(fail), "failed", fail[:3]); print("passages", Counter(o["kind"] for o in out)); print("funds", {k: len({o["cik"] for o in out if o["kind"] == k}) for k in ("fraction", "table", "exceeded")}, "any", len({o["cik"] for o in out}))
