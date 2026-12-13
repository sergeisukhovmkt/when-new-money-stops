"""Downloads repurchase notices and extracts the offer size (percent of shares). Writes data/offers.csv with the sentence the number came from."""
import csv, html, re
from sec import ROOT, RAW, cached

PCT = r"(\d{1,3}(?:\.\d+)?)\s*(?:%|percent|per\s+cent)"
def text(b):
    s = b.decode("utf-8", "replace"); s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s); s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s).replace("\xa0", " "))

def offer(s):
    """Best candidate for the offer size and its sentence. A fund's legal range (5 to 25 percent) and the 2 percent overage are not the offer."""
    best = None
    for m in re.finditer(PCT, s):
        v = float(m.group(1)); a, b = s[max(0, m.start() - 220):m.start()].lower(), s[m.end():m.end() + 160].lower(); near = a[-110:]
        if not 1 <= v <= 100: continue
        z = 0
        if re.search(r"offer(ing)?\s+(to\s+)?(repurchase|purchase)|repurchase\s+offer\s+(amount|is)|offer\s+amount|will\s+repurchase|repurchase\s+up\s+to|up\s+to", near): z += 3
        if re.search(r"^\)?\s*(of|\()?.{0,40}(outstanding|shares|net\s+asset)", b): z += 2
        if re.search(r"additional|in\s+excess|exceed|fee|not\s+to\s+exceed|between|minimum|at\s+least|no\s+less|performance|withh|tax|early", near[-70:]): z -= 4
        if re.search(r"increas|extend|amount\s+plus|ability\s+to", a[-150:]): z -= 4
        if re.search(r"^\s*(and|to|-|–)\s*\d", b) or re.search(r"\d\s*(%|percent)?\s*(and|to|-|–)\s*$", near): z -= 4
        if best is None or z > best[0]: best = (z, v, s[max(0, m.start() - 160):m.end() + 100])
    return best

if __name__ == "__main__":
    N = list(csv.DictReader(open(ROOT / "data" / "notices.csv", encoding="utf-8"))); out, miss = [], 0
    for n, r in enumerate(N):
        try: s = text(cached(f"https://www.sec.gov/Archives/edgar/data/{r['cik']}/{r['accession'].replace('-', '')}/{r['doc']}", f"notices/{r['accession']}_{r['doc']}"))
        except Exception as e: print("failed", r["accession"], e, flush=True); miss += 1; continue
        b = offer(s)
        if b and "PIMCO" in r["name"]:      # one letter covers several funds: "up to 5%, in the case of PFLEX and EMFLX, and 10%, in the case of PMFLX and ..."
            m = re.search(r"up to 5%, in the case of (.{3,60}?), and 10%, in the case of (.{3,60}?)(?:,| of )", s)
            if m: b = (9, 10.0 if "Municipal" in r["name"] else 5.0, m.group(0))
        ok = b is not None and b[0] >= 2
        out.append(dict(cik=r["cik"], name=r["name"], form=r["form"], filed=r["filed"], period=r["period"], accession=r["accession"], doc=r["doc"], offer=b[1] if ok else "", score=b[0] if b else "", sentence=b[2] if b else s[:200]))
        if n % 200 == 0: print(n, "of", len(N), flush=True)
    with open(ROOT / "data" / "offers.csv", "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, out[0].keys()); w.writeheader(); w.writerows(out)
    print(len(out), "notices,", miss, "not downloaded,", sum(o["offer"] == "" for o in out), "without an offer size")
