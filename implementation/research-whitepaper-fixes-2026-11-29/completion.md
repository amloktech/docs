# Research and Whitepapers correction report

Implemented November 29, 2026 on `codex/research-whitepaper-corrections`.

The 35 review items now have documentation corrections or explicit calculation specifications across the Research and Whitepapers tabs. Formulas, result identities, tables, charts, and summary language are synchronized. All 44 navigation pages were checked. No simulation labels were added to public content.

The saved credit predictions support recalculation of the current scorecard, calibration, policy scenario, and fraud lifecycle. Those results were recalculated. Other trained-model scorecards retain their reported values with separate configuration identities and defined reference protocols. This work does not claim that those experiments were retrained or rerun, or that previously unreported case counts and confidence intervals were recovered. The distinction is particularly relevant to R14 and R25-R28: their mathematical and evaluation contracts are now defined, while retained aggregate results are not newly reproduced experiments.

## Corrections by review item

| Item | Implemented correction | Main locations |
| --- | --- | --- |
| R01 | Generate one credit result set from the saved prediction ledger. AUROC, KS, AP, trapezoidal PR area, Brier, both ECE estimators, and deciles agree. | WP02; credit guide and supplement; credit result JSON and generator; charts |
| R02 | Define unit exposure, default severity, ordering, tie handling, rounding, and loss denominator. Regenerate both approval-policy rows. | WP02; credit guide and supplement |
| R03 | Lock the lifecycle threshold at 0.5; use 482 pre-funding plus 210 additional post-funding detections, 254 false positives, and 692 unique captures. Explain retrospective scoring of funded assessments. | WP03; entity relationships guide; credit result generator |
| R04 | Separate the full architecture, historical ablations, current GAM-24 reference scorecard, and all-applicant configuration. The reference scorecard starts from 24 supplied health scores and has no interactions. | WP02/WP06; metric specification; research overview; summaries |
| R05 | Define unique signed settled operating cash effects, including refunds, chargebacks, recoveries, and reversals. Prevent double deductions in net processor settlements. | WP01; metric dictionaries; financial register |
| R06 | Subtract supported cash CapEx from operating cash flow. Exclude securities, deposits, loans advanced, and business acquisitions from this CapEx definition. | WP01; metric dictionaries |
| R07 | Bound supplier HHI over feasible allocations, including overlap across opaque channels and known suppliers. | WP03; supplier guide; mathematical methods |
| R08 | Haircut positive cash surplus while retaining zero or negative forecasts; increasing vulnerability cannot improve the forecast. | WP03; supplier guide; mathematical methods |
| R09 | Exclude the union of invoice amount slices once, then apply concentration rules. Define inventory carrying value, exclusions, unbooked impairment, and haircut order. | WP04; metric dictionaries |
| R10 | Cap each guarantee by its remaining contractual limit and allocated collectible support, with a shared support budget. | WP03; metric dictionaries |
| R11 | Deduct only supported invalid or duplicated slices actually included in revenue. Unrelated circular flows do not reduce revenue. | WP01; metric dictionaries |
| R12 | Count distinct authenticated claim submitters within the matching window; repeated submissions by one participant remain one. | WP09; consortium guide; mathematical methods |
| R13 | Make the augmented conditional expected loss depend on the fitted predictor. Specify cross-fitting, overlap, identification, and weight treatment. | WP07; document guide; mathematical methods |
| R14 | Define a fixed reference facility, independent 365-day endpoint, complete follow-up, retrospective feature cutoffs, and disjoint competing-cause labels. The 59,009-row all-applicant endpoint differs from the 40,508-row credit-only endpoint. | WP07; applicant protocol; datasets; cohort and lifecycle supplements |
| R15 | Register all 184 research formulas under `research-financial-v2`, including units, domain/window rules, and research-to-product differences. Freeze income due dates and pre-shock recovery baselines. | Calculation register; WP01-WP05; both metric dictionaries |
| R16 | Use existing payout category plus a matching predicate. Represent uncertain classification at group/macro level with a null leaf rather than inventing category keys. | WP01; taxonomy; financial register |
| R17 | Deduplicate identified debt-payment records before summing currency amounts; specify refinance, payoff, and schedule-version rules. | WP04; metric dictionaries |
| R18 | Integrate point-process intensity through the declared observation cutoff, including the silent tail after the last event. | WP02; mathematical methods |
| R19 | Define chronological return-path turnover with transaction capacities and no intermediate borrower visit. Reused principal can contribute turnover more than once. | WP03; entity guide; metric dictionaries; mathematical methods |
| R20 | Label overall forecasting error as case-weighted subgroup WAPE and recompute all five totals from 12,952 and 26,978 subgroup cases. | WP04; capacity guide; overview; benchmark comparisons; methods figures |
| R21 | Specify a complete institution-level Gaussian privacy mechanism and cumulative RDP accounting. Separate the privacy reference mechanism from the utility scorecards. | WP09; consortium guide; mathematical methods; robustness supplement |
| R22 | Describe the displayed recourse formulation as nonlinear constrained optimization; state the additional encoding and validation needed for a MILP. | WP10; adaptive guide; mathematical methods; overview |
| R23 | Name the positive-part objective expected positive capacity gain, define capacity-equivalent costs, and separate positive-event frequency from calibration. | WP10; adaptive guide; mathematical methods |
| R24 | Express economic capital in CAD and align income, costs, losses, balance schedules, and portfolio aggregation over the same horizon. | WP07; document guide; mathematical methods |
| R25 | Define investigation F1, claim rates, name-gap units, monitoring follow-up, workflow micro aggregation, uncertainty, and runtime boundaries. Use a neutral 72B comparator identity. | WP05/WP08; seven-protocol component; investigation/monitoring/agent summaries and figures |
| R26 | Define recovery/renewal estimands, fixed-denominator dimensionless Qini, conversion eligibility, funded converted-group default, and causal assumptions. Deduct action costs once. | WP08/WP10; causal protocol; adaptive guide; lifecycle supplement |
| R27 | Specify held-out attack partitions, paired stage comparisons, tied-score ROC interpolation at 1% FPR, and a separate fixed-threshold protocol. Retain stages 0, 1, 2, 3, and 5. | WP10; adaptive protocol and guide; charts |
| R28 | Define nested institution views, claim/borrower/ring units, cross-institution deduplication, and disjoint fitting/calibration/test roles. Distinguish the 5,000-case calibration budget from test size. | WP09; network/transfer protocol; consortium and transfer guides; robustness supplement; charts |
| R29 | Expand Welford prefix subtraction and initialization, payout/deposit allocation constraints, risk-oriented transforms, monotone interactions, and safe centering. | WP01/WP02/WP06; mathematical methods |
| R30 | Align settlement-delay allocation populations; define circular dispersion, shock episodes, minimum observations, and PSI smoothing. Missing data never becomes a zero-risk observation. | WP01/WP04/WP08; metric dictionaries; mathematical methods |
| R31 | Supply stable parent mappings for 327 leaves, 45 groups, and 14 macros; reconcile the separate 40 display labels. Preserve the 13,535 catalog total. | Hierarchy JSON; taxonomy; catalog guide; WP06 |
| R32 | Attribute gains to full pipelines, show the shared deterministic stale-feed test once, and use a feature-defined document proxy without vendor capability claims. | WP03/WP05; entity/monitoring guides; methods figures; lifecycle supplement; charts |
| R33 | Define cohort-scoped business memberships, assessment-event records, token accounting, and the 13,535 potential derived-slot denominator of recomputation. | Datasets; study cohorts; metric specification; WP02/WP08; charts |
| R34 | Normalize bias gaps to percentage points, costs to CAD, target/status language, and configured rule-check scope. Separate experimental latency targets from service commitments. | Guides, supplements, overview, and figures |
| R35 | Expand Through-the-Door correctly; use 15.4x recomputation speedup; synchronize exact portfolio inputs and CAD 1,868,000 total. | Overview; monitoring; WP10; extension figures |

## Current reference values

`gam24-reference-2026-11-29` uses 40,508 non-fraud assessments, including 2,558 defaults.

| Measure | Recalculated value |
| --- | ---: |
| AUROC | 0.876001765625 |
| KS | 0.589539402592 |
| Average precision | 0.410613251579 |
| Trapezoidal PR area | 0.410407504391 |
| Brier score | 0.046248159087 |
| Ten equal-count-bin ECE | 0.001815292066 |
| Ten equal-width-bin ECE | 0.002247559173 |
| Default counts by risk decile | 3, 13, 22, 42, 52, 104, 159, 287, 473, 1,403 |

Under `unit-exposure-predicted-lgd-v1`, the 70% target accepts 28,355 assessments, including 395 defaults. The count-default rate is 1.3931%; modeled loss is 0.4654%. The 4.5% modeled-loss limit is nonbinding: all 40,508 assessments have modeled loss of 2.4328%. These are the stated unit-exposure/severity calculations, not observed monetary-recovery results.

The immutable prediction-ledger SHA-256 remains `6ec2437b9ebbd1b3e8934560c9cf63f1059ab01ad42f96ffd932a4ffbeb18589`.

## Validation

All completed checks pass:

- Credit numerical checks: independent full-ledger ranking, decimal Brier/loss calculations, checkpoint replay, decile totals, policy prefixes, fraud unions, figure precision, feasible HHI allocations, sign-safe stress, point-process silence, and monotone lattice behavior.
- 20 financial tests covering counterexamples, domain boundaries, hierarchy membership, all 184 formula copies, and generator drift.
- 11 methods tests covering double robustness, submitter identity, privacy composition, ROC interpolation, micro aggregation, positive capacity gain, RAROC, Qini, PSI, and exact portfolio arithmetic.
- All 184 metrics synchronized across five whitepapers and two complete dictionaries.
- All 31 shared equation blocks and their required context synchronized.
- Twelve chart definitions and 248 plotted values validated; nine public charts embedded; 13 chart snapshots and 49 responsive reference tables synchronized.
- Seven evaluation protocols and 21 agent-visible snapshots across 13 pages synchronized, with snapshot self-tests.
- All 44 MDX pages, seven imported JSX snippets, and 276 math expressions parsed successfully.
- 1,076 static internal references, including 100 anchor links, checked with zero errors.
- `git diff --check` passes. No public API contract or generator changes.

The full Mintlify validation and strict build now pass with **zero errors and zero warnings**. The clean native ARM64 runtime uses Node 24.22.3 and pinned `mint@4.3.97`. No validation rules were disabled, no validator code was patched, and the build was not skipped. All 44 Research and Whitepaper compiled outputs exist. Every route returned HTTP 200 with its expected rendered heading and no server-rendering or KaTeX error markers. Mintlify's official link, anchor, and snippet checks also pass. The local preview was stopped after verification; no deployment or publication was performed.

The earlier startup limitation is resolved. The temporary WASM fallback was incompatible with its transitive runtime; a clean native installation in the permitted normal process context avoids it. The working package and lockfile are saved in `scripts/mintlify/`, with instructions in its README. No system signing settings or security controls were changed.

## Maintenance

The chart catalog now lives in the non-ignored `data/research-chart-catalog.json`, so its generators do not depend on the older ignored local catalog. Research calculation and hierarchy registers are also non-ignored. Original workbooks, model checkpoints, and prediction records were not edited. Existing unrelated product-brief and repository changes were left in place.

Use these commands after later research edits:

```sh
npm --prefix scripts/mintlify ci --include=optional --ignore-scripts
npm --prefix scripts/mintlify run validate
npm --prefix scripts/mintlify run links
python3 scripts/research/sync-credit-results.py --check
python3 scripts/research/test-credit-results.py
python3 scripts/research/sync-financial-definitions.py --check
python3 -m unittest discover -s scripts/research -p test_review_financial_definitions.py
python3 scripts/research/sync-reviewed-mathematics.py --check
python3 implementation/research-whitepaper-fixes-2026-11-29/methods-reference.py
python3 scripts/research/sync-reviewed-charts.py --check
python3 scripts/research/sync-lab-charts.py --check
python3 scripts/research/sync-lab-chart-tables.py --check
python3 scripts/research/sync-lab-reference-tables.py --check
node scripts/sync-research-evaluation-protocols.mjs --self-test
node scripts/sync-research-evaluation-protocols.mjs --check
python3 scripts/research/check-research-links.py
git diff --check
```

Credit regeneration reads the existing local immutable evidence tape and checkpoint. The generated credit JSON and public MDX remain usable without distributing those records. The Markdown/JSX/KaTeX parser check used temporary validation dependencies and did not change project dependencies.

Detailed implementation notes are in `credit.md`, `credit-qa.md`, `financial.md`, and `methods.md` in this directory. `validation.json`, `mintlify-validation.json`, `mintlify-rendered-pages.json`, and `mintlify-links.log` record the successful validation and rendered-route checks; `final-page-hashes.json` records all 44 final page hashes.
