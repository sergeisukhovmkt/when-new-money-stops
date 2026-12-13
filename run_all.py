"""Reproduces the study: tests, all results, tables and figures, then the PDF (needs latexmk on PATH)."""
import importlib.util, shutil, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parent
RAW_ONLY = ("cashflows.py", "requests_check.py")   # read the downloaded shareholder reports; their outputs are saved in data/ and results/
def run(*a, cwd): print(">", *a, flush=True); subprocess.run(a, cwd=cwd, check=True)
run(sys.executable, "-m", "unittest", "test_theory", "test_data", cwd=R / "src")
for f in ("check_ct.py", "check_any_run.py", "check_review.py", "discrete.py", "inflow.py", "check_ahead.py", "ahead.py", "funds.py", "funds_robust.py", "cashflows.py", "requests_check.py", "requests_panel.py", "next_offer.py", "reality.py", "reality_model.py", "runway.py", "flowpanel.py", "check_newcomers.py", "marks_stats.py", "autoflow.py", "discount.py", "experiments.py"):
    if f in RAW_ONLY and not (R / "data" / "raw" / "csr").is_dir(): print(f"> {f} skipped: needs data/raw (see README); saved output used"); continue
    run(sys.executable, f, cwd=R / "src")
if importlib.util.find_spec("sympy"): run(sys.executable, "check_proof.py", cwd=R / "src")
else: print("sympy not installed: symbolic check of Theorem 2 skipped")
tex = shutil.which("latexmk")
run(tex, "-g", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "main.tex", cwd=R / "paper") if tex else print("latexmk not found: PDF skipped")
