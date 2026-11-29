# Focused final credit and network QA

Reviewed the working Research/Whitepapers MDX, shared chart catalog, and relevant figure snippets while the parent agent completed chart and mathematics synchronization. This is a coordination checkpoint, not a claim that pending shared changes were already published.

## Numerical checks passed

- Full ledger AUROC and KS independently recomputed using positive/negative score arrays and binary searches, separate from the canonical generator's grouped-rank implementation.
- Brier independently recomputed with decimal arithmetic; all 41,250 assessment IDs are unique.
- Credit deciles, policy counts, decimal severity totals of 131.9703 and 985.4852, checkpoint replay, and both ECE estimators remain consistent with the canonical result.
- All ledger probability/LGD values lie in `[0,1]`; all 24 health inputs lie in `[0,100]`; weights are non-negative and sum to one.
- Lifecycle at threshold 0.5 remains 482 pre-funding detections plus 210 post-only detections, with zero overlap, 692 unique detections, and 254 non-fraud flags. The alternate threshold test retains its 201-case overlap and 741-case union.
- Both published Whitepaper 03 fixed-recall figure arrays were parsed directly. Every printed precision agrees with 482 TP and its corresponding FP count under decimal half-up rounding. The 318-FP row is exactly 60.25%, correctly displayed as 60.3% under that convention.
- HHI bounds handle opaque-known and opaque-opaque overlap, including the 50%/50% example reaching 1.0. Empty known-supplier support gives conservative `[0,1]` when all spending is opaque; tighter finite-support optimization is explicitly separate.
- Supplier stress is non-improving for positive, zero, and negative forecasts as non-negative vulnerability rises. The deficit remains unchanged, with that limitation stated.
- Circular turnover allows sequential reuse of principal while enforcing per-transaction path capacity. The unique-principal distinction and independent basis for revenue adjustments are explicit.

The additional independent ranking, decimal, uniqueness, and actual published-figure invariants were added to `scripts/research/test-credit-results.py`. The test passes.

## Remaining shared follow-ups reported to parent

1. `research/datasets.mdx:28` still named CRA-Dual for the current 0.876 result at this checkpoint. `research/reproducibility.mdx:52` also used CRA-Dual as its worked configuration example without the architecture/reference distinction.
2. `research/resources/research-overview.mdx:20` put FET-Dual + Hawkes + GAM-24 beside the current reference-scorecard metric. Clarify which architecture and result are separate, as in Whitepaper 02.
3. `research/resources/metric-specifications.mdx` had called its historical component-removal table the reference configuration. The metric owner corrected this during QA to `architecture-ablation-v1`, distinguishing current reference metrics and the historical unspecified ECE estimator. This follow-up is resolved in the inspected working file.
4. Whitepaper 06's centering paragraph needs the same reparameterization caveat as Whitepaper 02: centering main functions changes interaction arguments unless centered dimensions precede the interaction fit or interaction coordinates/knots are shifted consistently. Parent/metric owner notified.
5. Generated `snippets/research-lab-charts.jsx` and the benchmark Markdown fallback still contained the old four-metric credit chart while the source JSON had already switched to the seven historical AUROC rows plus current reference row. This is part of the parent's pending generator synchronization.
6. The unused `audit-calibration` and `audit-policy` chart definitions still carried record-provenance objections, including a simulation-related statement. Remove those scope-excluded objections before copying the source catalog into the shared snippet. The audit policy itself describes a different count-default cutoff study; it must not be mistaken for the old monetary-policy claim.

The credit supplement's `credit-benchmarks` anchor was restored during the check, so existing links to that anchor are valid.

## Population interpretation

The historical funded cohort and retrospective pre-funding flags can coexist. A scored flag does not establish an observed rejection or prevented disbursement. Recommend stating this explicitly in the lifecycle section; there is no numerical contradiction merely because historical funded assessments are scored at a pre-funding evidence cutoff. Post-funding capture remains distinct from prevention.

## Final follow-up

At the parent's request, corrected the summary configuration names in `research/datasets.mdx` and `research/reproducibility.mdx`; separated architecture, current scorecard, and all-applicant identities in `research/resources/research-overview.mdx`; and added the explicit retrospective funded-cohort interpretation to Whitepaper 03. The metric owner resolved the historical-ablation and Whitepaper 06 centering issues.

After shared chart synchronization, all nine rendered chart row labels/values and metric definitions match the source JSON. The published credit chart contains only AUROC, seven historical configurations, and the current reference scorecard. The old current-credit KS, PR, Brier, monetary-policy values, and lifecycle stage counts are absent from the checked public pages/snippets. Remaining numeric matches are legitimate unrelated values: 0.418 modality coverage, 0.124 historical graph forecast error, and the explicitly separate historical architecture-ablation table. Hidden audit entries are omitted from the rendered catalog, and the excluded record-provenance phrases are absent from its output.

Added `scripts/research/check-research-links.py`, a read-only standard-library checker for navigation-scoped pages, recursively imported snippets, static root-relative URLs, heading slugs, and explicit IDs. It checked **44 pages, seven snippets, 1,074 static root-relative references, and 98 anchor links**. A standalone dash in Whitepaper 03's Part II heading produced a three-hyphen GitHub-style slug while 23 links used a single-hyphen form. Changing the separator to a colon preserves the existing linked anchor under both ordinary slugging conventions. The final check reports **zero missing paths or anchors**. Dynamically constructed and external URLs are outside this check.

Final commands pass:

```sh
python3 scripts/research/test-credit-results.py
python3 scripts/research/sync-credit-results.py --check
python3 scripts/research/check-research-links.py
```
