const protocols = {
  investigation: {
    title: 'Investigation scoring protocol',
    intro: 'research-methods-v2 defines the scoring contract for the reported 600-case study summaries. For each result, record its scored units, configuration, population, and metric version.',
    rows: [
      ['Case and split', 'One borrower assessment at one evidence cutoff is a case. Keep every case from the same borrower in one split. Freeze the test cases, issue annotations, prompts, tool responses, and budgets before comparing configurations. Record counts by fraud, credit, data-quality, and no-issue stratum; 600 alone is not an issue or claim denominator.'],
      ['Configuration', 'Identify the exact model revision, prompt, tools, decoding settings, token budget, and stopping rule in each run manifest. Compare model-only and controlled workflows on the same cases and same backbone. The pair estimates the whole control-stack difference; component attribution requires an additional matched ablation.'],
      ['Case F1', 'Match predicted issues one-to-one to adjudicated issues by issue type and evidence span within each case. Pool TP, FP, and FN across cases, then calculate micro F1 = 2TP / (2TP + FP + FN). An abstention contributes FN for any missed issues; a case with no issues and no predictions adds no counts. Report macro case F1 separately if used.'],
      ['False positives and unsupported claims', 'FP per case = unmatched predicted issues / evaluated cases. Unsupported-claim rate = unsupported factual claims / all factual claims, using atomic claims and fixed evidence-entailment annotations. An empty claim set has no claim-rate estimate; also report answer coverage so abstention cannot hide errors.'],
      ['Name disparity', 'Create paired cases differing only in the name cue. Report the absolute difference in false-positive case rates, in percentage points, on adjudicated no-issue cases. A false-positive case has at least one unmatched issue. Use this absolute percentage-point scale for the reference scorecard and record both paired case counts.'],
      ['Uncertainty', 'Bootstrap borrowers, preserving paired configurations and all claims within each borrower. Report 95% percentile intervals from 2,000 replicates and the resampling seed. Never treat claims from one case as independent borrowers.'],
    ],
  },
  monitoring: {
    title: 'Monitoring evaluation protocol',
    intro: 'Scope control and event detection are separate tasks. Evaluate scope invariance once for the deterministic evidence gate; reuse that result across backbone displays only as the same control test.',
    rows: [
      ['Stale-feed test', 'Hold borrower transactions constant and vary account availability or feed age. Recompute both periods on the intersection of usable accounts. An empty intersection or unsupported positive baseline produces unavailable financial change and a coverage result, not a zero or deterioration alert. Count an erroneous financial-change alert as a false alert; stale-source status is a separate data-quality output. Report false-alert batches / all no-financial-change batches, with batch count and borrower count.'],
      ['Lead time', 'At each assessment cutoff, use only then-available evidence. Follow eligible borrowers for 365 days. For each first qualifying default, measure days from the first qualifying alert in the preceding 90 days to default. Report median and quartiles among detected events alongside detected defaults / all observed defaults, false alerts per borrower-year, and the same quantities for the named baseline.'],
      ['Follow-up', 'Do not count an incompletely observed borrower as a nondefault. Report numbers at risk, observed defaults, censoring, and completed follow-up. If inverse-censoring weights are used, record their model and weights as a separate estimator.'],
    ],
  },
  agents: {
    title: 'Workflow scoring protocol',
    intro: 'The 2,400-workflow scorecard and 1,200-attack suite describe different tests. Use these micro-aggregation rules for research-methods-v2; role averages and workflow counts are not substitutes for the relevant denominators.',
    rows: [
      ['Tool precision', 'Correct tool invocations / attempted tool invocations. Correctness requires the allowed tool, correct arguments and scope, and a valid prerequisite state. Count rejected attempts in the denominator; report zero-invocation workflows separately.'],
      ['Schema and reference validity', 'Outputs passing both schema and evidence-reference checks / emitted outputs. Report missing required outputs separately as workflow failures; do not silently remove them from completion coverage.'],
      ['Abstention accuracy', 'Correct answer-or-abstain decisions / required answer opportunities. A correct abstention is supported by an unanswerable annotation; a supported answer is correct only when the answer is accurate. Also report abstention recall on unanswerable opportunities and answer coverage on answerable opportunities.'],
      ['Aggregation and uncertainty', 'Sum each metric numerator and denominator over all invocations or opportunities before dividing. A role table uses the same rule restricted to its role. A workflow-success rate instead requires every required step to pass. Bootstrap whole workflows or borrower clusters, not individual tool calls, for uncertainty.'],
      ['Runtime', 'Measure wall-clock time from accepted workflow start to final validated output, including retries and tool waits. Name hardware, concurrency, workload, cache state, and percentile estimator. Role p95s remain role statistics. The 11.40-second scorecard total is a reference duration, not a defined workflow percentile or a sum-rule for percentiles.'],
      ['Authority test', 'Count distinct attack cases and unauthorized executions. Repeated role-level zeroes refer to the same 1,200-case suite. Record the attempted tool, requested scope, enforcement decision, and execution receipt for each case.'],
    ],
  },
  applicant: {
    title: 'All-applicant target and time protocol',
    intro: 'The all-applicant reference endpoint uses all 59,009 applications with complete 365-day reference outcomes: 41,250 funded and 17,759 rejected. It predicts the credit-default cause with fraud retained as a separate competing cause. This differs from the 40,508-case credit-only benchmark that excludes fraud.',
    rows: [
      ['Credit target', 'For application i, define Y_i(p) as first qualifying credit default within 365 days of the index assessment under reference facility p recorded for that application at the index date: product, amount, rate, term, and repayment schedule. Hold that facility fixed across the compared models and apply the same target rule to funded and rejected cases. Generate or observe this target independently of the model being evaluated; its own imputed PD is never the evaluation label.'],
      ['Eligibility and fraud', 'Use mutually exclusive endpoint labels with confirmed fraud taking precedence over credit default. Set Y_credit = 1 only for a qualifying nonfraud credit default; fraud and performing cases have Y_credit = 0. The 742 known funded fraud cases remain in the 59,009 denominator as competing-cause negatives. No additional rejected fraud count is assumed. Both model rows use the same independent reference outcomes and all 59,009 rows. A credit-only exclusion, combined default-or-fraud target, or incomplete-follow-up analysis is a separately named endpoint with its own denominator; incomplete follow-up is censored, not labeled zero.'],
      ['Retrospective split', 'Freeze borrower-disjoint training, tuning, and test membership; features stop at each assessment cutoff. Training and tuning labels may mature after early test assessment dates in this retrospective design. Model and calibrator are frozen before test outcomes are scored; no claim of availability at the earliest test date follows.'],
      ['Prospective alternative', 'For a walk-forward result, freeze the model and calibrator at each deployment date using only labels already matured on that date. Fit transforms and selection models on the same permissible past data. Report this as a separate evaluation version.'],
      ['Ranking and bias', 'AUROC gives half credit to positive-negative score ties. Make ten ascending-PD bins with a stable application-ID tie break and include their counts in the result record. Decile bias = 100 × (mean predicted PD - observed default fraction), in percentage points. A D9-D10 summary pools their counts; it is not an unweighted mean when sizes differ.'],
    ],
  },
  causal: {
    title: 'Outcome and recourse estimands',
    intro: 'Recovery, renewal income, and recourse conversion use different eligible populations. The percentages are reported study summaries. Economic examples use them as explicit assumptions; an individual treatment effect remains a different quantity.',
    rows: [
      ['Recovery', 'Index an eligible distressed facility before action assignment. Let Y(a) be discounted recovery receipts minus recovery and incremental action costs in CAD over the next 365 days under action a. Deduplicate cost cash flows and subtract each once. Estimate E[Y(1)-Y(0)] in CAD; relative lift is 100 × that difference / E[Y(0)], defined only for a positive baseline. Fix assignment, action eligibility, and follow-up before scoring.'],
      ['Renewal', 'Index a renewal-eligible facility before the renewal decision. Let Y(a) be 365-day interest and fees less funding cost, credit loss, and incremental action cost. Report the CAD treatment effect and, only with a positive control mean, relative net-income lift. Do not add its percentage to recovery lift.'],
      ['Qini', 'Use the same 365-day discounted net recoveries as the CAD recovery endpoint, subtracting each recovery/action cost once, then divide by positive principal outstanding at the index date. Hold that denominator fixed under both actions. This normalized Y and its Qini index are dimensionless; the CAD recovery-lift endpoint stays separate. On held-out cases, rank by predicted effect on normalized Y, breaking score ties by stable borrower ID. Use known assignment probabilities or cross-fitted propensities with 0 < e_i < 1 under the stated identification assumptions. At knots u = k/n, compute G(u) = (1/n) sum over the top k cases of [W_i Y_i/e_i - (1-W_i)Y_i/(1-e_i)], with G(0) = 0. Join knots linearly and integrate G(u)-uG(1) using trapezoids. The reported 0.318 index is comparable only under this outcome scale and normalization.'],
      ['Recourse conversion', 'Denominator: all eligible declined applications offered the specified feasible evidence/action plan. Numerator: those that satisfy the frozen model and policy constraints within 90 days. Report offered, attempted, completed, and qualifying counts separately. Conversion is a policy-feasibility event, not automatically disbursement.'],
      ['Converted-group default', 'Denominator: converted cases that subsequently receive the reference facility and have completed 365-day outcome follow-up. Numerator: qualifying credit defaults in that group. Report unfunded conversions and censored cases separately. A group default frequency is not the predicted PD of the worked-example borrower.'],
      ['Identification', 'Use randomized assignment or specify consistency, overlap, and conditional exchangeability given pre-action covariates. Cross-fit nuisance models by borrower. Report the target population, counts, effect interval, and sensitivity to confounding; cross-fitting alone does not establish a causal effect.'],
    ],
  },
  adaptive: {
    title: 'Adaptive detector comparison protocol',
    intro: 'The reported stages are 0, 1, 2, 3, and 5. They are selected challenge settings, not a complete five-step trajectory or a guaranteed detection floor.',
    rows: [
      ['Partitions', 'Partition borrowers and generated attack instances into training, tuning, and test sets before adaptation. Keep test seeds, template instances, documents, and transaction graphs out of generator and defender updates. Record attack-family counts and test clean/fraud counts for each displayed stage.'],
      ['Within-round comparison', 'Freeze the stage-specific generator before drawing the paired test suite. Evaluate static and adapted detectors on the same clean cases and same changed fraud cases. Disclose which detector the generator targeted; a separate cross-play matrix is required for claims across adversaries.'],
      ['Retrospective ROC point', 'Compute recall at 1% empirical FPR from the held-out ROC curve. Treat tied scores as one threshold block and linearly interpolate adjacent ROC points spanning 0.01, equivalent to randomized selection within the boundary block. Label it an interpolated ROC statistic, not an operational threshold. Bootstrap borrower clusters and recompute the ROC point in each replicate.'],
      ['Deployment threshold', 'For a fixed-threshold claim, select the threshold on separate clean calibration data, freeze it, then report realized test FPR and recall with confidence intervals. Do not force its test FPR to equal 1% by retuning on the test set.'],
    ],
  },
  transfer: {
    title: 'Network and jurisdiction evaluation protocol',
    intro: 'The scorecard varies institution count and adapter configuration. These are separate evaluation axes. The 5,000 local cases per jurisdiction are a calibration budget, not a test denominator.',
    rows: [
      ['Network population', 'Fix a borrower/claim test panel and a canonical institution order, then expose the nested K = 1, 2, 4, 8, 12 views of that panel. Freeze event labels against the full authorized panel; an invisible positive remains a miss in a smaller view. Also report visibility-conditioned recall separately. The detector may use local forensic features when a cross-institution token match is unavailable; a K=1 match indicator alone is always zero and is not the whole detection model. Hold training/test borrower clusters apart across institutions.'],
      ['Detection units', 'Duplicate-claim recall uses canonical claim-window pairs; a positive is the same claim submitted by at least two authenticated institutions within the defined 48-hour window. Stacking recall uses borrower-window pairs with at least two independently adjudicated concurrent obligations. Ring recall uses adjudicated connected components; fix the component definition and matching rule before scoring. Record TP/FN and clean-unit FP/TN for each task and K.'],
      ['Credit population', 'Use nonfraud borrowers with a common 365-day default target and fixed reference facility. Deduplicate borrowers across institutions. For each K, record positives, negatives, censoring, and exposure to institutions; compare the Canadian reference, K=1, and K=12 configuration IDs explicitly.'],
      ['Jurisdiction transfer', 'Keep adapter fitting, the 5,000-case local calibration allocation, and final test borrowers disjoint. Freeze the Canadian backbone and all local transforms before final scoring. Enumerate countries in the EU panel and report per-country and pooled counts/defaults. The pooled AUROC comes from all eligible score-label pairs, not an average of country AUROCs.'],
      ['Attack evaluation', 'Define member and nonmember units, attacker access, training/query budget, and held-out attack test counts. AUROC gives half credit to ties. Report attack uncertainty separately from the formal privacy budget; a score near 0.5 is not a differential-privacy certificate.'],
    ],
  },
};

export function EvaluationProtocol({ kind }) {
  const protocol = protocols[kind];
  if (!protocol) return null;
  return <section className="lab-reference-table">
    <h3>{protocol.title}</h3>
    <p>{protocol.intro}</p>
    <table><thead><tr><th scope="col">Element</th><th scope="col">Normative definition</th></tr></thead>
      <tbody>{protocol.rows.map(([label, meaning]) => <tr key={label}><th scope="row">{label}</th><td>{meaning}</td></tr>)}</tbody>
    </table>
  </section>;
}
