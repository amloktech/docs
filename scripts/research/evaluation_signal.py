#!/usr/bin/env python3
"""Execute a modeled monitoring evaluation anchored to retained research deals.

This generates conditional financial trajectories, event dates (from the shared
cohort), source outages, publication behavior and review effort. It executes two
small frozen detectors, not the AMLOK Signal product. No institution approved the
assumptions. Every generated record remains in the private output directory.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
import statistics

import numpy as np

VERSION = 'modeled-monitoring-v1'
CONFIG = {
    'version': VERSION,
    'record_origin': 'generated_scenario_records_anchored_to_research_deals',
    'execution_scope': 'Two deterministic monitoring emulators; no product runtime or institution workflow is executed.',
    'event_date_source': 'Shared generated_event_day and generated_event_at; original twelve-month default labels are preserved.',
    'history_generation': 'Deterioration trajectories are generated conditional on the fixed default labels. This is a designed scenario, not an empirical test of predicting unknown outcomes.',
    'seed_namespace': 'signal-cohort-scenario-v1',
    'observations_every_days': 7,
    'followup_days': 365,
    'last_publication_day': 275,
    'warning_window_days': 90,
    'timely_warning_days': 14,
    'episode_rule': 'First publication is the anchor. Repeated alerts before anchor + 90 days do not reset it; the first later published alert opens a new episode.',
    'candidate': {'score': '0.45*cashflow_drop + 0.30*max(0,1.5-debt_service_coverage)/1.5 + 0.25*liquidity_drop', 'threshold': 0.39},
    'baseline': {'rule': 'cashflow_drop >= 0.55 and debt_service_coverage < 1.05'},
    'deterioration_warning_fraction': 0.84,
    'deterioration_onset_lead_days': [14, 84],
    'transient_stress_probability': 0.15,
    'transient_stress_center_day': [20, 320],
    'transient_stress_half_width_days': [14, 42],
    'fully_unsupported_probability': 0.025,
    'first_outage_probability': 0.32,
    'first_outage_length_days': [3, 20],
    'second_outage_probability': 0.10,
    'second_outage_length_days': [2, 14],
    'provider_latency_minutes': [20, 2820],
    'publication_latency_minutes': [2, 20],
    'retry_probability': 0.02,
    'retry_additional_minutes': 45,
    'failed_publication_probability': 0.004,
    'review_time_assumption': {'candidate_new_episode_minutes': [8, 18], 'baseline_new_episode_minutes': [12, 24], 'repeat_triage_minutes': [0.5, 2.5], 'queue_minutes': [30, 720]},
    'review_scope': 'Generated per-notification activity and queue times; not human-measured effort or a staffed queue simulation.',
    'exposure': 'Alert exposure is elapsed observed time from day 0 to the earlier of first event or day 275. Full outcome at-risk time separately ends at first event or day 365. Days / 365.25 gives borrower-years.',
    'bootstrap': {'replicates': 2000, 'seed': 2026112917, 'unit': 'one anchored borrower', 'interpretation': 'Pointwise percentile intervals conditional on this generated scenario and selected cohort; excludes uncertainty in the generation assumptions, product execution and institution transfer.'},
    'institution_approval': None,
    'release_binding': None,
}


def uniform(key, tag):
    raw = hashlib.sha256(f"{CONFIG['seed_namespace']}|{key}|{tag}".encode()).digest()
    return int.from_bytes(raw[:8], 'big') / 2**64


def iso_day(start, day):
    return (datetime.fromisoformat(start.replace('Z', '+00:00')) + timedelta(days=day)).isoformat(timespec='seconds').replace('+00:00', 'Z')


def json_line(handle, value):
    handle.write(json.dumps({'scenario_id': VERSION, **value}, separators=(',', ':'), allow_nan=False) + '\n')


def output_records(path):
    return io.TextIOWrapper(gzip.GzipFile(filename=str(path), mode='wb', compresslevel=1, mtime=0), encoding='utf-8')


def records(path):
    opener = gzip.open if str(path).endswith('.gz') else open
    with opener(path, 'rt') as handle:
        for line in handle:
            yield json.loads(line)


def merged_intervals(intervals, end):
    merged = []
    for a, b in sorted((max(0, a), min(end, b)) for a, b in intervals if a < end):
        if b <= a:
            continue
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return merged


def outage_intervals(key, end):
    if uniform(key, 'no_support') < CONFIG['fully_unsupported_probability']:
        return [[0, end]]
    result = []
    if uniform(key, 'outage_a') < CONFIG['first_outage_probability']:
        start = int(335 * uniform(key, 'outage_a_start'))
        result.append([start, start + 3 + int(18 * uniform(key, 'outage_a_length'))])
    if uniform(key, 'outage_b') < CONFIG['second_outage_probability']:
        start = int(335 * uniform(key, 'outage_b_start'))
        result.append([start, start + 2 + int(13 * uniform(key, 'outage_b_length'))])
    return merged_intervals(result, end)


def partition_intervals(outages, end):
    intervals, previous = [], 0
    for a, b in outages:
        if previous < a:
            intervals.append((previous, a, True))
        intervals.append((a, b, False))
        previous = b
    if previous < end:
        intervals.append((previous, end, True))
    return intervals


def generated_observations(case, outages):
    """Generate inputs; outcomes are not passed to either detector below."""
    key, event = case['borrower_id'], case['generated_event_day']
    end = event if event is not None else 365
    visible_deterioration = uniform(key, 'warning_visible') < CONFIG['deterioration_warning_fraction']
    lead = 14 + int(71 * uniform(key, 'warning_lead'))
    transient = uniform(key, 'transient') < CONFIG['transient_stress_probability']
    center = 20 + 300 * uniform(key, 'transient_center')
    width = 14 + 28 * uniform(key, 'transient_width')
    amplitude = 0.55 + 0.35 * uniform(key, 'transient_amplitude')
    for day in range(0, 365, CONFIG['observations_every_days']):
        if day >= end:
            break
        lag = 20 + 2800 * uniform(key, f'provider_latency:{day}')
        available = day + lag / 1440
        supported = not any(a <= available < b for a, b in outages)
        in_scope = available < end
        stress = amplitude * max(0, 1 - abs(day - center) / width) if transient else 0
        if event is not None and visible_deterioration and day >= event - lead:
            stress = max(stress, 0.25 + 0.70 * min(1, (day - (event - lead)) / lead))
        noise = uniform(key, f'financial_noise:{day}')
        financial = None
        if supported:
            financial = {
                'cashflow_drop': round(min(1, 0.04 + 0.15 * noise + 0.75 * stress), 6),
                'debt_service_coverage': round(max(0.15, 1.8 - 0.5 * case['source_pd'] - 1.2 * stress - 0.1 * noise), 6),
                'liquidity_drop': round(min(1, 0.03 + 0.15 * noise + 0.8 * stress), 6),
            }
        yield {'observation_id': f'{key}:OBS:{day}', 'borrower_id': key,
               'economic_day': day, 'economic_at': iso_day(case['as_of'], day),
               'available_day': round(available, 9), 'available_at': iso_day(case['as_of'], available),
               'supported': supported, 'eligible_when_available': in_scope,
               'financial': financial, 'origin': 'generated'}


def detector(observations, key, start, variant):
    """Only observed financial values and availability enter threshold decisions."""
    alerts, counters = [], Counter()
    anchor, episode_number = None, 0
    for obs in sorted(observations, key=lambda value: value['available_day']):
        counters['batches'] += 1
        if not obs['eligible_when_available']:
            counters['after_known_exit'] += 1
            continue
        if obs['available_day'] > CONFIG['last_publication_day']:
            counters['after_issuance_window'] += 1
            continue
        counters['issuance_batches'] += 1
        if not obs['supported']:
            counters['unsupported_abstentions'] += 1
            continue
        financial = obs['financial']
        candidate_score = 0.45 * financial['cashflow_drop'] + 0.30 * max(0, 1.5 - financial['debt_service_coverage']) / 1.5 + 0.25 * financial['liquidity_drop']
        crossing = (candidate_score >= CONFIG['candidate']['threshold']) if variant == 'candidate' else (
            financial['cashflow_drop'] >= 0.55 and financial['debt_service_coverage'] < 1.05)
        if not crossing:
            counters['below_threshold'] += 1
            continue
        counters['threshold_crossings'] += 1
        tag = f"{variant}:{obs['observation_id']}"
        retry = uniform(key, 'retry:' + tag) < CONFIG['retry_probability']
        publication = obs['available_day'] + (2 + 18 * uniform(key, 'publication:' + tag)
                                               + (45 if retry else 0)) / 1440
        failure = uniform(key, 'failed:' + tag) < CONFIG['failed_publication_probability']
        status = 'failed_publication' if failure else ('publication_window_closed' if publication > 275 else 'published')
        new_episode = False
        if status == 'published':
            if anchor is None or publication >= anchor + CONFIG['warning_window_days']:
                anchor, episode_number, new_episode = publication, episode_number + 1, True
            counters['published_notifications'] += 1
        else:
            counters[status] += 1
        if retry:
            counters['retried_threshold_crossings'] += 1
        alerts.append({'alert_id': f'{tag}:ALERT', 'borrower_id': key, 'variant': variant,
                       'observation_id': obs['observation_id'], 'evidence_available_day': obs['available_day'],
                       'threshold_score': round(candidate_score, 9) if variant == 'candidate' else None,
                       'status': status, 'retry_count': int(retry),
                       'publication_day': round(publication, 9) if status == 'published' else None,
                       'publication_at': iso_day(start, publication) if status == 'published' else None,
                       'episode_id': f'{key}:{variant}:EP:{episode_number}' if status == 'published' else None,
                       'episode_anchor_day': round(anchor, 9) if status == 'published' else None,
                       'new_episode': new_episode, 'origin': 'generated_execution_of_frozen_emulator'})
    return alerts, dict(counters)


def review_record(alert, start):
    key, tag = alert['borrower_id'], alert['alert_id']
    new = alert['new_episode']
    if not new:
        minutes = 0.5 + 2 * uniform(key, 'review:' + tag)
    elif alert['variant'] == 'candidate':
        minutes = 8 + 10 * uniform(key, 'review:' + tag)
    else:
        minutes = 12 + 12 * uniform(key, 'review:' + tag)
    queue = 30 + 690 * uniform(key, 'queue:' + tag)
    start_day = alert['publication_day'] + queue / 1440
    return {'activity_id': tag + ':REVIEW', 'alert_id': tag, 'borrower_id': key,
            'variant': alert['variant'], 'episode_id': alert['episode_id'],
            'activity_kind': 'episode_review' if new else 'repeat_triage',
            'modeled_active_minutes': round(minutes, 6), 'modeled_queue_minutes': round(queue, 6),
            'review_started_day': round(start_day, 9), 'review_started_at': iso_day(start, start_day),
            'review_completed_day': round(start_day + minutes / 1440, 9),
            'origin': 'modeled_effort_not_measured_analyst_time'}


def generate(cohort, out):
    names = ['observations', 'observation-intervals', 'outcomes', 'alerts', 'reviews', 'detector-runs']
    handles = {name: output_records(out / (name + '.jsonl.gz')) for name in names}
    counts = Counter()
    try:
        for case in cohort:
            key, event = case['borrower_id'], case['generated_event_day']
            assert bool(case['source_default_12m']) == (event is not None)
            assert event is None or 1 <= event <= 365
            if event is not None:
                assert iso_day(case['as_of'], event) == case['generated_event_at']
            assert iso_day(case['as_of'], 365) == case['maturity']
            end = event if event is not None else 365
            outages = outage_intervals(key, end)
            outcome = {'borrower_id': key, 'source_assessment_id': case['source_assessment_id'],
                       'anchor_facility_id': case['facility_id'], 'signal_variant_id': case['facility_id'] + '-signal',
                       'source_default_12m': case['source_default_12m'], 'event_day': event,
                       'event_at': case['generated_event_at'], 'followup_end_day': 365,
                       'followup_end_at': case['maturity'], 'event_date_origin': 'generated',
                       'default_label_origin': 'source', 'outcome_observed': True,
                       'family': case['family'], 'language': case['language'],
                       'evidence_pattern': case['evidence_pattern'], 'region': case['region']}
            json_line(handles['outcomes'], outcome); counts['outcomes'] += 1
            for a, b, supported in partition_intervals(outages, end):
                json_line(handles['observation-intervals'], {'borrower_id': key, 'start_day': a, 'end_day': b,
                          'start_at': iso_day(case['as_of'], a), 'end_at': iso_day(case['as_of'], b),
                          'observed': True, 'eligible': True, 'supported': supported,
                          'reason': 'available' if supported else 'generated_source_outage', 'origin': 'generated'})
                counts['observation_intervals'] += 1
            observations = list(generated_observations(case, outages))
            for obs in observations:
                json_line(handles['observations'], obs); counts['observations'] += 1
            for variant in ['candidate', 'baseline']:
                alerts, run_counts = detector(observations, key, case['as_of'], variant)
                json_line(handles['detector-runs'], {'borrower_id': key, 'variant': variant,
                          'configuration': VERSION + ':' + variant, 'counts': run_counts})
                counts['detector_runs'] += 1
                for alert in alerts:
                    json_line(handles['alerts'], alert); counts['alerts'] += 1
                    if alert['status'] == 'published':
                        json_line(handles['reviews'], review_record(alert, case['as_of'])); counts['reviews'] += 1
    finally:
        for handle in handles.values():
            handle.close()
    return dict(counts)


def classify_episode(anchor, outcome):
    event = outcome['event_day']
    if event is not None and 0 < event - anchor <= 90:
        return 'event_matched'
    if outcome['outcome_observed'] and outcome['followup_end_day'] >= anchor + 90:
        return 'false'
    return 'unresolved'


def safe_ratio(n, d):
    return n / d if d else None


def quantiles(values):
    if not values:
        return {'n': 0, 'min': None, 'p25': None, 'median': None, 'p75': None, 'p95': None, 'max': None}
    a = np.array(values, dtype=float)
    q = np.quantile(a, [0, .25, .5, .75, .95, 1])
    return dict(zip(['n', 'min', 'p25', 'median', 'p75', 'p95', 'max'], [len(values)] + [float(v) for v in q]))


def evaluate(out):
    """Score persisted records independently of financial trajectory generation."""
    outcomes = {r['borrower_id']: r for r in records(out / 'outcomes.jsonl.gz')}
    intervals = defaultdict(list)
    for r in records(out / 'observation-intervals.jsonl.gz'):
        intervals[r['borrower_id']].append(r)
    counts = defaultdict(Counter)
    alerts = defaultdict(list)
    for r in records(out / 'alerts.jsonl.gz'):
        counts[r['variant']][r['status']] += 1
        counts[r['variant']]['retries'] += r['retry_count']
        if r['status'] == 'published':
            assert r['publication_day'] >= r['evidence_available_day']
            assert r['publication_day'] <= 275
            alerts[(r['borrower_id'], r['variant'])].append(r)
    reviews = {}
    for r in records(out / 'reviews.jsonl.gz'):
        assert r['alert_id'] not in reviews
        reviews[r['alert_id']] = r
    run_counts = defaultdict(Counter)
    for r in records(out / 'detector-runs.jsonl.gz'):
        run_counts[r['variant']].update(r['counts'])
    per_borrower, episode_rows = [], []
    lead = defaultdict(list)
    missed = defaultdict(Counter)
    episode_review, repeat_review, queue = defaultdict(list), defaultdict(list), defaultdict(list)
    for key, outcome in outcomes.items():
        end = outcome['event_day'] if outcome['event_day'] is not None else 365
        observed_days, supported_days, previous = 0, 0, 0
        for interval in sorted(intervals[key], key=lambda x: x['start_day']):
            a, b = interval['start_day'], interval['end_day']
            assert a == previous and b > a and b <= end
            previous = b
            duration = max(0, min(275, b) - min(275, a))
            observed_days += duration
            supported_days += duration * interval['supported']
        assert previous == end
        assert observed_days == min(275, end)
        row = {'borrower_id': key, 'family': outcome['family'], 'event': int(outcome['event_day'] is not None),
               'full_at_risk_days': end, 'observed_days': observed_days, 'supported_days': supported_days}
        for variant in ['candidate', 'baseline']:
            borrower_alerts = sorted(alerts[(key, variant)], key=lambda x: x['publication_day'])
            groups = []
            ineligible_publications = 0
            for alert in borrower_alerts:
                if alert['publication_day'] >= end:
                    ineligible_publications += 1
                    continue
                if not groups or alert['publication_day'] >= groups[-1][0]['publication_day'] + 90:
                    groups.append([alert])
                else:
                    groups[-1].append(alert)
            true_count = false_count = unresolved = 0
            matched_anchors, matched_reviews = [], []
            for group in groups:
                first = group[0]
                anchor, episode_id = first['publication_day'], first['episode_id']
                assert first['new_episode'] and first['episode_anchor_day'] == anchor
                assert all(a['episode_id'] == episode_id and a['episode_anchor_day'] == anchor for a in group)
                assert all(not a['new_episode'] for a in group[1:])
                disposition = classify_episode(anchor, outcome)
                true_count += disposition == 'event_matched'
                false_count += disposition == 'false'
                unresolved += disposition == 'unresolved'
                if disposition == 'event_matched':
                    matched_anchors.append(anchor)
                    matched_reviews.append(reviews[first['alert_id']]['review_completed_day'])
                episode_rows.append({'borrower_id': key, 'variant': variant, 'episode_id': episode_id,
                    'anchor_day': anchor, 'raw_notification_count': len(group), 'classification': disposition,
                    'event_day': outcome['event_day'], 'lead_days': outcome['event_day'] - anchor if disposition == 'event_matched' else None,
                    'review_completed_day': reviews[first['alert_id']]['review_completed_day'],
                    'active_review_minutes': sum(reviews[a['alert_id']]['modeled_active_minutes'] for a in group)})
            detected = bool(matched_anchors)
            lead_days = outcome['event_day'] - min(matched_anchors) if detected else None
            timely = int(detected and lead_days >= 14)
            reviewed_timely = int(detected and outcome['event_day'] - min(matched_reviews) >= 14)
            if detected:
                lead[variant].append(lead_days)
            elif outcome['event_day'] is not None:
                if supported_days == 0:
                    reason = 'no_supported_monitoring_time'
                elif outcome['event_day'] <= 7:
                    reason = 'event_within_first_week'
                elif outcome['event_day'] > 275:
                    reason = 'late_event_after_issuance_window'
                else:
                    reason = 'no_qualifying_published_warning'
                missed[variant][reason] += 1
            work = 0
            for alert in borrower_alerts:
                review = reviews[alert['alert_id']]
                work += review['modeled_active_minutes']
                (episode_review if alert['new_episode'] else repeat_review)[variant].append(review['modeled_active_minutes'])
                queue[variant].append(review['modeled_queue_minutes'])
            row.update({variant + '_detected': int(detected), variant + '_timely': timely,
                        variant + '_reviewed_timely': reviewed_timely, variant + '_episodes': len(groups),
                        variant + '_true_episodes': true_count, variant + '_false_episodes': false_count,
                        variant + '_unresolved_episodes': unresolved, variant + '_notifications': len(borrower_alerts),
                        variant + '_post_event_publications': ineligible_publications,
                        variant + '_review_minutes': round(work, 6)})
        per_borrower.append(row)
    with output_records(out / 'episode-scoring.jsonl.gz') as handle:
        for row in episode_rows:
            json_line(handle, row)
    with output_records(out / 'borrower-scoring.jsonl.gz') as handle:
        for row in per_borrower:
            json_line(handle, row)

    def aggregate(rows):
        sums = {k: sum(r[k] for r in rows) for k in rows[0] if k not in ('borrower_id', 'family')}
        n, events = len(rows), sums['event']
        result = {'borrowers': n, 'events': events, 'unknown_outcomes': 0,
                  'full_outcome_at_risk_days': sums['full_at_risk_days'],
                  'alert_issuance_observed_days': sums['observed_days'],
                  'alert_issuance_supported_days': sums['supported_days'],
                  'alert_issuance_borrower_years': sums['observed_days'] / 365.25,
                  'supported_time_fraction': safe_ratio(sums['supported_days'], sums['observed_days'])}
        for variant in ['candidate', 'baseline']:
            get = lambda key: sums[variant + '_' + key]
            result[variant] = {
                'detected_events': get('detected'), 'missed_events': events - get('detected'),
                'all_event_detection_fraction': safe_ratio(get('detected'), events),
                'timely_14_day_events': get('timely'), 'all_event_14_day_detection_fraction': safe_ratio(get('timely'), events),
                'review_completed_14_days_before_event': get('reviewed_timely'),
                'all_event_reviewed_14_day_fraction': safe_ratio(get('reviewed_timely'), events),
                'episodes': get('episodes'), 'event_matched_episodes': get('true_episodes'),
                'false_episodes': get('false_episodes'), 'unresolved_episodes': get('unresolved_episodes'),
                'episode_precision': safe_ratio(get('true_episodes'), get('true_episodes') + get('false_episodes')),
                'false_episodes_per_borrower_year': safe_ratio(get('false_episodes'), sums['observed_days'] / 365.25),
                'published_notifications': get('notifications'), 'modeled_total_review_minutes': get('review_minutes'),
                'ineligible_post_event_publications': get('post_event_publications'),
                'modeled_review_minutes_per_borrower_year': safe_ratio(get('review_minutes'), sums['observed_days'] / 365.25),
            }
        result['paired_difference'] = {
            'all_event_detection_fraction': result['candidate']['all_event_detection_fraction'] - result['baseline']['all_event_detection_fraction'] if events else None,
            'all_event_14_day_detection_fraction': result['candidate']['all_event_14_day_detection_fraction'] - result['baseline']['all_event_14_day_detection_fraction'] if events else None,
            'false_episodes_per_borrower_year': result['candidate']['false_episodes_per_borrower_year'] - result['baseline']['false_episodes_per_borrower_year'],
            'modeled_review_minutes_per_borrower_year': result['candidate']['modeled_review_minutes_per_borrower_year'] - result['baseline']['modeled_review_minutes_per_borrower_year'],
        }
        return result

    overall = aggregate(per_borrower)
    by_family = {family: aggregate([r for r in per_borrower if r['family'] == family]) for family in sorted({r['family'] for r in per_borrower})}
    for variant in ['candidate', 'baseline']:
        overall[variant].update({'detected_event_lead_days': quantiles(lead[variant]),
            'missed_event_descriptive_categories': dict(missed[variant]),
            'new_episode_review_minutes': quantiles(episode_review[variant]),
            'repeat_triage_minutes': quantiles(repeat_review[variant]), 'queue_minutes': quantiles(queue[variant]),
            'threshold_and_publication_counts': dict(counts[variant]), 'detector_counts': dict(run_counts[variant])})
        assert overall[variant]['detected_events'] + sum(missed[variant].values()) == overall['events']
        assert overall[variant]['unresolved_episodes'] == 0
        assert overall[variant]['published_notifications'] == len([r for r in reviews.values() if r['variant'] == variant])
    return {'evaluation_id': VERSION, 'study_type': 'completed_modeled_monitoring_experiment',
            'interpretation': CONFIG['execution_scope'], 'configuration': CONFIG,
            'record_relationship': 'Signal-specific generated histories share borrower, source assessment, source default label and generated event date with the cohort anchor. They are a distinct scenario variant from workflow or facility financial fixtures; anchor_facility_id is not a claim of one measured financial history.',
            'overall': overall, 'facility_panels': by_family,
            'conditional_bootstrap_intervals': bootstrap(per_borrower),
            'limitations': [
                'Original source outcomes and index identities are retained; event dates, financial histories, outages, publication and review times are generated.',
                'Histories were generated conditional on the outcome labels, so detection accuracy describes this designed signal-generation scenario, not empirical prospective predictive performance.',
                'Alerts stop at day 275 so every episode has 90 days of follow-up by day 365. All 365-day events remain in sensitivity denominators, including early and late events.',
                'Miss categories are mutually exclusive descriptive timing/support categories, not independently established causal explanations.',
                'Generated facility labels define scenario panels; they do not recover the original deals\' facility distribution.',
                'The publication and review timelines are modeled; the experiment does not measure real Signal latency, human effort, staffing capacity, intervention effects or prevented losses.',
                'A publication after the first event is ineligible as advance warning. It remains in notification and review-work totals, with its count reported separately.',
                'No product-release, bank pilot or institutional acceptance is established by this experiment.'
            ]}


def bootstrap(rows):
    keys = ['event', 'observed_days', 'supported_days', 'candidate_detected', 'baseline_detected',
            'candidate_timely', 'baseline_timely', 'candidate_false_episodes', 'baseline_false_episodes',
            'candidate_review_minutes', 'baseline_review_minutes']
    matrix = np.array([[r[key] for key in keys] for r in rows], dtype=float)
    rng = np.random.default_rng(CONFIG['bootstrap']['seed'])
    draws = defaultdict(list)
    for _ in range(CONFIG['bootstrap']['replicates']):
        a = matrix[rng.integers(0, len(rows), len(rows))].sum(axis=0)
        e, years = a[0], a[1] / 365.25
        if not e or not years:
            continue
        values = {
            'supported_time_fraction': a[2] / a[1],
            'candidate_detection': a[3] / e, 'baseline_detection': a[4] / e,
            'paired_detection_difference': (a[3] - a[4]) / e,
            'candidate_timely14': a[5] / e, 'baseline_timely14': a[6] / e,
            'paired_timely14_difference': (a[5] - a[6]) / e,
            'candidate_false_per_borrower_year': a[7] / years,
            'baseline_false_per_borrower_year': a[8] / years,
            'paired_false_rate_difference': (a[7] - a[8]) / years,
            'candidate_modeled_review_minutes_per_borrower_year': a[9] / years,
            'baseline_modeled_review_minutes_per_borrower_year': a[10] / years,
            'paired_modeled_review_minutes_difference': (a[9] - a[10]) / years,
        }
        for key, value in values.items():
            draws[key].append(value)
    result = {'method': CONFIG['bootstrap'], 'interval_level': .95, 'metrics': {}}
    for key, samples in draws.items():
        limits = np.quantile(samples, [.025, .975])
        result['metrics'][key] = {'lower': float(limits[0]), 'upper': float(limits[1]),
                                  'valid_replicates': len(samples), 'degenerate': len(set(samples)) == 1}
    return result


def self_test():
    # Partition and exposure boundaries; an overlapping outage counts once.
    assert merged_intervals([[2, 5], [4, 8], [9, 13]], 10) == [[2, 8], [9, 10]]
    assert partition_intervals([[2, 8], [9, 10]], 10) == [(0, 2, True), (2, 8, False), (8, 9, True), (9, 10, False)]
    # Positive lead is mandatory; horizons are anchor based and unknown is not false.
    assert classify_episode(1, {'event_day': 91, 'outcome_observed': True, 'followup_end_day': 365}) == 'event_matched'
    assert classify_episode(1, {'event_day': 1, 'outcome_observed': True, 'followup_end_day': 365}) == 'false'
    assert classify_episode(1, {'event_day': 92, 'outcome_observed': True, 'followup_end_day': 365}) == 'false'
    assert classify_episode(275, {'event_day': None, 'outcome_observed': True, 'followup_end_day': 365}) == 'false'
    assert classify_episode(276, {'event_day': None, 'outcome_observed': True, 'followup_end_day': 365}) == 'unresolved'
    assert classify_episode(1, {'event_day': None, 'outcome_observed': False, 'followup_end_day': 365}) == 'unresolved'
    # Detector receives only observations; future outcomes cannot change a run.
    def obs(day, supported=True):
        return {'observation_id': 'toy:' + str(day), 'available_day': day, 'supported': supported,
                'eligible_when_available': True, 'financial': {'cashflow_drop': .9, 'debt_service_coverage': .5, 'liquidity_drop': .9} if supported else None}
    sample = [obs(1), obs(20), obs(95), obs(200, False), obs(276)]
    alerts, counts = detector(sample, 'fixture', '2024-01-01T00:00:00Z', 'candidate')
    published = [a for a in alerts if a['status'] == 'published']
    assert len(published) == 3
    assert published[0]['episode_id'] == published[1]['episode_id'] != published[2]['episode_id']
    assert published[0]['episode_anchor_day'] == published[1]['episode_anchor_day']
    assert counts['unsupported_abstentions'] == counts['after_issuance_window'] == 1
    assert detector(sample, 'fixture', '2024-01-01T00:00:00Z', 'candidate') == (alerts, counts)
    return {'passed': True, 'checks': 13, 'scope': 'Outage unions, complete intervals, anchor and maturity boundaries, unknown outcomes, no unsupported scores, immutable episode anchors and deterministic detector execution.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cohort', type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    tests = self_test()
    if args.self_test:
        print(json.dumps(tests, indent=2)); return
    if not args.cohort or not args.out:
        parser.error('--cohort and --out are required')
    args.out.mkdir(parents=True, exist_ok=True)
    cohort = list(records(args.cohort))
    assert len({r['borrower_id'] for r in cohort}) == len(cohort)
    (args.out / 'frozen-config.json').write_text(json.dumps(CONFIG, indent=2) + '\n')
    counts = generate(cohort, args.out)
    summary = evaluate(args.out)
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2, allow_nan=False) + '\n')
    manifest = {'evaluation_id': VERSION, 'completed_at': datetime.now(timezone.utc).isoformat(),
        'cohort_sha256': hashlib.sha256(args.cohort.read_bytes()).hexdigest(),
        'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'counts': counts, 'validation': tests, 'files': []}
    for path in sorted(args.out.iterdir()):
        if path.is_file() and path.name != 'manifest.json':
            manifest['files'].append({'path': path.name, 'bytes': path.stat().st_size,
                                     'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    (args.out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({'passed': True, 'borrowers': len(cohort), 'events': summary['overall']['events'],
                      'candidate': summary['overall']['candidate'], 'baseline': summary['overall']['baseline']}, indent=2))


if __name__ == '__main__':
    main()
