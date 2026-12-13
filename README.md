# When New Money Stops

**Subscriptions, Buffers and Runs in Interval Funds** · Sergei Sukhov · Market Microstructure Research Lab · 2026

[Paper (PDF)](paper/main.pdf) · [Reproduce](#reproduce) · [Cite](#cite)

---

Interval funds promise to buy back 5% or more of their shares every quarter, but they hold loans and property that
are slow to sell. The SEC now proposes to drop the rule that such a fund must hold liquid assets worth the whole
offer. In the proposal, new investor money is the first source of liquidity.

**We show that new money is what pays for repurchases today, and that a fund cannot count on it in a run.**

<p align="center"><img src="docs/figure1.png" width="760" alt="Exit price under cash-first payment, and the run-proof buffer by cap"></p>
<p align="center"><sub>Left: the exit price while requests exceed a 5% cap. It rises while the fund pays from cash, then falls once the fund must sell.<br>Right: the buffer that rules out a run, by cap and by how much marks overstate value (δ).</sub></p>

## Findings

| | |
|---|---|
| **New money pays** | At the cap, subscriptions cover **55%** of repurchases at the median fund (**83%** in dollars). Cash buffers cover **2%**. |
| **It shrinks when needed** | The more a fund repurchases, the less new money comes in. |
| **Without it, cash runs out fast** | With no subscriptions, the median fund's cash lasts **0.9 quarters**. **38 of 151** funds, with 54% of assets, run out of assets with a market price within a year. |
| **No guarantee** | A newcomer who understands the fund does not buy into a run. The safe buffer is therefore the one computed **with zero new money** (Theorem 2). |
| **Who is exposed** | At secondary-market discounts, **all 8** real estate funds and **32 of 92** credit funds have a cap that their returns cannot support. |

## Reproduce

```bash
pip install -r requirements.txt
python run_all.py
```

One command reruns the tests, the theory checks, every empirical step, and every table, figure and number in the
paper. It takes about 25 minutes and reproduces the committed outputs byte for byte. No number in the paper is typed
by hand: each one is a macro generated in `paper/tables/`.

## What's inside

```
paper/            the paper (main.tex, main.pdf) with generated tables and figures
src/              all code
data/             tables derived from public SEC filings
results/          one JSON file per analysis step
lean/             formal proof of the key inequality (Lean 4 + Mathlib)
preregistration/  rules written down before the numbers were computed
claims.csv        every claim in the paper, with its status and evidence
```

## More detail

<details>
<summary><b>Which script makes which table</b></summary>

| Paper | Script |
|---|---|
| Table 1: interval funds | `funds.py` |
| Table 2: sources of cash at the cap | `reality.py`, `cashflows.py` |
| Table 3, Section 3: subscriptions at the cap | `reality.py`, `flowpanel.py`, `autoflow.py` |
| Table 4: runway without new money | `runway.py` |
| Sections 5–6: model and calibration | `model.py`, `inflow.py`, `ahead.py` |
| Table 5: buffer with steady subscriptions | `reality_model.py` |
| Table 6: marks of the same loan | `marks.py`, `mark_paths.py`, `marks_stats.py` |
| Tables 7–8: break-even discounts | `discount.py` |
| Table 9: requests after a full offer | `requests_check.py`, `requests_panel.py`, `next_offer.py` |
| Tables 10–11, Figure 1 | `model.py`, `discrete.py` |
| Appendix C | `funds.py`, `funds_robust.py` |

All scripts are in `src/`. `experiments.py` turns their results into the paper's tables and figures.
</details>

<details>
<summary><b>How the theory is checked</b></summary>

- **Unit tests.** The closed forms are tested against their defining conditions (`test_theory.py`).
- **Raw integration.** The fund's balance sheet is integrated directly, without the closed forms (`check_ct.py`, `check_review.py`).
- **Brute force.** Random request paths are tested against Theorem 1 (`check_any_run.py`). For Theorem 2, 12,000 random subscription paths in 200 funds give no counterexample (`check_newcomers.py`).
- **Discrete solver.** Separate code with real repurchase windows converges to the closed form (`discrete.py`).
- **Computer algebra.** Every identity in the proof of Theorem 2(i) is checked (`check_proof.py`).
- **Lean 4.** The inequality behind Theorem 2(i) is proved formally. To run the proof: `cd lean && lake exe cache get && lake build`. Details are in [`lean/README.md`](lean/README.md).
</details>

<details>
<summary><b>Data</b></summary>

All fund data are public SEC EDGAR filings: 186 funds, 1,575 repurchase notices and 1,756 portfolio reports
(Form N-PORT), October 2023 to December 2026. Shareholder reports (Forms N-CSR and N-CSRS) give cash flows and
tendered amounts. Treasury bill yields come from the US Treasury. The three loan sales of 2026 come from the
sellers' own releases, with links in `data/loan_sales.csv`.

| File | Rows | Content |
|---|---:|---|
| `funds.csv`, `notices.csv`, `offers.csv` | 186 / 1,575 / 1,575 | funds, repurchase notices, offer sizes |
| `nport.csv` | 1,756 | one row per portfolio report |
| `fund_results.csv` | 154 | cross-section of funds |
| `limit_quarters.csv` | 366 | fund-quarters at the cap |
| `runway.csv` | 151 | runway per fund |
| `cashflows.csv` | 193 | cash flow statements |
| `marks_pairs.csv`, `mark_paths.csv` | 4,781 / 1,113 | marks of the same loan; marks before default |
| `requests.csv`, `request_pairs.csv` | 268 / 131 | tendered amounts; consecutive full offers |
| `loan_sales.csv`, `bills.csv`, `csr_list.json` | | loan sales, T-bill yields, list of shareholder reports |

A language model transcribed `requests.csv` from fund reports. A program then checked every number against its
source (Section 8 of the paper).
</details>

<details>
<summary><b>Rebuilding the data from EDGAR</b></summary>

The raw downloads, about 1.1 GB, are not in the repository. The SEC asks automated clients to declare a contact:

```bash
export SEC_CONTACT="Your Name you@example.org"
cd src
python universe.py && python notices.py && python nport.py
python holdings.py && python marks.py && python mark_paths.py
python tenders.py
```

Without these files, `run_all.py` skips the two steps that read shareholder reports, `cashflows.py` and
`requests_check.py`, and uses their saved outputs.
</details>

<details>
<summary><b>Pre-registration</b></summary>

For the main analyses, the rules and the results that would count against us were written down before the numbers
were computed. The paper says which checks were added later. The original notes are in
[`preregistration/`](preregistration/), in Russian, the working language of the project.
</details>

<details>
<summary><b>Software</b></summary>

Tested with Python 3.10, NumPy 2.2, pandas 2.3, SciPy 1.15, Matplotlib 3.10 and SymPy 1.14. The formal proof uses
Lean 4 v4.36.0 with Mathlib. The PDF is built with TeX Live and `latexmk`.
</details>

## Cite

```bibtex
@techreport{sukhov2026newmoney,
  author      = {Sukhov, Sergei},
  title       = {When New Money Stops: Subscriptions, Buffers and Runs in Interval Funds},
  institution = {Market Microstructure Research Lab},
  type        = {Working paper},
  year        = {2026}
}
```

---

<sub>Code: MIT. Paper and data: CC BY 4.0. The author used Claude (Anthropic) extensively for proofs, data processing,
code and drafting, directed the research and is responsible for the paper.</sub>
