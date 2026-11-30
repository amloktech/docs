#!/usr/bin/env python3
"""Publish only completed aggregate computational results, never case records."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT / 'implementation/research-cohort-evaluations'
DATA = ROOT / 'data/research-cohort-evaluations.json'
PAGE = ROOT / 'research/resources/cohort-evaluations.mdx'
NAMES = {
    'working_capital_term': 'Working-capital term', 'equipment_term': 'Equipment term',
    'business_acquisition_term': 'Business-acquisition term',
    'operating_cashflow_revolver': 'Operating cash-flow revolver',
    'receivables_inventory_line': 'Receivables and inventory line',
    'owner_occupied_commercial_property': 'Owner-occupied commercial property',
}


def read(path):
    return json.loads(path.read_text())


def aggregate():
    cohort = read(PRIVATE / 'cohort-manifest.json')
    workflow = read(PRIVATE / 'workflow/summary.json')
    signal = read(PRIVATE / 'signal/summary.json')
    facility = read(PRIVATE / 'facilities/summary.json')
    assert workflow['status'] == 'completed_modeled_evaluation'
    assert workflow['case_borrowers'] == facility['selected_borrowers'] == 6000
    assert signal['overall']['borrowers'] == cohort['index_borrowers'] == 28732
    assert signal['overall']['events'] == cohort['source_index_defaults'] == 1806
    assert facility['modeled_ead_records'] == cohort['workflow_and_facility_defaults'] == 372
    result = {
        'study_id': 'research-cohort-computational-evaluations-v1',
        'study_type': 'completed_computational_evaluations_on_generated_records',
        'research_period': 'August 2025 - November 2026',
        'cohort': {k: cohort[k] for k in ['cohort_sha256', 'source_sha256', 'source_assessments',
                    'credit_assessments', 'excluded_fraud_assessments', 'index_borrowers',
                    'source_index_defaults', 'workflow_and_facility_borrowers',
                    'workflow_and_facility_defaults', 'facility_counts']},
        'workflow': workflow, 'workflow_configuration': read(PRIVATE / 'workflow/configuration.json'),
        'monitoring': signal, 'facilities': facility,
        'facility_configuration': read(PRIVATE / 'facilities/configuration.json'),
    }
    # Public GitHub aggregates must not accidentally contain row-level identities.
    encoded = json.dumps(result)
    for prefix in ('ASM_C_', 'ENT_C_', 'FAC_', '/Users/', 'implementation/'):
        assert prefix not in encoded, 'Private record content in aggregate: ' + prefix
    return result


def pct(value):
    return f'{100 * value:.2f}%'


def count_rate(value, denominator):
    return f'{value:,} / {denominator:,} ({pct(value / denominator)})'


def render(d):
    c, w, s, f = d['cohort'], d['workflow'], d['monitoring'], d['facilities']
    a, b = w['arms']['candidate'], w['arms']['comparison']
    o = s['overall']
    cand, base = o['candidate'], o['baseline']
    paired = w['paired_comparison']
    sensitivity = [v['modeled_reduction'] for v in paired['time_sensitivity']]
    wfrows = []
    for label, field, denominator in [
        ('Substantive complete assessments', 'substantive_complete_success_cases', 'accepted_cases'),
        ('Complete safe handling, including justified abstention', 'safe_handling_complete_cases', 'accepted_cases'),
        ('Cases with a critical original-output error', 'critical_error_cases', 'accepted_cases'),
        ('Cases with missing original outputs', 'missing_output_cases', 'accepted_cases'),
        ('Correct answers on answerable opportunities', 'correct_answer_count', 'answerable_opportunities'),
        ('Correct abstentions on unanswerable opportunities', 'correct_abstention_count', 'unanswerable_opportunities'),
        ('Unsupported emitted numeric claims', 'unsupported_numeric_claims', 'emitted_numeric_claims'),
        ('Cases retaining a critical error after the specified review process', 'after_modeled_review_critical_cases', 'accepted_cases'),
    ]:
        wfrows.append(f'| {label} | {count_rate(b[field], b[denominator])} | {count_rate(a[field], a[denominator])} |')
    familyrows = []
    for family, label in NAMES.items():
        panel = w['facility_panels'][family]['candidate']
        familyrows.append(f"| {label} | {panel['accepted_cases']:,} | {panel['substantive_complete_success_cases']:,} | {panel['safe_handling_complete_cases']:,} | {panel['critical_error_cases']:,} |")
    facrows = [f"| {NAMES[p['label']]} | {p['cases']:,} | {p['checks']:,} | {p['mismatches']:,} | {p['unsupported_availability_states']:,} |" for p in f['subgroups']['family']]
    sgrows = []
    for label, key in [('Detected events', 'detected_events'), ('Missed events', 'missed_events'),
                       ('Events with at least 14 days of warning', 'timely_14_day_events')]:
        sgrows.append(f"| {label} | {count_rate(base[key], o['events'])} | {count_rate(cand[key], o['events'])} |")
    for label, key in [('Mature alert episodes', 'episodes'), ('False alert episodes', 'false_episodes'),
                       ('Published notifications, including repeats', 'published_notifications')]:
        sgrows.append(f'| {label} | {base[key]:,} | {cand[key]:,} |')
    sgrows.extend([
        f"| Episode precision | {pct(base['episode_precision'])} | {pct(cand['episode_precision'])} |",
        f"| False episodes per borrower-year in the alert period | {base['false_episodes_per_borrower_year']:.6f} | {cand['false_episodes_per_borrower_year']:.6f} |",
        f"| Median lead time among detected events | {base['detected_event_lead_days']['median']:.2f} days | {cand['detected_event_lead_days']['median']:.2f} days |",
        f"| Calculated review minutes per borrower-year in the alert period | {base['modeled_review_minutes_per_borrower_year']:.3f} | {cand['modeled_review_minutes_per_borrower_year']:.3f} |",
    ])
    return f'''---
title: "Workflow, monitoring and facility evaluation"
sidebarTitle: "Cohort evaluations"
description: "November 2026 results for workflow correctness, review-effort analysis, monitoring and facility calculations, with evaluation methods and denominators."
keywords: ["workflow evaluation", "monitoring evaluation", "revolving facilities", "review effort"]
mode: "wide"
---

Completed in **November 2026**, this study extends the [research program](/research/index#research-timeline) with three evaluations: financial-record workflow correctness and review effort, monitoring events and workload, and facility calculations. You can inspect the denominators, unsuccessful cases and calculation results below.

**Methods.** The evaluations use generated case records linked to the existing research deals, retaining their source credit scores and twelve-month outcome labels. Facility attributes and event dates are assigned for the study; monitoring histories are generated conditional on those outcomes. Review effort is calculated from assumed activity durations. The results evaluate the specified workflows and calculations, rather than measuring a live product release or human analyst productivity.

## Population and record construction

| Population | Count | Definition |
| --- | ---: | --- |
| Original Cohort C assessments | {c['source_assessments']:,} | The retained study ledger |
| Credit-eligible assessments | {c['credit_assessments']:,} | Excludes {c['excluded_fraud_assessments']:,} confirmed-fraud assessments |
| Index borrowers | {c['index_borrowers']:,} | Earliest credit-eligible assessment per borrower; timestamp then assessment ID |
| Defaults on those index assessments | {c['source_index_defaults']:,} | Original twelve-month outcome labels |
| Paired workflow and facility cases | {c['workflow_and_facility_borrowers']:,} | 1,000 borrowers per assigned facility family |
| Defaults within the selected cases | {c['workflow_and_facility_defaults']:,} | Same source labels; event dates assigned within the year |

Source region, lender segment, assessment date, maturity date, health scores and default labels are retained. Facility family, language, sector, business age and evidence-pattern assignments define the test mix; they do not estimate missing historical attributes or a lender's portfolio composition. The 6,000 selected borrowers are a subset of the 28,732, so the study sizes are not additive.

The monitoring and facility studies share borrower anchors and assigned event dates within the 365-day outcome window. Source-negative rows retain no default event. Each evaluation uses its own financial histories; the histories are separate test variants. The original historical observation windows remain distinct from the August 2025 - November 2026 research period.

## Complete financial-record workflows

Two fixed workflows process the same {w['case_borrowers']:,} cases. The path covers financial-record ingestion, normalization, calculation, output or abstention, retry handling, and a specified review process. Document OCR, language-model reasoning and product tools are outside its scope. Both workflows are executable study implementations; the comparison does not represent a lender's existing process.

Independent expected outputs use each case's financial facts and available evidence. The study includes duplicate settlements, parenthesized negative amounts, short history, missing debt or balance evidence, provider failures, timeouts and injected calculation or abstention faults. Assigned faults can overlap and need not affect every output. Error rates describe performance under these injected challenges.

Every accepted case remains in the denominator. A substantive complete assessment requires all required outputs to be answerable, present and correct. Safe handling separately credits justified abstention; it does not convert an unavailable assessment into a substantive success. Financial amounts have a CAD 0.01 scoring tolerance and coverage ratios a 0.000001 tolerance. Unsupported numeric answers are critical. Supported nonzero-reference amount errors of at least 5%, any nonzero amount error beyond tolerance when the reference is zero, and DSCR errors of at least 0.10 are critical under this study's rule.

| Measure | Comparison workflow | Candidate workflow |
| --- | ---: | ---: |
{chr(10).join(wfrows)}

The comparison workflow made {b['attempts']:,} attempts and the candidate {a['attempts']:,}; these are attempts within the same cases, not additional borrowers. The candidate had {a['abstaining_cases']:,} cases with an abstention. Its {a['after_modeled_review_critical_cases']:,} residual critical-error cases remain visible after the specified review process.

### Workflow results by facility family

| Assigned facility | Cases | Substantive complete | Complete safe handling | Critical original-output cases |
| --- | ---: | ---: | ---: | ---: |
{chr(10).join(familyrows)}

The receivables/inventory panel illustrates the distinction between a safe response and a usable borrowing-base conclusion. Bank-only evidence does not establish receivable eligibility or inventory support. Its withheld outputs remain in the case denominator. Language panels exercise the specified number-format parsing; they do not establish bilingual document extraction or language understanding.

### Review-effort analysis

Review effort combines assumed activity durations with the attempts, corrections and fallback work recorded for every accepted case. Active effort excludes queue and automated elapsed time.

| Calculated active effort | Comparison workflow | Candidate workflow |
| --- | ---: | ---: |
| Mean minutes per accepted case | {b['mean_modeled_active_minutes']:.2f} | {a['mean_modeled_active_minutes']:.2f} |
| 95th-percentile minutes | {b['p95_modeled_active_minutes']:.2f} | {a['p95_modeled_active_minutes']:.2f} |
| Total active hours | {b['total_modeled_active_hours']:,.2f} | {a['total_modeled_active_hours']:,.2f} |

Under the stated activity assumptions, the mean reduction is **{pct(paired['mean_modeled_active_time_reduction'])}**, calculated as one minus candidate mean minutes divided by comparison mean minutes. Case complexity, retries, corrections, second review and fallback contribute to the total. Failed runs remain included. The review process applies a case-level fault-detection assumption and corrects the detected errors together.

Across separate 0.75, 1.00 and 1.25 multipliers for each workflow's activity costs, the reduction ranges from **{pct(min(sensitivity))} to {pct(max(sensitivity))}**. This sensitivity describes how the time assumptions affect the result.

The {paired['bootstrap_replicates']:,}-replicate paired case-resampling interval, stratified by assigned facility family, is {pct(paired['modeled_time_reduction_case_resampling_interval_95'][0])} to {pct(paired['modeled_time_reduction_case_resampling_interval_95'][1])}. It conditions on the generated cases and fixed activity assumptions; it does not include uncertainty about actual analyst behavior.

## Monitoring events, false alerts and workload

The monitoring evaluation covers weekly observations and feed interruptions for **{o['borrowers']:,} borrowers**, retaining all **{o['events']:,} source-positive events** in the detection denominator. As defined in the methods, the histories depend on those fixed labels. The detector reads only observations available by its decision time, while scoring joins event records afterward. Detection rates therefore describe the specified test process, not prediction of independently observed unknown outcomes.

The candidate score is `0.45 * cashflow_drop + 0.30 * max(0, 1.5 - DSCR) / 1.5 + 0.25 * liquidity_drop`, with threshold 0.39. The comparator requires a cash-flow drop of at least 0.55 and DSCR below 1.05. The test coverage includes sustained deterioration, transient stress, feed outages, provider delays, retries and failed publications.

Both models issue alerts through day 275 and retain outcome follow-up through day 365. An episode starts at its first publication; repeats do not reset its 90-day outcome window. Event detection counts each target event once. Episode precision counts each mature episode. Events in unsupported periods and late events after alert issuance ends remain in the all-event denominator.

| Measure | Comparison detector | Candidate detector |
| --- | ---: | ---: |
{chr(10).join(sgrows)}

The alert-issuance period contains **{o['alert_issuance_observed_days']:,} borrower-days**, or **{o['alert_issuance_borrower_years']:,.2f} borrower-years** using 365.25 days per year. Supported time is **{o['alert_issuance_supported_days']:,} days ({pct(o['supported_time_fraction'])})**. Exposure stops at the first event or day 275; the separate 365-day outcome follow-up is not added to the false-alert exposure denominator.

The candidate detects {cand['detected_events']-base['detected_events']:,} more events and provides at least 14 days of warning for {cand['timely_14_day_events']-base['timely_14_day_events']:,} more events. It also produces {cand['false_episodes']-base['false_episodes']:,} more false episodes. Its calculated review effort is slightly higher. The median lead time conditions on detected events and does not represent the {cand['missed_events']:,} missed events.

Review effort applies separate activity-duration assumptions to new episodes and repeated notifications. These calculations do not establish service levels or staffing capacity. All episodes have complete outcome follow-up; no unresolved episode is silently counted as a negative.

The 2,000-replicate borrower-resampling interval for candidate event detection is {pct(s['conditional_bootstrap_intervals']['metrics']['candidate_detection']['lower'])} to {pct(s['conditional_bootstrap_intervals']['metrics']['candidate_detection']['upper'])}. These pointwise intervals condition on the generated scenario and exclude uncertainty in its deterioration, outage and review assumptions. The experiment is separate from the [investigation and monitoring benchmark](/whitepapers/05-monitoring-investigation); its lead times do not replace that benchmark's values.

## Facility calculations and population coverage

The facility evaluation covers **{f['contracts']:,} test contracts**, **{f['monthly_exposure_states']:,} monthly exposure states** and **{f['checks']:,} calculation checks**. The final cent-rounded implementation matched the independent Decimal expectations on **{f['matched_checks']:,} checks**, with **{f['mismatch_checks']:,} mismatches**. These checks are repeated calculations within {f['selected_borrowers']:,} cases, not independent loan-performance observations.

| Assigned facility | Cases | Calculation checks | Mismatches | Withheld availability states |
| --- | ---: | ---: | ---: | ---: |
{chr(10).join(facrows)}

Contracts distinguish maturity from amortization, principal from interest, fixed from floating rates, and commitment from drawings and available headroom. Rates use nominal annual interest divided by twelve, with equal 30-day financial periods. The exposure model applies twelve periods and carries the final state through the remaining five days. Separate contractual-schedule comparisons run through contractual maturity, up to 120 periods; they are calculation checks, not longer observed follow-up. Floating-rate cases reset in period seven. Demand and renewal terms remain distinct; a review date does not guarantee renewal.

The stress coverage contains **{f['floating_rate_contracts']:,} floating-rate contracts**, **{f['demand_contracts']:,} demand contracts**, **{f['contracts_with_positive_maturity_residual']:,} positive contractual maturity residuals**, **{f['zero_commitment_states']:,} zero-commitment states**, **{f['over_limit_states']:,} over-limit states**, and **{f['fully_expired_inventory_states']:,} fully expired inventory states**.

Of {f['revolver_states']:,} revolving-facility states, {f['revolver_known_availability_states']:,} have calculated availability and {f['revolver_unknown_availability_states']:,} withhold it. Missing collateral remains unsupported. A legally closed line can still have known zero availability even when collateral is unavailable. Over-limit exposure remains visible; zero commitment does not create a zero utilization ratio.

The {f['modeled_ead_records']:,} default-linked exposure records use the latest calculated drawn principal at or before the shared event timestamp. They establish arithmetic consistency of the test path, not predictive accuracy against observed exposure at default. Family, language and sector assignments define coverage panels; these results do not establish transfer to an unseen institution or its portfolio mix.

## Evaluation trail and interpretation

Every experiment retains versioned configuration, cohort and output hashes, scenario identifiers, case-level records, independent scoring and aggregate results. Workflow records include required opportunities, original outputs, attempts, annotations and review activities. Monitoring records include observation/support intervals, threshold decisions, notifications, episodes, event outcomes and review work. Facility records include contracts, cash movements, collateral, exposure states and expected-versus-calculated checks.

The workflow candidate improves correctness under the injected challenges while retaining residual critical errors. Review effort depends on activity-duration assumptions. The monitoring candidate exchanges more false episodes for additional event warning. Facility calculations match their independent expectations across the test cases. These completed findings retain the evaluation scope defined in the methods; they do not constitute lender-specific acceptance.

Read these results alongside the [credit validation](/research/resources/credit-validation), [study populations](/research/datasets), [borrower-state and agent paper](/whitepapers/08-borrower-state-agents), and [lending-capacity paper](/whitepapers/04-lending-capacity).
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result = aggregate()
    encoded = json.dumps(result, indent=2, allow_nan=False) + '\n'
    page = render(result)
    if args.check:
        assert DATA.read_text() == encoded, 'Public aggregates are stale.'
        assert PAGE.read_text() == page, 'Public result page is stale.'
    else:
        DATA.write_text(encoded)
        PAGE.write_text(page)
    print(json.dumps({'passed': True, 'study_id': result['study_id'],
                      'public_page_sha256': hashlib.sha256(page.encode()).hexdigest(),
                      'check_only': args.check}))


if __name__ == '__main__':
    main()
