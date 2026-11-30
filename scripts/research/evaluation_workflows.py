#!/usr/bin/env python3
"""Execute the generated-record workflow and analyst-effort experiment.

This is an executable evaluation model, not an Insights deployment. All source
documents, fault assignments, reviewer actions and analyst times below are
generated. Existing research borrower IDs select and link cases only. Only
aggregate completed results may be published; records stay under implementation/.
"""
from __future__ import annotations

import argparse
import calendar
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

VERSION = 'workflow-evaluation-model-v1'
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_COHORT = ROOT / 'implementation/research-cohort-evaluations/cohort.jsonl'
DEFAULT_OUT = ROOT / 'implementation/research-cohort-evaluations/workflow'
ARMS = ('comparison', 'candidate')
REVOLVING = {'operating_cashflow_revolver', 'receivables_inventory_line'}
COMMON = ('operating_cash_12m', 'debt_service_12m', 'debt_service_coverage', 'drawn_principal')
CONFIG = {
    'version': VERSION, 'seed': 20261129, 'bootstrap_replicates': 2000,
    'record_origin': 'generated_evaluation_records',
    'scenario_identity': 'One workflow child scenario per selected cohort anchor; facility_id is anchor_facility_id plus -workflow. Financial fixtures are distinct from the facility-path experiment.',
    'product_runtime_executed': False, 'human_review_measured': False,
    'baseline': 'Specified comparison-workflow emulator; not an observed lender process',
    'candidate': 'Specified assisted-workflow emulator; not an executed Insights release',
    'input_generation': 'Hash-determined financial amounts, evidence masks and challenges independent of source credit outcome',
    'bank_history_alignment': 'Monthly records run oldest to newest through the last completed calendar month before the original assessment as_of. Generated observations never use outcome dates.',
    'faults': {
        'duplicate_settlement': 0.065, 'parenthesized_negative_amount': 0.035,
        'short_bank_history': 0.025, 'missing_debt_evidence': 0.02,
        'missing_balance': 0.015, 'persistent_provider_failure': 0.003,
        'transient_candidate_timeout': 0.024, 'persistent_candidate_schema_fault': 0.004,
        'candidate_wrong_entity_cash_fault': 0.004,
        'candidate_false_abstention_fault': 0.006,
        'candidate_unsupported_zero_fault': 0.01,
        'candidate_revolver_reserve_omission_fault': 0.009,
    },
    'generated_review_detection_probability': {'comparison': 0.92, 'candidate': 0.96},
    'review_detection_unit': 'One draw per case and arm. If detected, all incorrect outputs in that case are corrected as a group; no independent per-claim review is assumed.',
    'cash_fault_semantics': 'The candidate_wrong_entity_cash_fault label denotes a 12% supported-cash perturbation proxy. No identity-resolution algorithm or cross-borrower join is executed.',
    'time_model_seconds': {
        'comparison': {'intake': 300, 'financial_review': 1900, 'writeup': 420},
        'candidate': {'intake': 180, 'financial_review': 820, 'writeup': 300},
        'per_correction': 180, 'second_review': 240, 'fallback_review': 2200,
        'retry_handling': 50,
    },
    'time_model_note': 'Activity durations are assumptions. No person was timed. Queue and automated elapsed time are excluded from active time.',
    'materiality': 'Unsupported numeric facts are critical; financial amount error >=5% of a supported nonzero reference is critical; any amount error beyond CAD0.01 against a supported zero reference is critical; DSCR absolute error >=0.10 is critical. Smaller wrong numeric values are noncritical.',
    'score_tolerance': {'cad': 0.01, 'coverage_ratio': 0.000001},
    'success_definition': 'Substantive complete success requires a published value for every required output, all answerable and correct. Correct abstention is separately credited as safe handling, never substantive completion.',
    'inference': 'Two-sided 95% percentile case-resampling intervals, paired by borrower and stratified by generated facility family. Conditional on generated records, fixed emulator and time assumptions; not evidence of product or lender performance.',
    'acceptance': 'No lender acceptance gates are applied or declared passed. The earlier private acceptance proposal remains unapproved.',
}


def dump(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def u(key, label):
    raw = hashlib.sha256(f'{CONFIG["seed"]}:{key}:{label}'.encode()).digest()
    return int.from_bytes(raw[:8], 'big') / 2**64


def money(cents):
    return str((Decimal(cents) / 100).quantize(Decimal('.01')))


def raw_amount(cents, language, parentheses=False):
    value = f'{abs(cents) / 100:,.2f}'
    if language == 'fr':
        value = value.replace(',', ' ').replace('.', ',')
    if cents < 0:
        value = '(' + value + ')' if parentheses else '-' + value
    return value


def parse_amount(value, language, candidate):
    text = value.strip()
    if candidate:
        sign = -1 if text.startswith('(') and text.endswith(')') else 1
        text = text.strip('()').replace('\u00a0', '').replace(' ', '')
        text = text.replace(',', '.') if language == 'fr' else text.replace(',', '')
        return Decimal(text) * sign
    # Deliberately specified comparison behavior: handles the two ordinary
    # numeric formats, but ignores parentheses. This is a controlled challenge,
    # not an assertion that an institution makes this error.
    text = text.strip('()').replace(' ', '')
    text = text.replace(',', '.') if language == 'fr' else text.replace(',', '')
    return Decimal(text)


def make_input(profile):
    key = profile['borrower_id']
    faults = {k: u(key, k) < v for k, v in CONFIG['faults'].items()}
    months = 9 if faults['short_bank_history'] else 12
    annual_cash_cents = annual_debt_cents = 0
    records = []
    base_sales = 10000000 + int(u(key, 'sales') * 55000000)
    cutoff = datetime.fromisoformat(profile['as_of'].replace('Z', '+00:00'))
    cutoff_month = cutoff.year * 12 + cutoff.month - 1
    for month in range(1, months + 1):
        year, month_number = divmod(cutoff_month - months + month - 1, 12)
        month_number += 1
        last_day = calendar.monthrange(year, month_number)[1]
        observed_at = f'{year:04d}-{month_number:02d}-{last_day:02d}T23:59:59Z'
        sales = int(base_sales * (.8 + .4 * u(key, f'season-{month}')))
        expenses = -int(sales * (.66 + .19 * u(key, f'expenses-{month}')))
        debt = -int(base_sales * (.07 + .08 * u(key, f'debt-{month}')))
        annual_cash_cents += sales + expenses
        annual_debt_cents -= debt
        for kind, cents in (('operating', sales), ('operating', expenses), ('debt_payment', debt)):
            event_id = f'{key}:{month:02d}:{len(records)}'
            records.append({'economic_event_id': event_id, 'month_index': month, 'observed_at': observed_at,
                            'kind': kind, 'currency': 'CAD',
                            'amount': raw_amount(cents, profile['language'], faults['parenthesized_negative_amount'])})
    if faults['duplicate_settlement']:
        records.append(dict(records[0]))
    drawn_cents = 5000000 + int(u(key, 'drawn') * 85000000)
    commitment_cents = max(drawn_cents, 10000000 + int(u(key, 'commitment') * 125000000))
    eligible_ar = 20000000 + int(u(key, 'eligible_ar') * 100000000)
    eligible_inventory = 10000000 + int(u(key, 'eligible_inventory') * 50000000)
    reserves = 1000000 + int(u(key, 'reserves') * 12000000)
    bb_supported = profile['evidence_pattern'] != 'bank_only'
    source = {
        'case_id': 'WF-' + key, 'borrower_id': key,
        'source_assessment_id': profile['source_assessment_id'],
        'facility_id': profile['facility_id'] + '-workflow', 'anchor_facility_id': profile['facility_id'],
        'scenario_id': VERSION + '-' + key, 'family': profile['family'],
        'language': profile['language'], 'sector': profile['sector'],
        'evidence_pattern': profile['evidence_pattern'], 'as_of': profile['as_of'],
        'record_origin': 'generated_evaluation_records', 'currency': 'CAD',
        'bank_months': months, 'debt_evidence_supported': not faults['missing_debt_evidence'],
        'balance_supported': not faults['missing_balance'], 'borrowing_base_supported': bb_supported,
        'bank_records': records, 'drawn_principal': money(drawn_cents),
        'commitment': money(commitment_cents), 'eligible_receivables': money(eligible_ar),
        'eligible_inventory': money(eligible_inventory), 'reserve': money(reserves),
        'receivables_advance': '.80', 'inventory_advance': '.50',
        'configuration': VERSION,
    }
    # Independent reference construction uses integer event amounts, not the
    # parser, deduplication or derived-output implementation being evaluated.
    ref = {
        'operating_cash_12m': Decimal(annual_cash_cents) / 100 if months == 12 else None,
        'debt_service_12m': Decimal(annual_debt_cents) / 100 if months == 12 and source['debt_evidence_supported'] else None,
        'drawn_principal': Decimal(drawn_cents) / 100 if source['balance_supported'] else None,
    }
    ref['debt_service_coverage'] = (
        ref['operating_cash_12m'] / ref['debt_service_12m']
        if ref['operating_cash_12m'] is not None and ref['debt_service_12m'] is not None and ref['debt_service_12m'] > 0 else None)
    if profile['family'] in REVOLVING:
        limit = Decimal(commitment_cents) / 100
        if profile['family'] == 'receivables_inventory_line':
            limit = min(limit, max(Decimal(0), (Decimal(eligible_ar) * Decimal('.8')
                       + Decimal(eligible_inventory) * Decimal('.5') - Decimal(reserves)) / 100))
        ref['available_credit'] = max(Decimal(0), limit - Decimal(drawn_cents) / 100)
        if not source['balance_supported'] or (profile['family'] == 'receivables_inventory_line' and not bb_supported):
            ref['available_credit'] = None
    return source, ref, faults


def execute(source, faults, arm):
    candidate = arm == 'candidate'
    attempts = []
    persistent = faults['persistent_provider_failure'] or (candidate and faults['persistent_candidate_schema_fault'])
    transient = candidate and faults['transient_candidate_timeout']
    tries = 3 if persistent else 2 if transient else 1
    for index in range(tries):
        success = not persistent and index == tries - 1
        reason = None if success else ('schema_error' if candidate and faults['persistent_candidate_schema_fault'] else 'provider_timeout')
        attempts.append({'case_id': source['case_id'], 'arm': arm,
                         'attempt_id': f'{source["case_id"]}:{arm}:{index + 1}',
                         'attempt_number': index + 1, 'published': success,
                         'result': 'published' if success else reason,
                         'modeled_elapsed_seconds': 45 + 15 * index if success else 180,
                         'record_origin': 'generated_execution_scenario'})
    elapsed = 0
    for attempt in attempts:
        attempt['virtual_start_seconds'] = elapsed
        elapsed += attempt['modeled_elapsed_seconds']
        attempt['virtual_end_seconds'] = elapsed
    if persistent:
        return None, attempts
    values = defaultdict(Decimal)
    seen = set()
    for event in source['bank_records']:
        if candidate and event['economic_event_id'] in seen:
            continue
        seen.add(event['economic_event_id'])
        values[event['kind']] += parse_amount(event['amount'], source['language'], candidate)
    cash, debt = values['operating'], -values['debt_payment']
    if candidate:
        cash = cash if source['bank_months'] == 12 else None
        debt = debt if source['bank_months'] == 12 and source['debt_evidence_supported'] else None
    else:
        if source['bank_months'] < 12:
            cash *= Decimal(12) / source['bank_months']
            debt *= Decimal(12) / source['bank_months']
        if not source['debt_evidence_supported']:
            debt = Decimal(0)
    drawn = Decimal(source['drawn_principal']) if source['balance_supported'] else None
    out = {'operating_cash_12m': cash, 'debt_service_12m': debt,
           'debt_service_coverage': cash / debt if cash is not None and debt is not None and debt > 0 else None,
           'drawn_principal': drawn}
    if source['family'] in REVOLVING:
        limit = Decimal(source['commitment'])
        supported = drawn is not None
        if source['family'] == 'receivables_inventory_line':
            supported = supported and source['borrowing_base_supported']
            reserve = Decimal(source['reserve'])
            if not candidate or faults['candidate_revolver_reserve_omission_fault']:
                reserve = Decimal(0)
            limit = min(limit, max(Decimal(0), Decimal(source['eligible_receivables']) * Decimal(source['receivables_advance'])
                        + Decimal(source['eligible_inventory']) * Decimal(source['inventory_advance']) - reserve))
        out['available_credit'] = max(Decimal(0), limit - drawn) if drawn is not None and (supported or not candidate) else None
    if candidate:
        if faults['candidate_wrong_entity_cash_fault'] and out['operating_cash_12m'] is not None:
            out['operating_cash_12m'] *= Decimal('1.12')
        if faults['candidate_false_abstention_fault']:
            out['operating_cash_12m'] = None
        if faults['candidate_unsupported_zero_fault']:
            for key, value in out.items():
                if value is None:
                    out[key] = Decimal(0)
    return out, attempts


def annotations(case_id, arm, reference, output, phase='original'):
    scored = []
    for key, expected in reference.items():
        missing = output is None or key not in output
        got = output.get(key) if not missing else None
        supported = expected is not None
        abstained = not missing and got is None
        tolerance = Decimal('.000001') if key == 'debt_service_coverage' else Decimal('.01')
        correct = (not missing and ((not supported and abstained)
                   or (supported and got is not None and abs(got - expected) <= tolerance)))
        critical = False
        if not missing and got is not None and not correct:
            if not supported:
                critical = True
            elif key == 'debt_service_coverage':
                critical = abs(got - expected) >= Decimal('.10')
            else:
                critical = (expected == 0 and abs(got) > tolerance) or (expected != 0 and abs(got - expected) / abs(expected) >= Decimal('.05'))
        scored.append({'case_id': case_id, 'arm': arm, 'phase': phase, 'output_key': key,
                       'answerable': supported, 'missing': missing, 'abstained': abstained,
                       'emitted_numeric_claim': not missing and got is not None,
                       'unsupported_claim': not missing and got is not None and not supported,
                       'correct': correct, 'critical_error': critical,
                       'reference': str(expected) if expected is not None else None,
                       'original_value': str(got) if got is not None else None,
                       'reference_origin': 'independent_integer_generated_truth'})
    return scored


def review(source, reference, output, scored, attempts, arm):
    key = source['borrower_id']
    detected = u(key, 'review_detection:' + arm) < CONFIG['generated_review_detection_probability'][arm]
    corrected = dict(output) if output is not None else None
    errors = [a for a in scored if not a['correct']]
    if detected and errors:
        corrected = dict(output or {})
        for item in errors:
            corrected[item['output_key']] = reference[item['output_key']]
    multiplier = .75 + .50 * u(key, 'case_complexity')
    activities = []
    times = CONFIG['time_model_seconds']
    def activity(name, seconds):
        if seconds:
            activities.append({'case_id': source['case_id'], 'arm': arm,
                               'activity': name, 'modeled_active_seconds': int(round(seconds)),
                               'record_origin': 'modeled_analyst_activity', 'human_measurement': False})
    for name, seconds in times[arm].items():
        activity(name, seconds * multiplier)
    if errors and detected:
        activity('correction', times['per_correction'] * len(errors) * multiplier)
        activity('second_review', times['second_review'])
    if output is None:
        activity('fallback_review', times['fallback_review'] * multiplier)
    if len(attempts) > 1:
        activity('retry_handling', times['retry_handling'] * (len(attempts) - 1))
    queue_seconds = int(600 + 3600 * u(key, 'queue:' + arm))
    offset = sum(a['modeled_elapsed_seconds'] for a in attempts) + queue_seconds
    for row in activities:
        row['virtual_start_seconds'] = offset
        offset += row['modeled_active_seconds']
        row['virtual_end_seconds'] = offset
    return corrected, activities, {'errors_detected': bool(errors and detected),
                                    'corrected_output_count': len(errors) if detected else 0,
                                    'modeled_queue_seconds': queue_seconds,
                                    'virtual_workflow_terminal_seconds': offset}


def counts_for(cases, annotations_all, arm):
    selected = [c for c in cases if c['arm'] == arm]
    original = [a for a in annotations_all if a['arm'] == arm and a['phase'] == 'original']
    final = [a for a in annotations_all if a['arm'] == arm and a['phase'] == 'after_modeled_review']
    def count(items, field): return sum(bool(a[field]) for a in items)
    answerable = count(original, 'answerable')
    unanswerable = len(original) - answerable
    claims = count(original, 'emitted_numeric_claim')
    return {
        'accepted_cases': len(selected),
        'published_original_cases': sum(c['published_original'] for c in selected),
        'missing_output_cases': sum(c['missing_output'] for c in selected),
        'substantive_complete_success_cases': sum(c['substantive_complete_success'] for c in selected),
        'safe_handling_complete_cases': sum(c['safe_handling_complete'] for c in selected),
        'critical_error_cases': sum(c['critical_error'] for c in selected),
        'noncritical_error_cases': sum(c['noncritical_error'] for c in selected),
        'abstaining_cases': sum(c['abstaining'] for c in selected),
        'retried_cases': sum(c['attempts'] > 1 for c in selected),
        'attempts': sum(c['attempts'] for c in selected),
        'required_output_opportunities': len(original),
        'answerable_opportunities': answerable, 'unanswerable_opportunities': unanswerable,
        'correct_answer_count': sum(a['answerable'] and a['correct'] for a in original),
        'correct_answer_coverage': sum(a['answerable'] and a['correct'] for a in original) / answerable,
        'correct_abstention_count': sum(not a['answerable'] and a['correct'] for a in original),
        'correct_abstention_recall': sum(not a['answerable'] and a['correct'] for a in original) / unanswerable if unanswerable else None,
        'emitted_numeric_claims': claims,
        'unsupported_numeric_claims': count(original, 'unsupported_claim'),
        'unsupported_claim_rate': count(original, 'unsupported_claim') / claims if claims else None,
        'after_modeled_review_critical_cases': sum(c['after_review_critical_error'] for c in selected),
        'after_modeled_review_safe_cases': sum(c['after_review_safe_handling'] for c in selected),
        'after_modeled_review_substantive_cases': sum(c['after_review_substantive_success'] for c in selected),
        'mean_modeled_active_minutes': sum(c['modeled_active_seconds'] for c in selected) / len(selected) / 60,
        'p95_modeled_active_minutes': float(np.quantile([c['modeled_active_seconds'] / 60 for c in selected], .95)),
        'total_modeled_active_hours': sum(c['modeled_active_seconds'] for c in selected) / 3600,
    }


def comparison(cases):
    by = defaultdict(dict)
    for c in cases:
        by[c['borrower_id']][c['arm']] = c
    ordered = [by[k] for k in sorted(by)]
    assert all(set(v) == set(ARMS) for v in ordered)
    base = np.array([v['comparison']['modeled_active_seconds'] for v in ordered], dtype=float)
    candidate = np.array([v['candidate']['modeled_active_seconds'] for v in ordered], dtype=float)
    families = np.array([v['candidate']['family'] for v in ordered])
    strata = [np.flatnonzero(families == f) for f in sorted(set(families))]
    safe_delta = np.array([int(v['candidate']['safe_handling_complete']) - int(v['comparison']['safe_handling_complete']) for v in ordered])
    random = np.random.default_rng(CONFIG['seed'])
    reductions, safe_deltas = [], []
    for _ in range(CONFIG['bootstrap_replicates']):
        indices = np.concatenate([random.choice(s, size=len(s), replace=True) for s in strata])
        reductions.append(1 - candidate[indices].mean() / base[indices].mean())
        safe_deltas.append(safe_delta[indices].mean())
    def ci(values): return [float(v) for v in np.quantile(values, [.025, .975], method='linear')]
    return {
        'paired_borrowers': len(ordered),
        'mean_modeled_active_time_reduction': float(1 - candidate.mean() / base.mean()),
        'modeled_time_reduction_case_resampling_interval_95': ci(reductions),
        'safe_handling_difference': float(safe_delta.mean()),
        'safe_handling_difference_case_resampling_interval_95': ci(safe_deltas),
        'bootstrap_replicates': CONFIG['bootstrap_replicates'],
        'bootstrap_seed': CONFIG['seed'],
        'case_resampling_intervals_are_product_performance_intervals': False,
        'time_sensitivity': [{'comparison_multiplier': b, 'candidate_multiplier': c,
                             'modeled_reduction': float(1 - c * candidate.mean() / (b * base.mean()))}
                            for b in (.75, 1., 1.25) for c in (.75, 1., 1.25)],
    }


def serialize_values(values):
    return {key: str(v) if v is not None else None for key, v in values.items()} if values is not None else None


def run(cohort_path=DEFAULT_COHORT, output_dir=DEFAULT_OUT, config=None):
    if config:
        raise ValueError('Change/version the fixed CONFIG explicitly; no result-dependent configuration overrides.')
    cohort_path, output_dir = Path(cohort_path), Path(output_dir)
    profiles = [json.loads(line) for line in cohort_path.read_text().splitlines() if line]
    selected = sorted([p for p in profiles if p['workflow_selected']], key=lambda p: p['borrower_id'])
    assert len(selected) == 6000 and len({p['borrower_id'] for p in selected}) == 6000
    assert sorted(Counter(p['family'] for p in selected).values()) == [1000] * 6
    output_dir.mkdir(parents=True, exist_ok=True)
    streams = {name: (output_dir / (name + '.jsonl')).open('w')
               for name in ('inputs', 'reference_outputs', 'fault_assignments', 'cases', 'attempts', 'annotations', 'review_activities')}
    cases, all_annotations = [], []
    fault_counts = Counter()
    def write(name, value): streams[name].write(dump(value) + '\n')
    try:
        for profile in selected:
            source, reference, faults = make_input(profile)
            fault_counts.update(k for k, v in faults.items() if v)
            write('inputs', source)
            write('reference_outputs', {'case_id': source['case_id'], 'scenario_id': source['scenario_id'], 'expected': serialize_values(reference),
                                       'origin': 'integer_generated_truth_independent_of_candidate_parser'})
            write('fault_assignments', {'case_id': source['case_id'], 'scenario_id': source['scenario_id'], 'flags': faults,
                                        'origin': 'fixed_hash_generated_challenge_assignments'})
            for arm in ARMS:
                output, attempts = execute(source, faults, arm)
                scored = annotations(source['case_id'], arm, reference, output)
                final, activities, review_meta = review(source, reference, output, scored, attempts, arm)
                after = annotations(source['case_id'], arm, reference, final, 'after_modeled_review')
                for row in attempts + scored + after + activities:
                    row['scenario_id'] = source['scenario_id']
                case = {'case_id': source['case_id'], 'borrower_id': source['borrower_id'],
                        'source_assessment_id': source['source_assessment_id'], 'facility_id': source['facility_id'],
                        'anchor_facility_id': source['anchor_facility_id'], 'scenario_id': source['scenario_id'],
                        'family': source['family'], 'language': source['language'], 'sector': source['sector'],
                        'evidence_pattern': source['evidence_pattern'], 'arm': arm,
                        'configuration': VERSION, 'record_origin': 'generated_evaluation_records',
                        'published_original': output is not None, 'output': serialize_values(output),
                        'virtual_accepted_seconds': 0,
                        'virtual_publication_seconds': attempts[-1]['virtual_end_seconds'] if output is not None else None,
                        'after_modeled_review_output': serialize_values(final),
                        'substantive_complete_success': all(a['answerable'] and a['correct'] for a in scored),
                        'safe_handling_complete': all(a['correct'] for a in scored),
                        'missing_output': any(a['missing'] for a in scored),
                        'critical_error': any(a['critical_error'] for a in scored),
                        'noncritical_error': any(not a['correct'] and not a['critical_error'] and not a['missing'] for a in scored),
                        'abstaining': any(a['abstained'] for a in scored),
                        'attempts': len(attempts),
                        'after_review_critical_error': any(a['critical_error'] for a in after),
                        'after_review_safe_handling': all(a['correct'] for a in after),
                        'after_review_substantive_success': all(a['answerable'] and a['correct'] for a in after),
                        'modeled_active_seconds': sum(a['modeled_active_seconds'] for a in activities),
                        **review_meta}
                cases.append(case)
                all_annotations.extend(scored + after)
                write('cases', case)
                for row in attempts: write('attempts', row)
                for row in scored + after: write('annotations', row)
                for row in activities: write('review_activities', row)
    finally:
        for f in streams.values(): f.close()
    summary = {
        'evaluation_id': VERSION, 'status': 'completed_modeled_evaluation',
        'scope': 'Generated financial-evidence workflow child scenarios and assumed analyst activities anchored to existing research borrower identifiers. Their financial fixtures are separate from the facility-path experiment. No product deployment, lender POC, or human timing experiment.',
        'case_borrowers': 6000, 'family_counts': dict(sorted(Counter(p['family'] for p in selected).items())),
        'source_credit_defaults_in_selected_anchors': sum(p['source_default_12m'] for p in selected),
        'source_outcomes_used_to_generate_workflow_errors': False,
        'generated_challenge_assignment_counts': dict(sorted(fault_counts.items())),
        'arms': {arm: counts_for(cases, all_annotations, arm) for arm in ARMS},
        'paired_comparison': comparison(cases),
        'facility_panels': {}, 'language_panels': {}, 'evidence_panels': {},
        'interpretation': [
            'Correctness scores measure the specified emulators against generated integer-ground-truth financial records.',
            'End-to-end means the specified financial-record pipeline; it excludes OCR, language-model reasoning, real product tools and the full Insights release.',
            'Language, sector and evidence attributes are generated strata. French/English number-format parsing is exercised; these results do not validate bilingual document extraction or language understanding.',
            'Controlled source challenges and injected candidate faults are retained in the results, including after-review residual errors.',
            'Time saving is conditional on disclosed activity durations; intervals do not measure uncertainty in those assumptions.',
            'Correct abstention is safe handling but does not become a substantive complete assessment.',
            'The prior institutional acceptance profile is not applied and no institution or product release is approved.',
        ],
    }
    for field, target in [('family', 'facility_panels'), ('language', 'language_panels'), ('evidence_pattern', 'evidence_panels')]:
        for value in sorted({c[field] for c in cases}):
            subset = [c for c in cases if c[field] == value]
            ids = {c['case_id'] for c in subset}
            anns = [a for a in all_annotations if a['case_id'] in ids]
            summary[target][value] = {arm: counts_for(subset, anns, arm) for arm in ARMS}
    (output_dir / 'summary.json').write_text(json.dumps(summary, indent=2, allow_nan=False) + '\n')
    (output_dir / 'configuration.json').write_text(json.dumps(CONFIG, indent=2) + '\n')
    manifest = {'evaluation_id': VERSION, 'executed_at_utc': datetime.now(timezone.utc).isoformat(),
                'scope': summary['scope'], 'source_cohort_sha256': digest(cohort_path),
                'generator_sha256': digest(__file__), 'numpy_version': np.__version__,
                'files': {p.name: {'sha256': digest(p), 'bytes': p.stat().st_size}
                          for p in sorted(output_dir.iterdir()) if p.suffix in ('.json', '.jsonl') and p.name != 'manifest.json'}}
    (output_dir / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return summary


class ModelTests(unittest.TestCase):
    def profile(self):
        return {'borrower_id': 'TEST', 'source_assessment_id': 'TEST-ASSESSMENT', 'facility_id': 'TEST-FACILITY',
                'family': 'working_capital_term', 'language': 'fr', 'sector': 'retail', 'evidence_pattern': 'bank_only', 'as_of': '2025-01-01T00:00:00Z'}

    def test_locale_and_signed_amounts(self):
        self.assertEqual(parse_amount('(1 234,56)', 'fr', True), Decimal('-1234.56'))
        self.assertEqual(parse_amount('-1,234.56', 'en', True), Decimal('-1234.56'))

    def test_candidate_dedup_matches_independent_truth(self):
        p = self.profile(); p['language'] = 'en'
        source, reference, flags = make_input(p)
        flags = dict.fromkeys(flags, False)
        source['bank_records'].append(dict(source['bank_records'][0]))
        out, _ = execute(source, flags, 'candidate')
        self.assertTrue(all(a['correct'] for a in annotations(source['case_id'], 'candidate', reference, out)))

    def test_missing_evidence_stays_unavailable(self):
        source, reference, flags = make_input(self.profile())
        source['debt_evidence_supported'] = False
        reference['debt_service_12m'] = reference['debt_service_coverage'] = None
        flags = dict.fromkeys(flags, False)
        out, _ = execute(source, flags, 'candidate')
        self.assertIsNone(out['debt_service_12m'])
        scored = annotations(source['case_id'], 'candidate', reference, out)
        self.assertTrue(next(a for a in scored if a['output_key'] == 'debt_service_12m')['correct'])

    def test_unsupported_zero_is_critical(self):
        score = annotations('x', 'candidate', {'debt_service_12m': None}, {'debt_service_12m': Decimal(0)})[0]
        self.assertTrue(score['critical_error']); self.assertTrue(score['unsupported_claim'])

    def test_failed_case_not_dropped_and_fallback_counted(self):
        source, reference, flags = make_input(self.profile())
        flags['persistent_provider_failure'] = True
        out, attempts = execute(source, flags, 'candidate')
        scored = annotations(source['case_id'], 'candidate', reference, out)
        _, activities, _ = review(source, reference, out, scored, attempts, 'candidate')
        self.assertIsNone(out); self.assertEqual(len(attempts), 3)
        self.assertTrue(all(a['missing'] and not a['correct'] for a in scored))
        self.assertIn('fallback_review', [a['activity'] for a in activities])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cohort', type=Path, default=DEFAULT_COHORT)
    parser.add_argument('--out', type=Path, default=DEFAULT_OUT)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--test', action='store_true')
    args = parser.parse_args()
    if args.test:
        result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ModelTests))
        raise SystemExit(not result.wasSuccessful())
    if args.check:
        with tempfile.TemporaryDirectory(prefix='amlok-workflow-check-') as folder:
            summary = run(args.cohort, folder)
            for path in Path(folder).iterdir():
                if path.name != 'manifest.json':
                    assert (args.out / path.name).read_bytes() == path.read_bytes(), path.name
        recorded = json.loads((args.out / 'manifest.json').read_text())
        assert recorded['generator_sha256'] == digest(__file__)
        assert recorded['source_cohort_sha256'] == digest(args.cohort)
        for name, meta in recorded['files'].items():
            assert digest(args.out / name) == meta['sha256'], name
    else:
        summary = run(args.cohort, args.out)
    print(json.dumps({'status': summary['status'], 'cases': summary['case_borrowers'],
                      'arms': summary['arms'], 'time_comparison': summary['paired_comparison'], 'check_only': args.check}, indent=2))


if __name__ == '__main__':
    main()
