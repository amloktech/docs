#!/usr/bin/env python3
"""Construct a deterministic modeled-evaluation cohort without altering source deals."""
import argparse
import csv
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = ROOT / 'implementation/research-cohort-evaluations'
FAMILIES = ['working_capital_term', 'equipment_term', 'business_acquisition_term',
            'operating_cashflow_revolver', 'receivables_inventory_line',
            'owner_occupied_commercial_property']
SECTORS = ['manufacturing', 'wholesale', 'retail', 'professional_services']
VERSION = 'cohort-evaluation-model-v1'


def number(key, purpose):
    return int.from_bytes(hashlib.sha256((VERSION + '|' + key + '|' + purpose).encode()).digest()[:8], 'big')


def build():
    canonical = json.loads((ROOT / 'data/research-credit-results.json').read_text())
    source = ROOT / canonical['source']['ledger']
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    expected = canonical['source'].get('ledger_sha256')
    if expected is None:
        expected = '6ec2437b9ebbd1b3e8934560c9cf63f1059ab01ad42f96ffd932a4ffbeb18589'
    assert digest == expected, 'The original deal ledger must remain unchanged.'
    by_borrower = {}
    eligible = fraud = 0
    with source.open(newline='') as handle:
        for row in csv.DictReader(handle):
            if int(float(row['y_fraud_confirmed'])):
                fraud += 1
                continue
            eligible += 1
            key = row['entity_token']
            previous = by_borrower.get(key)
            if previous is None or (row['as_of_ts'], row['assessment_token']) < (previous['as_of_ts'], previous['assessment_token']):
                by_borrower[key] = row
    ordered = sorted(by_borrower, key=lambda key: (number(key, 'sample-order'), key))
    family_counts = {family: 0 for family in FAMILIES}
    profiles = []
    for index, key in enumerate(ordered):
        source_row = by_borrower[key]
        family = FAMILIES[index % len(FAMILIES)]
        family_counts[family] += 1
        event_day = 1 + number(key, 'event-day') % 365 if int(float(source_row['y_credit_default_12m'])) else None
        start = datetime.fromisoformat(source_row['as_of_ts'].replace('Z', '+00:00'))
        maturity = datetime.fromisoformat(source_row['outcome_maturity_ts'].replace('Z', '+00:00'))
        assert maturity - start == timedelta(days=365)
        event_at = (start + timedelta(days=event_day)).isoformat().replace('+00:00', 'Z') if event_day else None
        profiles.append({
            'borrower_id': key, 'source_assessment_id': source_row['assessment_token'],
            'source_pd': float(source_row['pred_pd_monogam24d']),
            'source_default_12m': int(float(source_row['y_credit_default_12m'])),
            'source_predicted_lgd': float(source_row['pred_lgd_hurdle_beta']),
            'source_health_scores': {k: float(v) for k, v in source_row.items() if k.startswith('S_')},
            'as_of': source_row['as_of_ts'], 'maturity': source_row['outcome_maturity_ts'],
            'region': source_row['province_cd'], 'lender_segment': source_row['lender_segment_id'],
            'source_evidence_tier': source_row['evidence_tier'],
            'facility_id': 'FAC_' + hashlib.sha256((key + '|facility').encode()).hexdigest()[:16],
            'family': family, 'language': 'fr' if number(key, 'language') % 2 else 'en',
            'sector': SECTORS[number(key, 'sector') % len(SECTORS)],
            'evidence_pattern': 'bank_only' if number(key, 'evidence') % 2 else 'richer_sources',
            'business_age_months': 24 + number(key, 'business-age') % 217,
            'generated_event_day': event_day, 'generated_event_at': event_at,
            'workflow_selected': family_counts[family] <= 1000,
            'record_origin': {
                'source': ['borrower_id', 'source_assessment_id', 'source_pd', 'source_default_12m',
                           'source_predicted_lgd', 'source_health_scores', 'as_of', 'maturity',
                           'region', 'lender_segment', 'source_evidence_tier'],
                'generated': ['facility_id', 'family', 'language', 'sector', 'evidence_pattern',
                              'business_age_months', 'generated_event_day', 'generated_event_at'],
                'derived': ['workflow_selected'],
            },
        })
    assert len(profiles) == 28732 and eligible == 40508 and fraud == 742
    selected = [p for p in profiles if p['workflow_selected']]
    assert len(selected) == 6000
    for family in FAMILIES:
        assert sum(p['family'] == family for p in selected) == 1000
    content = ''.join(json.dumps(p, sort_keys=True, separators=(',', ':')) + '\n' for p in profiles)
    manifest = {
        'version': VERSION, 'study_type': 'completed_computational_scenario_evaluation',
        'source_path': str(source.relative_to(ROOT)), 'source_sha256': digest,
        'cohort_sha256': hashlib.sha256(content.encode()).hexdigest(),
        'source_assessments': eligible + fraud, 'credit_assessments': eligible,
        'excluded_fraud_assessments': fraud, 'index_borrowers': len(profiles),
        'selection': 'Earliest non-fraud assessment per borrower; timestamp then assessment ID; label-independent deterministic order.',
        'generated_assignment': 'Cycle six facility families through SHA-256 borrower ordering; other generated attributes use separate hash domains. This is an authored scenario mix, not an observed portfolio mix.',
        'source_index_defaults': sum(p['source_default_12m'] for p in profiles),
        'facility_counts': family_counts,
        'workflow_and_facility_borrowers': len(selected),
        'workflow_and_facility_defaults': sum(p['source_default_12m'] for p in selected),
        'workflow_selection': 'First 1,000 ordered borrowers in each generated family; paired candidate and comparator cases.',
        'generated_event_rule': 'For each source-positive index row assign one day in 1..365 by a separate hash; source-negative rows retain no default event. Generated dates are not observed dates.',
        'actual_insights_release': None, 'actual_signal_release': None,
        'actual_human_review_observations': False, 'institution_approval': None,
        'interpretation': 'Evaluates specified executable models on generated records anchored to existing scores/outcomes. Does not establish product deployment performance, human productivity or lender acceptance.',
    }
    return content, manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=DEFAULT_OUT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    content, manifest = build()
    encoded = json.dumps(manifest, indent=2) + '\n'
    if args.check:
        assert (args.out / 'cohort.jsonl').read_text() == content
        assert (args.out / 'cohort-manifest.json').read_text() == encoded
    else:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / 'cohort.jsonl').write_text(content)
        (args.out / 'cohort-manifest.json').write_text(encoded)
    print(json.dumps({k: manifest[k] for k in ['index_borrowers', 'source_index_defaults', 'workflow_and_facility_borrowers', 'workflow_and_facility_defaults', 'cohort_sha256']}, indent=2))


if __name__ == '__main__':
    main()
