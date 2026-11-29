#!/usr/bin/env python3
"""Apply reviewed result definitions to shared charts without editing source evidence."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / 'data/research-chart-catalog.json'


def reviewed_catalog():
    data = json.loads(CATALOG.read_text())
    reference = json.loads((ROOT / 'data/research-credit-results.json').read_text())
    credit = data['charts']['credit-models']
    credit['title'] = 'Credit ranking by evaluated configuration'
    credit['description'] = ('Seven reported comparison configurations and the current GAM-24 reference scorecard. '
                             'The scorecard result has its own calculation version; differences are descriptive comparisons.')
    credit['condition'] = ('Cohort C credit scope: 40,508 non-fraud assessments and 2,558 twelve-month defaults. '
                           'The current GAM-24 reference uses 24 supplied health scores and no interaction terms. '
                           'Architecture comparisons retain their separately reported configurations. Monetary policy outcomes '
                           'are shown separately under the unit-exposure policy scenario in the credit supplement.')
    credit['evidence'] = 'Configuration-specific credit ranking results'
    credit['metrics'] = [m for m in credit['metrics'] if m['id'] == 'auroc']
    metric = credit['metrics'][0]
    metric['decimals'] = 6
    metric['description'] = 'Pairwise default-ranking AUROC; tied positive-negative scores receive half credit.'
    metric['sourceLocations'] = [{'source': 'wb3', 'section': 'Credit benchmarks and current reference scorecard', 'measure': 'AUROC'}]
    credit['defaultMetric'] = 'auroc'
    credit['rows'] = []
    for entry in reference['historical_auroc_context']:
        credit['rows'].append({'label': entry['configuration'], 'group': 'Reported comparisons',
                               'values': {'auroc': entry['reported_auroc']}})
    credit['rows'].append({'label': 'AMLOK ' + reference['display_name'], 'group': 'Current reference',
                           'values': {'auroc': round(reference['metrics']['auroc'], 6)}})
    credit['groups'] = ['All', 'Reported comparisons', 'Current reference']

    data['charts']['graph-ablation']['condition'] = (
        'Network-architecture-exp11 comparison, separate from the current GAM-24 scorecard and locked fraud lifecycle. '
        'Cohort C contains 41,250 total deals, 14,025 intermediated deals, and 154 wash/kiting cases. '
        'Each metric uses its stated subgroup; the architecture table is not a new evaluation of the revised formulas.')
    data['charts']['audit-calibration']['condition'] = (
        '40,508 non-fraud rows with 2,558 default labels. These ten bins reconcile to the stored six-decimal '
        'predictions in RA-2026-01. Bin rates are rounded to six decimals; the main credit table calculates ECE '
        'from unrounded bin means and counts under gam24-reference-2026-11-29.')
    data['charts']['audit-calibration']['metrics'][0]['description'] = (
        'Each risk group contains 4,050 or 4,051 rows, ordered by stored predicted default probability. '
        'The two rates describe calibration on this ledger and population.')
    data['charts']['audit-policy']['condition'] = (
        'Count-default cutoff study on 40,508 non-fraud ledger rows, separate from unit-exposure-predicted-lgd-v1. '
        'Quantile cutoffs use stored six-decimal predictions and approve scores at or below each cutoff. '
        'Ties can shift the realized approval share. At the 50% target, full-precision scorecard evaluation changes '
        'one performing case and gives 55.66% accuracy instead of the displayed 55.67%.')

    for row in data['charts']['document-forensics']['rows']:
        if 'proxy' in row['label'].lower() and 'checksum' not in row['label'].lower():
            row['label'] = 'Metadata and layout reference proxy'
    data['charts']['document-forensics']['condition'] = (
        'Document tampering classification. The proxy is a feature-defined metadata/layout comparator, '
        'not a measured claim about a named vendor. F1 and false-positive rates retain their separate denominators; '
        'the document paper defines the scoring contract.')
    data['charts']['adversarial']['condition'] = (
        'Selected attack stages 0, 1, 2, 3, and 5. Recall is the held-out ROC estimate at 1% empirical FPR, '
        'using tied-score blocks and interpolation. Static and adapted detectors share the stage test suite. '
        'A prospectively fixed threshold is evaluated separately for its realized FPR.')
    data['charts']['transfer']['condition'] = (
        'Jurisdiction-specific adapter configurations. Each jurisdiction has a 5,000-case local calibration budget, '
        'separate from adapter fitting and held-out testing. Twelve-month default, duplicate-claim, stacking, and ring '
        'metrics use the distinct units defined by research-methods-v2 in the transfer paper.')
    data['charts']['consortium']['condition'] = (
        'Nested K=1,2,4,8,12 institution views of a fixed reference panel. Task labels use the full authorized panel; '
        'a positive invisible in a smaller view remains a miss. Claim, borrower-window, ring, credit, and privacy-attack '
        'units are distinct. Utility scorecards and the separately specified Gaussian privacy mechanism are not the same experiment.')
    data['charts']['agent-reliability']['condition'] = (
        'Sixteen logical responsibilities within six roles. Tool precision pools correct/attempted invocations; '
        'validity pools passing/emitted outputs; abstention accuracy pools correct/required answer decisions. '
        'The workflow summary uses its event denominators, not an unweighted mean of agent rates.')
    cohorts = data['charts']['cohorts']
    cohorts['condition'] = ('Retrospective chronological holdout. Features stop at each assessment cutoff; labels mature later. '
                             'Business totals are cohort-scoped memberships. Shadow follow-up is censored on November 28, 2026.')
    for metric in cohorts['metrics']:
        if metric['id'] == 'businesses':
            metric['label'] = 'Cohort-scoped business memberships'
            metric['description'] = ('Distinct (cohort_id, tenant_id, borrower_id) memberships within each cohort. '
                                     'The sum is not a cross-cohort deduplicated legal-entity count.')
        elif metric['id'] == 'events':
            metric['label'] = 'Assessment-event records'
            metric['description'] = 'Financial observations in assessment histories; repeated histories count separate assessment-event records.'
    return json.dumps(data, indent=2, ensure_ascii=False) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    updated = reviewed_catalog()
    if args.check:
        if CATALOG.read_text() != updated:
            raise SystemExit('Reviewed chart definitions are stale.')
    else:
        CATALOG.write_text(updated)
    print(('Checked' if args.check else 'Updated') + ' reviewed chart definitions.')


if __name__ == '__main__':
    main()
