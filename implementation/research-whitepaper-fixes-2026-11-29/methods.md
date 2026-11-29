# Methods corrections

Implemented November 29, 2026. This work covers the methods agent's assigned files. The reported study scorecards remain in place where internally possible. New `research-methods-v2` definitions are normative reference specifications, not claims that the trained-model experiments were rerun. No source-authentication demands or new simulation labels were added. The public API was not changed.

## Changes by review task

| Review ID | Implemented change | Main locations |
| --- | --- | --- |
| R12 | Match equal claim tokens while counting distinct authenticated submitting participants in the accepted window. Repeat submission by one participant remains one. | WP09 equation 9.1; private-consortium guide |
| R13 | Replace theta-independent augmentation with `m_theta(v) = qhat(v)*loss(1,f_theta) + (1-qhat(v))*loss(0,f_theta)`. Specify borrower cross-fitting, missing-at-random identification, overlap, and separate treatment of weight clipping. Remove disconnected inverse Mills term. | WP07 equation 7.2; document-integrity guide |
| R14 | Define the reference facility/default horizon, independent target, endpoint eligibility, fraud exclusion, censoring, retrospective interpretation, prospective alternative, AUROC ties, and signed decile bias. The all-applicant reference endpoint uses all 59,009 complete reference outcomes, retaining the 742 known funded fraud cases as competing-cause negatives under the disjoint-label convention. The 40,508-case credit-only endpoint excludes them. No rejected fraud count is invented. | Shared applicant protocol; WP07; document-integrity; reproducibility |
| R21 | Replace an undefined per-epoch epsilon with a complete reference Gaussian/RDP calculation: institution add/remove adjacency; local complete-update clipping at 1; noise standard deviation 20 on sum; fixed divisor 12; ten releases; no sampling; order 34; cumulative RDP 0.425; delta 1e-6; epsilon <= 0.8436518351. Utility scorecard and this privacy example remain separately configured. | WP09 equation 9.2; private-consortium guide |
| R22 | Describe the displayed recourse as conceptual nonlinear constrained optimization. Specify what a MILP encoding would require and validate candidate solutions against original functions and declared tolerances. | WP10; adaptive-defense guide |
| R23 | Rename positive-part formula to expected positive capacity gain (PCG). Define capacity-equivalent cost units and a downside counterexample. Separate general decision value of information. Interpret 88.7% as the reference positive-capacity-event share, not probability calibration. | WP10 equation 10.3; adaptive-defense guide |
| R24 | Use one-year CAD income, funding costs, operating costs and expected loss over positive CAD capital `kappa*EAD`. Define balance schedules, principal exclusion, portfolio aggregation, and a fully worked 22% RAROC example. | WP07 equation 7.4b; document-integrity guide |
| R25 | Add normative configuration and metric records for case/issue micro F1, claim rates, paired name testing, monitoring lead time/coverage, workflow micro aggregation, authority tests, runtime boundaries and uncertainty. Replace ambiguous Qwen3-72B with neutral `72B open-weight comparator`; no actual checkpoint inferred. Define 11.40 seconds as a reference total duration without a percentile claim. | Shared investigation/monitoring/agents protocols; WP05/WP08; agents/monitoring/reproducibility guides; methods figures |
| R26 | Define recovery and renewal estimands in CAD over 365 days, positive-baseline relative lift, normalized recovery Qini, 90-day recourse qualification, and funded converted-group 365-day default. Separate populations and causal assumptions. Since outcomes include action costs, action comparison uses net NPV effects without subtracting costs twice. | Shared causal protocol; WP08 equation 8.2; WP10; adaptive-defense guide |
| R27 | Define borrower/attack-instance train-tune-test separation, generator freeze and paired within-round evaluation. Distinguish interpolated held-out ROC recall at 1% FPR from separately calibrated deployment thresholds. Preserve reported stages 0/1/2/3/5. | Shared adaptive protocol; WP10; adaptive-defense guide |
| R28 | Define nested network views on a common panel, canonical claim-window / borrower-window / ring units, 48-hour matching, independently labeled events, credit eligibility, institution-spanning deduplication, country composition, and disjoint fitting/calibration/test roles. Clarify that local forensics can detect a duplicate claim at K=1 even though the cross-institution match indicator alone is always zero. | Shared transfer protocol; WP09; private-consortium/international-transfer guides |
| R32 | Collapse stale-feed comparison into one shared deterministic control row; keep whole-control-stack attribution separate from component ablations. Existing document-integrity guide already calls the comparator a proxy; root owns the named-vendor correction in the lifecycle resource. | WP05; monitoring/agents guides; monitoring section of methods figures |
| R33 (coordination) | Define 13,535 as potential derived value slots with the exact 24+184+45+327+12,805+150 decomposition. Exclude raw source records/static labels; retain unsupported slots. Count each affected evaluated slot once. | WP08; state-nodes extension figure |
| R34 | Use absolute paired FPR gaps in percentage points for the normative name-disparity reference interpretation; distinguish positive-gain share, predicted PD, default frequency, workflow percentiles and role percentiles. Root owns resource compliance/status shorthand. | Shared investigation protocol; WP05 and methods figure; WP10 and guides |
| R35 | Change monitoring speedup to 15.4x. Use exact portfolio inputs 887,400 + 706,800 + 192,000 + 246,000 - 164,200 = 1,868,000; align gross and cost prose. Root owns TTD expansion. | Monitoring guide; extension waterfall; WP10 |

## Reference choices recorded explicitly

The normative protocol uses: issue-micro F1; case-rate gaps for name disparity; borrower-clustered 2,000-replicate percentile bootstrap; 365-day lead-time follow-up and a 90-day pre-default alert window; 365-day causal outcomes; 90-day recourse qualification; recovery Qini normalized by positive index principal; and ROC tie-block linear interpolation. These are explicit reference choices for consistent future evaluations. They do not recover unreported historical run settings.

The 72B comparator label identifies only the size/role of the study row. Exact model revision belongs in a run manifest. No alternate checkpoint or vendor capability was invented.

The Gaussian example protects the released aggregates under institution-level add/remove adjacency. It is not a borrower-level claim, a metadata-privacy claim, or a statement that the existing utility figures used that exact noise schedule. Each local update depends only on local data and prior released noisy model state, which is necessary for the stated sensitivity/composition argument.

## Validation

`python3 implementation/research-whitepaper-fixes-2026-11-29/methods-reference.py` passes eleven semantic tests:

- Distinct authenticated participant counting, repeats, unauthenticated submissions, and matching-window bounds.
- Doubly robust expected loss when either nuisance is correct, failure when both are wrong, and theta-dependence for missing outcomes.
- Ten-release Gaussian RDP accounting and additional-release composition.
- Tie-block ROC interpolation, including all-tied and perfectly separated scores.
- Micro aggregation versus a misleading average of role percentages.
- Positive-capacity gain versus signed expected capacity change.
- RAROC currency scaling and exact facility example.
- Exact portfolio arithmetic, 15.4x speedup, and value-slot denominator.
- Dimensionless recovery Qini, currency-scale invariance, and action cost counted once.
- Jeffreys-smoothed PSI with empty bins and unavailable empty distributions.

These tests exercise reference definitions, not the reported trained models. `git diff --check` passes. Root coordinates complete MDX/JSX parsing and shared figure-data synchronization.

Primary mathematical references checked: [Mironov, Rényi Differential Privacy](https://arxiv.org/html/1702.07476v3) and [Chakrabortty et al., High Dimensional M-Estimation with Missing Outcomes](https://arxiv.org/pdf/1911.11345). The papers are linked from WP09 and WP07 respectively.

## Shared-file handoff

Root owns mathematical-methods, lifecycle-results, robustness-results, research-overview, and common LabChart data. Mirror the current WP07 equations 7.2/7.4b, WP09 equations 9.1/9.2, WP10 PCG and nonlinear-recourse wording, name-disparity percentage-point units, neutral 72B label, shared stale-feed test, reference duration, and exact portfolio amounts there. Embed the shared `EvaluationProtocol` for relevant resource tables. Update the old credit example/ECE paragraph in `research/reproducibility.mdx` to the newly reconciled credit run. No more changes to that paragraph are planned by this agent.

The shared methods-figures file was edited only in its monitoring/backbone region. The capacity and catalog regions remain the financial agent's responsibility.

## Final protocol visibility and Qini QA

The Qini contract now explicitly uses the same 365-day discounted net recovery cash flows as the CAD endpoint, with each recovery/action cost deducted once, divided by positive principal outstanding at the index date. Its denominator is fixed under treatment and control. The normalized outcome and Qini area are dimensionless; the CAD recovery-lift endpoint remains separate. The curve is defined at k/n knots with linear interpolation and trapezoidal integration, avoiding ambiguity between step and continuous curves.

`scripts/sync-research-evaluation-protocols.mjs` extracts the canonical `protocols` object from the JSX source in a dependency-free Node VM, transports it through JSON, validates all seven schemas, and deep-freezes it. It generates agent-visible Markdown tables beside all 21 invocations across 13 pages. All pages in a run use one immutable source version; concurrent source or page changes abort before writing. `--check` verifies synchronization and `--self-test` tests idempotency, immutability, escaping, all kinds, malformed blocks, and unknown kinds. The snapshots contain the same normative protocol text as the rendered JSX; they do not assert new experiment execution or existence of unreported result records.

WP08 equation 8.3b additionally fixes B=10 training-defined bins, Jeffreys alpha=0.5 smoothing, n+B*alpha denominators, and an unavailable result when either entire distribution has no observations. The shared-math agent was notified to copy this canonical block.

R25-R28 now have concrete reusable method definitions. Retained study scorecards were not retrained or rerun.
