"""The 100 percent rule as a policy: hold one full offer in cash at every window, rebuilding by sales."""
import json
from pathlib import Path
from discrete import *
ROOT = Path(__file__).resolve().parent.parent; RES, TAB = ROOT / "results", ROOT / "paper" / "tables"
out = []
for mu in (.0032, .004):
    for nm, K, D in CAPS[:2]:
        f = Fund(mu=mu, cap=K, window=D)
        out.append([mu, nm, phi_star(f), phi_star(f, K, "cash_first"), phi_star(f, K, "rebuild"), tipping(f), tipping(f, K, "cash_first"), tipping(f, K, "rebuild")]); print(out[-1], flush=True)
json.dump(out, open(RES / "rebuild.json", "w"))
(TAB / "rebuild.tex").write_text("\n".join(f"{m*100:.2f} & {n.replace('%', chr(92)+'%')} & {a:.2f} & {b:.2f} & {c:.2f} & {100*d:.1f} & {100*e:.1f} & {100*g:.1f}" + r" \\" for m, n, a, b, c, d, e, g in out))
