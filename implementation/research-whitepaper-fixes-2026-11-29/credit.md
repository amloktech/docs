# Credit and network implementation

Implemented November 29, 2026. Covers R01-R04, R07-R08, R19, and the Whitepaper 02 portions of R18/R29. The original prediction ledger and checkpoint are unchanged. No API contract changes or simulation labels were introduced.

## Canonical result and generated pages

`scripts/research/sync-credit-results.py` reads the existing 41,250-row prediction ledger and fixed scorecard checkpoint. It writes `data/research-credit-results.json` and synchronizes marked metric, decile, policy, and fraud-lifecycle sections in the owned pages. `--check` compares without writing. It uses only Python's standard library.

The current credit result is explicitly identified as `gam24-reference-2026-11-29`, the GAM-24 reference scorecard. Its 24 supplied health inputs map through `5.5 - 0.11*S`, fixed non-negative weights, intercept -3.926229, and a sigmoid. The collinear six-knot functions have no interactions. Replaying this result is not attributed to upstream event extraction or transformer training. The separate FET-Dual architecture description and seven historical AUROC comparison rows remain available with distinct identities.

| Current credit measure | Recalculated value |
| --- | ---: |
| Non-fraud population | 40,508 |
| Twelve-month defaults | 2,558 |
| AUROC | 0.8760017656251127 |
| KS | 0.5895394025923991 |
| Average precision, step integration | 0.4106132515793451 |
| Precision-recall area, trapezoidal integration | 0.41040750439149115 |
| Brier | 0.04624815908660889 |
| Equal-count decile ECE | 0.0018152920657647307 |
| Ten equal-width bin ECE | 0.0022475591734965918 |
| Maximum checkpoint replay error | below 0.0000005 |

AUROC uses half credit for tied positive/negative pairs; KS uses complete tied-score groups. Decile assignment sorts by recorded probability, then assessment identifier. Decile populations are 4,051 for the first eight bins and 4,050 for the last two. The corrected defaults are `[3,13,22,42,52,104,159,287,473,1403]`. ECE definitions and rounding are explicit.

The approval calculation assigns each eligible record one exposure unit. Default loss equals recorded predicted LGD; a non-default has zero loss. It excludes discounting and additional costs. This is a precisely defined retrospective, outcome-based scenario, not a realized monetary-loss estimate or a threshold selected without outcome knowledge.

| Policy | Accepted | Defaults | Loss units | Loss / accepted exposure |
| --- | ---: | ---: | ---: | ---: |
| First `floor(0.70*N)` PD-ranked records | 28,355 | 395 | 131.9703 | 0.46542161876212355% |
| Largest prefix within 4.5% scenario loss | 40,508 | 2,558 | 985.4852 | 2.4328162338303545% |

The 4.5% constraint is nonbinding under this scenario. Historical baseline monetary-policy columns were removed from the current result because they do not share the defined scenario inputs. Historical AUROC comparisons remain; they are not represented as replayed baseline predictions.

The locked fraud threshold is 0.5 on the same 742 confirmed-fraud and 40,508 non-fraud records. It gives 482 pre-funding true positives, 254 false positives, 210 post-funding-only additions, and 692 unique detections (93.2615%). The published stage counts now use the union of event sets. The separate adaptive attack suite and historical network experiment retain distinct populations/configuration identities.

## Mathematical definitions

- **R07:** HHI uses feasible assignments of opaque channel shares to economic suppliers. It allows overlap with known suppliers and across channels. With known shares `a`, unresolved mass `u`, and `a_max=max(a)`, conservative bounds are `sum(a²)` and `sum(a²)+2*a_max*u+u²`. The lower value can be an infimum if arbitrarily many suppliers are allowed. Half known and half opaque can yield HHI 1.0. Missing or infeasible inputs do not yield a score.
- **R08:** Supplier stress is `min(q,0)+max(q,0)*exp(-lambda*SVVI_upper)`. Increased non-negative vulnerability cannot improve positive, zero, or negative cash flow. The rule retains existing deficits and does not estimate further losses within them. Replacement time is in months; missing values are not zero.
- **R19:** The circular-flow program measures chronological return-path turnover under transaction capacities. Eligible paths do not revisit the borrower internally. CAD 100 completing two sequential round trips can yield CAD 200 turnover, without asserting CAD 200 unique principal. The method does not prove misconduct or independently authorize a revenue adjustment.
- **R18:** The marked-point-process likelihood integrates all type intensities over a fixed, completely observed interval ending at the assessment cutoff. It includes the tail after the last event and event-free intervals. Missing feeds are not treated as observed silence. Constant intensity 0.1/day and ten additional observed silent days add one to negative log-likelihood.
- **R29:** Risk-oriented transforms specify direction, positive scale, training-frozen reference values, clipping, and disjoint windows. Main functions and both coordinates of interactions have explicit sufficient monotonicity constraints. Bilinear interpolation of coordinatewise monotone lattice knots preserves those directions. Scalar centering preserves derivatives. Dimensions are centered before fitting interactions; reparameterizing an existing model also requires shifting interaction coordinates/knots. Row/column-dependent centering cannot silently preserve a monotonicity claim.
- **R33 support:** Whitepaper 02 identifies the 1.425-billion value as a corpus-token budget with a processed encoder-position accounting definition. It does not equate tokens to canonical events or infer subword counts from the maximum field count. Tokenizer and pass accounting remain explicit requirements of that budget.

The income-interruption and guarantee-coverage formulas also match the shared financial replacements supplied by the metric owner. Historical `network-architecture-exp11` results remain labeled as their original experiment; the corrected mathematical definitions are not represented as newly executed benchmark results.

## Files and coordination

Owned pages updated:

- `whitepapers/02-financial-event-credit.mdx`
- `whitepapers/03-entity-network-risk.mdx`
- `research/credit-models.mdx`
- `research/entity-relationships.mdx`
- `research/supplier-networks.mdx`
- `research/resources/credit-results.mdx`
- `research/resources/graph-results.mdx`

`credit-handoff.json` contains the canonical chart replacement, exact result definitions/numbers, and formula blocks for the parent agent to propagate into shared charts, snippets, mathematics resources, audit pages, and index summaries. The metric owner received the exact revised circular-turnover expression for the specification/taxonomy/register. This agent did not edit those shared destinations.

## Validation

Both commands pass:

```sh
python3 scripts/research/test-credit-results.py
python3 scripts/research/sync-credit-results.py --check
```

Checks cover tie-aware AUROC against direct pair enumeration; counts and all deciles; checkpoint replay; independently selected policy cases and summed loss units; fraud union and overlap at two thresholds; exhaustive finite HHI allocations including known/opaque overlap; stress behavior for positive/zero/negative values; observed-silence likelihood; and monotone lattice interpolation after scalar centering. Source SHA-256 is recorded in the generated result. Page formula delimiters and HTML wrapper counts were checked separately; full-site rendering and shared propagation are coordinated by the parent agent.
