# Formal check of Theorem 2 (i)

`Newcomers.lean` states and proves part (i) of Theorem 2 of "When New Money Stops" in Lean 4 with Mathlib.

To check it (about 7 GB of downloads on the first run):

    lake exe cache get
    lake build

Success means: no errors, and the last lines list only the standard axioms `propext`, `Classical.choice`,
`Quot.sound`. The word `sorryAx` would mean that a step is missing.

| Lean | Paper |
|---|---|
| `Fund`, `Fund.Ok` | primitives; positive net excess return; cap above the floor |
| `Path` | equation (1) with the cap reduced by subscriptions `n t ≥ 0`, cash paid first |
| `Place` | a place in any line: fill rate at least the cap, `S` probability of still being in line, `V` money received so far |
| `Fund.Tstar`, `Fund.surv` | `T*` and `T(ω)` |
| `core`, `M_mono` | `M` never falls |
| `no_run_horizon` | staying in line until any later date beats today's price |
| `no_run` | `W > p` for a line that never ends |
| `buffer_iff` | `T(ω) > T*` is the same as a liquid share above `ω*` |
| `assumptions_hold` | the assumptions can be met together |

What is **not** covered:

- part (ii), Theorem 1 and the other results;
- the step from `W > p` to "nobody unshocked is in line" (a best-response argument, one line in the paper);
- subscriptions that are not right-differentiable in their effect: the Lean version allows jumps, but asks for right
  derivatives at every date. Random paths are covered path by path, not through a probability space;
- whether the model describes real funds.
