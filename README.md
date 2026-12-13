# When New Money Stops: Subscriptions, Buffers and Runs in Interval Funds

Replication package for the paper by **Sergei Sukhov** (Market Microstructure Research Lab), working draft, December 2026.

**Paper:** [`paper/main.pdf`](paper/main.pdf) · **Source:** [`paper/main.tex`](paper/main.tex) · **Reproduce:** `python run_all.py`

---

## The question

Interval funds promise to repurchase part of their shares every quarter while holding loans, property and private
companies that are slow to sell. In October 2026 the SEC proposed to replace the Rule 23c-3 requirement to hold liquid
assets worth the whole offer with a principles-based standard. The first source of liquidity that the proposing
release lists is investor inflows. The paper asks what pays for repurchases today, and what is left when new money
stops.

## Main results

| | Finding | Where |
|---|---|---|
| 1 | **New money pays most.** In quarters at the cap, subscriptions cover 55% of repurchases at the median fund and 83% in dollars. Cash buffers cover 2%. | Section 2, Table 2 |
| 2 | **New money shrinks as repurchases grow.** Subscriptions fall with the volume of repurchases. Reaching the cap adds no measurable effect of its own. | Section 3, Table 3 |
| 3 | **Without it, funds differ widely.** With no subscriptions and full offers, the median fund's cash lasts 0.9 quarters. 38 of 151 funds, with 54% of net assets, run out of assets with a market-based price within four quarters. | Section 4, Table 4 |
| 4 | **New money gives no guarantee.** Under cash-first payment, the buffer that rules out runs for every path of subscriptions is the buffer computed with no subscriptions. The reason: a newcomer who understands the fund does not buy into a run. | Theorem 2 |
| 5 | **Exposure depends on the discount at which a fund can sell.** A manager's own (Level 3) mark exceeds a quote for the same loan by 0.35% on average and by 1.8% for troubled loans (815 pairs). At secondary-market prices, all 8 real estate funds and 32 of 92 credit funds lie on the exposed side. Among credit funds the count rises from 19 at a 2% discount to 58 at 20%. | Section 7, Tables 6–8 |

The model behind result 4 has two parts. Lemma 2 and Theorem 1 give a closed-form run-proof buffer for a fund with a
cap on repurchases and pro rata fills. Theorem 2 adds subscriptions. At the baseline calibration and a 5% quarterly
cap, the run-proof buffer is 29.6% of net assets. A buffer equal to one 5% offer lasts 1.4 quarters, while the
run-proof buffer must last 9.8.

## Reproducing the paper

Requirements:

- Python 3.10 or later;
- the packages in [`requirements.txt`](requirements.txt);
- optionally `latexmk` with a TeX distribution, to rebuild the PDF.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run_all.py
```

`run_all.py` runs, in order:

1. the unit tests of the theory and the data (`src/test_theory.py`, `src/test_data.py`);
2. the numerical checks of the theorems;
3. every empirical step, from the saved tables in `data/`;
4. `src/experiments.py`, which writes every number, table and figure of the paper to `paper/tables/` and `paper/figures/`;
5. the symbolic check of Theorem 2 (`src/check_proof.py`, needs `sympy`);
6. the LaTeX build.

A full run takes about 25 minutes on a laptop, most of it in the numerical checks of the theorems.

The text of the paper uses no number typed by hand: each number is a LaTeX macro defined in `paper/tables/*.tex`.
A clean run reproduces the files in `results/`, `paper/tables/` and `paper/figures/` byte for byte.

The pipeline does not download anything. Two steps read the shareholder reports in `data/raw/csr/`, which this repository
does not contain: `cashflows.py` and `requests_check.py`. Without those reports `run_all.py` skips the two steps and
uses their saved outputs, `data/cashflows.csv` and `results/requests_check.json`.

## Repository layout

```
.
├── run_all.py            one command: tests, checks, results, tables, figures, PDF
├── claims.csv            every claim of the paper with its status and the file that supports it
├── requirements.txt
├── paper/
│   ├── main.tex          the paper
│   ├── main.pdf
│   ├── tables/           generated: LaTeX tables and number macros
│   └── figures/          generated: figures
├── src/                  all code (see below)
├── data/                 derived tables from public filings (see below)
├── results/              generated: one JSON file per analysis step
├── lean/                 formal proof of the inequality behind Theorem 2(i), Lean 4 + Mathlib
└── preregistration/      the rules and expected findings, written down before the numbers were computed
```

## From the paper to the code

| Paper | Script | Output |
|---|---|---|
| Table 1: interval funds | `src/funds.py` | `results/funds.json`, `data/fund_results.csv`, `data/limit_quarters.csv` |
| Table 2: sources of cash at the cap; cash flow statements | `src/reality.py`, `src/cashflows.py` | `results/reality.json`, `data/cashflows.csv` |
| Table 3 and Section 3: subscriptions at the cap | `src/reality.py`, `src/flowpanel.py`, `src/autoflow.py` | `results/reality.json`, `results/flowpanel.json`, `results/autoflow.json` |
| Table 4: runway without subscriptions | `src/runway.py` | `results/runway.json`, `data/runway.csv` |
| Sections 5–6: the model, calibration, selling ahead | `src/model.py`, `src/inflow.py`, `src/ahead.py` | `results/sell_ahead.json`, `results/newcomers.json` |
| Table 5: buffer with subscriptions that continue regardless | `src/reality_model.py` | `results/reality.json` |
| Table 6: marks of the same loan by different managers | `src/marks.py`, `src/mark_paths.py`, `src/marks_stats.py` | `results/marks.json`, `data/marks_pairs.csv`, `data/mark_paths.csv` |
| Tables 7–8: break-even discounts and exposure | `src/discount.py` | `results/discount.json`, `results/discount_funds.json` |
| Table 9 and Section 8: requests after an oversubscribed offer | `src/requests_check.py`, `src/requests_panel.py`, `src/next_offer.py` | `results/requests_check.json`, `results/requests_panel.json`, `results/next_offer.json` |
| Table 10, Figure 1: closed forms | `src/model.py` via `src/experiments.py` | `paper/tables/buffer.tex`, `paper/figures/paths_frontier.pdf` |
| Table 11: discrete repurchase windows | `src/discrete.py` | `results/discrete_buffer.json` |
| Appendix C: how funds use their buffers | `src/funds.py`, `src/funds_robust.py` | `results/funds.json`, `results/funds_robust.json` |

`src/experiments.py` reads the results and writes every table, figure and number macro.

## Verification of the theory

The theory is checked in four independent ways. Every check except Lean runs inside `run_all.py`.

| Check | What it covers | File |
|---|---|---|
| Unit tests | closed forms against indifference conditions and against the companion paper's floor | `src/test_theory.py` |
| Raw integration | the fund's balance sheet integrated directly, without the per-share algebra, against the closed forms; random spending policies never beat cash first | `src/check_ct.py`, `src/check_review.py` |
| Brute-force runs | random queue paths and partial or mixed requests (Theorem 1); 12,000 random subscription paths in 200 random funds, with no counterexample (Theorem 2(i)) | `src/check_any_run.py`, `src/check_newcomers.py` |
| Discrete solver | separate code with discrete repurchase windows, which converges to the closed form | `src/discrete.py` |
| Computer algebra | every identity in the proof of Theorem 2(i) | `src/check_proof.py` |
| Formal proof | the inequality W > p behind Theorem 2(i), in Lean 4 with Mathlib | `lean/Newcomers.lean` |

To check the formal proof (the first run downloads about 7 GB):

```bash
cd lean
lake exe cache get
lake build
```

A successful build lists only the standard axioms `propext`, `Classical.choice` and `Quot.sound`.
[`lean/README.md`](lean/README.md) maps each Lean statement to the paper and states what the formal proof covers.

## Data

All fund data come from public filings on SEC EDGAR:

| Form | What it gives | Period |
|---|---|---|
| N-23c-3 | repurchase notices: offer size and dates | Jan 2024 – Dec 10, 2026 |
| N-PORT | portfolio, fair-value levels, cash, borrowing, monthly flows and returns | Oct 2023 onwards |
| N-CSR, N-CSRS | cash flow statements; numbers of shares tendered | latest reports |

The sample has 186 filers, 1,575 repurchase notices and 1,756 N-PORT reports. Treasury bill yields come from the
US Treasury. The three sales of loan blocks in 2026 come from the sellers' own releases, linked in
`data/loan_sales.csv`. The secondary-market prices in Section 7 are quoted in the paper from Jefferies (2026); the
repository holds no Jefferies data.

### Files in `data/`

| File | Rows | Content | Built by |
|---|---:|---|---|
| `funds.csv` | 186 | filers of repurchase notices | `universe.py` |
| `notices.csv` | 1,575 | repurchase notices | `universe.py` |
| `offers.csv` | 1,575 | offer size per notice, with the sentence it was read from | `notices.py` |
| `nport_list.csv` | 1,756 | N-PORT reports of these filers | `universe.py` |
| `nport.csv` | 1,756 | one row per N-PORT report: balance sheet, fair-value levels, flows, returns | `nport.py` |
| `fund_results.csv` | 154 | cross-section of funds, latest report since June 2026 | `funds.py` |
| `limit_quarters.csv` | 366 | fund-quarters at the cap, with the sources of cash | `funds.py` |
| `runway.csv` | 151 | runway without subscriptions, per fund | `runway.py` |
| `cashflows.csv` | 193 | cash flow statements matched to N-PORT flows | `cashflows.py` |
| `marks_pairs.csv` | 4,781 | pairs of marks of the same loan at the same date | `marks.py` |
| `mark_paths.csv` | 1,113 | Level 3 marks before and at a default flag | `mark_paths.py` |
| `requests.csv` | 268 | tendered amounts transcribed from shareholder reports | transcribed, then checked by `requests_check.py` |
| `request_pairs.csv` | 131 | consecutive oversubscribed offers | `requests_panel.py` |
| `loan_sales.csv` | 3 | sales of loan blocks by BDCs in 2026, with sources | hand-collected |
| `bills.csv` | 47 | 13-week Treasury bill yield by month | `funds.py` |
| `csr_list.json` | 83 funds | index of the N-CSR and N-CSRS reports read for Sections 2 and 8 | EDGAR submissions |

`requests.csv` was transcribed by a language model from the reports of 29 funds. A program then checked every number
against the text of its report, every offer size against the repurchase notices and, where possible, every purchase
against N-PORT redemptions (Section 8 of the paper).

### Rebuilding the data from EDGAR

The raw downloads, about 1.1 GB, are not part of the repository. To rebuild them, set a declared contact for the SEC
archive, as the SEC's fair-access policy requires. Then run the builders from `src/`:

```bash
export SEC_CONTACT="Your Name your.address@example.org"     # never stored in the code
python universe.py      # filers, notices and N-PORT lists
python notices.py       # offer sizes
python nport.py         # one row per N-PORT report
python holdings.py      # all debt positions (data/raw/holdings.csv.gz)
python marks.py         # pairs of marks
python mark_paths.py    # marks before default flags
python tenders.py       # downloads the shareholder reports listed in data/csr_list.json
```

Then run `python run_all.py`; with the raw files in place it also runs `cashflows.py` and `requests_check.py`.

## Pre-registration

The rules, sample definitions and the findings that would count against each hypothesis were written down before the
corresponding numbers were computed. The paper says which checks were added afterwards. The original notes are in
[`preregistration/`](preregistration/), unedited. Their working language is Russian.

## Claims ledger

[`claims.csv`](claims.csv) lists every substantive claim of the paper. For each claim it gives a status (proved,
confirmed numerically, measured, computed, or hypothesis), its caveats and the code or result file that supports it.

## Software

Tested with Python 3.10.11, NumPy 2.2.6, pandas 2.3.3, SciPy 1.15.3, Matplotlib 3.10.9 and SymPy 1.14.0. The formal
proof uses Lean 4 v4.36.0 with Mathlib v4.36.0 (`lean/lean-toolchain`, `lean/lakefile.toml`). The PDF was built with
TeX Live (TinyTeX) and `latexmk`.

## Citation

```bibtex
@techreport{sukhov2026newmoney,
  author      = {Sukhov, Sergei},
  title       = {When New Money Stops: Subscriptions, Buffers and Runs in Interval Funds},
  institution = {Market Microstructure Research Lab},
  type        = {Working paper},
  year        = {2026},
  month       = dec
}
```

Machine-readable metadata: [`CITATION.cff`](CITATION.cff).

## Use of AI tools

The author used Claude (Opus 5.5 and Sonnet 5.5, Anthropic) extensively in this work, including for proofs, data
processing, code and drafting. The author directed the research and takes full responsibility for the paper.

## License

- Code: MIT License (see [`LICENSE`](LICENSE)).
- Paper, tables, figures and derived data: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- The underlying SEC filings are public records.
