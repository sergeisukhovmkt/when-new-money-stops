<h1 align="center">When New Money Stops</h1>

<p align="center"><b>Subscriptions, Buffers and Runs in Interval Funds</b></p>

<p align="center">
Sergei Sukhov · <a href="https://mmrls.com">Market Microstructure Research Lab</a><br>
<sub>Working paper, December 2026</sub>
</p>

<p align="center">
<a href="https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7825319"><img src="https://img.shields.io/badge/SSRN-7825319-1f3a5f" alt="SSRN 7825319"></a>
<a href="https://doi.org/10.2139/ssrn.7825319"><img src="https://img.shields.io/badge/DOI-10.2139%2Fssrn.7825319-1f3a5f" alt="DOI 10.2139/ssrn.7825319"></a>
<a href="requirements.txt"><img src="https://img.shields.io/badge/Python-3.10-5b7f4f" alt="Python 3.10"></a>
<a href="lean/README.md"><img src="https://img.shields.io/badge/Lean_4-Theorem_2(i)-5b7f4f" alt="Lean 4 proof of Theorem 2(i)"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/code-MIT-8a6d3b" alt="Code: MIT"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/paper_%26_data-CC_BY_4.0-8a6d3b" alt="Paper and data: CC BY 4.0"></a>
</p>

<p align="center">
<a href="paper/main.pdf"><b>Paper (PDF)</b></a> ·
<a href="#findings">Findings</a> ·
<a href="#the-model-in-brief">Model</a> ·
<a href="#reproducing-the-paper">Reproduce</a> ·
<a href="#data">Data</a> ·
<a href="#verification">Verification</a> ·
<a href="#citation">Citation</a>
</p>

---

This repository contains the paper, the code, the data and the formal proof.

Interval funds promise to repurchase at least 5% of their shares at every offer, usually once a quarter, while holding
loans, property and private companies that are slow to sell. In the autumn of 2026 the SEC proposed to replace the rule
that such a fund must hold liquid assets worth the whole offer. The first source of liquidity that the proposal lists
is new investor money.

**The paper shows that new money is what pays for repurchases today, and that a fund cannot count on it in a run.**

<p align="center"><img src="docs/figure1.png" width="820" alt="Left: exit price under cash-first payment for four buffers. Right: run-proof buffer against the repurchase cap for four levels of mark overstatement."></p>

<p align="center"><sub><b>Figure 1.</b> Left: exit price while requests exceed a 5% quarterly cap and the fund pays from cash first. Right: the buffer that rules out a run, by cap and by how much marks overstate value (δ).</sub></p>

## Findings

| Question | Result |
|:---|:---|
| **What pays for repurchases?** | In quarters when repurchases reach the cap, subscriptions cover **55%** of them at the median and **83%** in dollars. Cash buffers cover **2%**. |
| **Is that source stable?** | Subscriptions fall as repurchases rise. Reaching the cap itself adds nothing measurable. |
| **What if it stops?** | With no subscriptions and every offer filled, the median fund's cash lasts **0.9 quarters**. **38 of 151** funds, with 54% of net assets, run out of assets with a market-based price within four quarters. |
| **Can it replace a buffer?** | No. A newcomer who understands the fund does not buy into a run, so the buffer that guarantees safety is the one computed with **zero subscriptions** (Theorem 2). |
| **Which funds are exposed?** | At secondary-market prices, **all 8** real estate funds and **32 of 92** credit funds. For 6 and 16 of them the reason is a measured excess return that is not positive. |

For 85 of 140 funds, returns are too noisy to tell on which side they lie, and exposed funds do not reach their caps
measurably more often than others. Section 10 of the paper lists the limitations.

## The model in brief

A fund fills at most a share $\kappa$ of its shares per quarter. Its illiquid assets earn an excess return $\mu$, a
fraction $m$ repays at par each quarter, sales cost a haircut $h$, and marks overstate value by $\delta$. A run can
sustain itself only if the cap exceeds the floor

```math
\kappa_1=\frac{\mu+\beta m}{\eta},\qquad \beta=\frac{h}{1-h},\qquad \eta=(1+\beta)(1+\delta)-1 .
```

Above the floor, a fund that pays leavers from cash first is run-proof if its liquid share exceeds $\omega^{\ast}$, the
share that lasts $T^{\ast}$ quarters of full offers:

```math
T^{\ast}=\frac{1}{\theta}\ln\left(1+\frac{\theta s}{\hat\mu(\kappa+s)}\right),\qquad
\frac{\omega^{\ast}}{1-\omega^{\ast}}=\frac{k}{b}\left(e^{bT^{\ast}}-1\right),
```

with $m'=m/(1+\delta)$, $\hat\mu=\mu-\delta m'$, $\theta=m'-\hat\mu$, $s=\eta(\kappa-\kappa_1)$, $k=\kappa-m'$ and
$b=k+\hat\mu$.

**Baseline.** With a 5% quarterly cap, $\mu$ = 0.32%, $m$ = 1.5%, $h$ = 8% and $\delta$ = 3%, a fund needs a buffer of
**29.6% of net assets**, enough for 9.8 quarters. A buffer worth one 5% offer lasts 1.4 quarters.

The closed forms are in [`src/model.py`](src/model.py).

## Reproducing the paper

```bash
git clone https://github.com/sergeisukhovmkt/when-new-money-stops.git
cd when-new-money-stops
pip install -r requirements.txt
python run_all.py
```

One command reruns the tests, the theory checks, the empirical steps, and every table, figure and number in the paper.
It takes about 25 minutes and reproduces the committed outputs byte for byte. No number in the paper is typed by hand:
each one is a macro generated in `paper/tables/`. The PDF is rebuilt if `latexmk` is installed.

Tested with Python 3.10, NumPy 2.2, pandas 2.3, SciPy 1.15, Matplotlib 3.10 and SymPy 1.14. The formal proof uses
Lean 4 v4.36.0 with Mathlib. The PDF is built with TeX Live and `latexmk`.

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

## Repository layout

```
paper/             the paper (main.tex, main.pdf) with generated tables and figures
src/               all code
data/              tables derived from public SEC filings
results/           one JSON file per analysis step
lean/              formal proof of the key inequality (Lean 4 + Mathlib)
preregistration/   rules written down before the numbers were computed
claims.csv         every claim in the paper, with its status and evidence
run_all.py         reruns the whole study
```

## Data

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

## Verification

- **Unit tests.** The closed forms are tested against their defining conditions (`test_theory.py`).
- **Raw integration.** The fund's balance sheet is integrated directly, without the closed forms (`check_ct.py`, `check_review.py`).
- **Brute force.** Random request paths are tested against Theorem 1 (`check_any_run.py`). For Theorem 2, 12,000 random subscription paths in 200 funds give no counterexample (`check_newcomers.py`).
- **Discrete solver.** Separate code with real repurchase windows converges to the closed form (`discrete.py`).
- **Computer algebra.** Every identity in the proof of Theorem 2(i) is checked (`check_proof.py`).
- **Lean 4.** The inequality behind Theorem 2(i) is proved formally. To run the proof: `cd lean && lake exe cache get && lake build`. Details are in [`lean/README.md`](lean/README.md).

**Pre-registration.** For the main analyses, the rules and the results that would count against the paper were written
down before the numbers were computed. The paper says which checks were added later. The original notes are in
[`preregistration/`](preregistration/), in Russian, the working language of the project.

## Citation

```bibtex
@techreport{sukhov2026newmoney,
  author      = {Sukhov, Sergei},
  title       = {When New Money Stops: Subscriptions, Buffers and Runs in Interval Funds},
  institution = {Market Microstructure Research Lab},
  type        = {Working paper},
  year        = {2026},
  month       = dec,
  doi         = {10.2139/ssrn.7825319},
  url         = {https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7825319}
}
```

The model builds on Sukhov, S. (2026), *Speed Limits for Liquidity: Queues, Gates, and Runs in Semi-Liquid Funds*,
[SSRN 7518480](https://doi.org/10.2139/ssrn.7518480).

## License and contact

Code is released under the MIT License. The paper, the generated tables and figures, and the derived data are released
under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [`LICENSE`](LICENSE).

Questions and corrections: [research@mmrls.com](mailto:research@mmrls.com).

<sub>The author used Claude (Anthropic) extensively for proofs, data processing, code and drafting, directed the research
and is responsible for the paper.</sub>
