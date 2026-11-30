#!/usr/bin/env python3
"""Build canonical reference-scorecard results from the immutable evaluation tape.

Uses only the standard library. --check verifies generated data and marked page
sections without writing. Original source artifacts are never modified.
"""
import argparse
import csv
import hashlib
import itertools
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'artifacts/research-completion/source-evidence'
TAPE = SOURCE / 'AMLOK_Audit_02_OOT_CohortC_Predictions_41250.csv'
CHECKPOINT = SOURCE / 'AMLOK_Audit_03_MonoGAM24D_Scorecard_Checkpoint.json'
OUTPUT = ROOT / 'data/research-credit-results.json'
HISTORICAL = [
    ('Bureau logistic baseline', .721),
    ('Llama-3.3-70B ledger QLoRA', .714),
    ('Cash-flow LightGBM', .798),
    ('Bureau + reconciled cash-flow GBDT', .816),
    ('TabPFN-v2Sub + GBDT ensemble', .819),
    ('CRA-Business architecture comparison', .854),
    ('CRA-Network architecture comparison', .866),
]


def ranking_metrics(observations):
    """Observations are (probability, binary label); ties receive half credit."""
    ordered = sorted(observations)
    positives = sum(y for _, y in ordered)
    negatives = len(ordered) - positives
    if not positives or not negatives:
        raise ValueError('Both outcome classes are required for discrimination.')
    seen_negative = pairs = 0
    groups = []
    for score, group in itertools.groupby(ordered, key=lambda item: item[0]):
        rows = list(group)
        pos = sum(y for _, y in rows)
        neg = len(rows) - pos
        pairs += pos * (seen_negative + .5 * neg)
        seen_negative += neg
        groups.append((score, pos, neg))
    seen_pos = seen_neg = 0
    ks = 0
    for _, pos, neg in groups:
        seen_pos += pos
        seen_neg += neg
        ks = max(ks, abs(seen_pos / positives - seen_neg / negatives))
    tp = selected = 0
    ap = trapezoid = 0
    previous_precision = 1
    for _, pos, neg in reversed(groups):
        tp += pos
        selected += pos + neg
        precision = tp / selected
        ap += precision * pos / positives
        trapezoid += (previous_precision + precision) * .5 * pos / positives
        previous_precision = precision
    return {'auroc': pairs / (positives * negatives), 'ks': ks,
            'average_precision': ap, 'trapezoidal_pr_auc': trapezoid,
            'brier': sum((y - score) ** 2 for score, y in ordered) / len(ordered)}


def lifecycle(rows, threshold):
    positive = [r for r in rows if r['y_fraud_confirmed'] == '1']
    clean = [r for r in rows if r['y_fraud_confirmed'] == '0']
    pre = {r['assessment_token'] for r in positive if float(r['pred_fraud_score']) >= threshold}
    post = {r['assessment_token'] for r in positive if r['signals_post_funding_caught'] == '1'}
    fp = sum(float(r['pred_fraud_score']) >= threshold for r in clean)
    return {'threshold': threshold, 'eligible_fraud': len(positive), 'eligible_clean': len(clean),
            'pre_funding_true_positives': len(pre), 'pre_funding_false_positives': fp,
            'pre_funding_recall': len(pre) / len(positive), 'precision': len(pre) / (len(pre) + fp),
            'false_positive_rate': fp / len(clean), 'post_funding_flags': len(post),
            'post_funding_overlap': len(pre & post), 'additional_post_funding': len(post - pre),
            'lifecycle_captured': len(pre | post), 'lifecycle_recall': len(pre | post) / len(positive)}


def compute():
    with TAPE.open(newline='') as handle:
        rows = list(csv.DictReader(handle))
    checkpoint = json.loads(CHECKPOINT.read_text())
    credit = sorted((r for r in rows if r['y_fraud_confirmed'] == '0'),
                    key=lambda r: (float(r['pred_pd_monogam24d']), r['assessment_token']))
    n = len(credit)
    defaults = sum(int(float(r['y_credit_default_12m'])) for r in credit)
    observations = [(float(r['pred_pd_monogam24d']), int(float(r['y_credit_default_12m']))) for r in credit]
    metrics = ranking_metrics(observations)
    deciles = []
    start = cumulative = 0
    for index in range(10):
        count = n // 10 + (index < n % 10)
        group = credit[start:start + count]
        start += count
        cases = sum(int(float(r['y_credit_default_12m'])) for r in group)
        cumulative += cases
        mean = sum(float(r['pred_pd_monogam24d']) for r in group) / count
        deciles.append({'decile': index + 1, 'deals': count, 'defaults': cases,
                        'observed_rate': cases / count, 'mean_predicted_pd': mean,
                        'absolute_gap': abs(cases / count - mean), 'cumulative_default_capture': cumulative / defaults})
    metrics['decile_ece'] = sum(d['deals'] * d['absolute_gap'] for d in deciles) / n
    bins = [[] for _ in range(10)]
    for probability, outcome in observations:
        bins[min(int(10 * probability), 9)].append((probability, outcome))
    metrics['equal_width_ece'] = sum(abs(sum(y - p for p, y in group)) for group in bins) / n
    mean_pd = sum(p for p, _ in observations) / n
    cumulative_loss = 0
    eligible_counts = []
    for count, r in enumerate(credit, 1):
        cumulative_loss += float(r['y_credit_default_12m']) * float(r['pred_lgd_hurdle_beta'])
        if cumulative_loss / count <= .045:
            eligible_counts.append(count)
    def policy(count):
        selected = credit[:count]
        bads = sum(int(float(r['y_credit_default_12m'])) for r in selected)
        proxy = sum(float(r['y_credit_default_12m']) * float(r['pred_lgd_hurdle_beta']) for r in selected)
        return {'accepted_deals': count, 'approval_share': count / n, 'defaults': bads,
                'default_rate': bads / count, 'modeled_loss_units': proxy, 'modeled_loss_rate': proxy / count}
    max_error = 0
    for r in rows:
        z = checkpoint['intercept_beta_0'] + sum(
            d['weight'] * (5.5 - .11 * float(r[d['column']])) for d in checkpoint['dimensions_24'])
        max_error = max(max_error, abs(1 / (1 + math.exp(-z)) - float(r['pred_pd_monogam24d'])))
    return {'schema_version': 1, 'result_id': 'gam24-reference-2026-11-29',
            'display_name': 'GAM-24 reference scorecard',
            'source': {'ledger': str(TAPE.relative_to(ROOT)), 'ledger_sha256': hashlib.sha256(TAPE.read_bytes()).hexdigest(),
                       'checkpoint': str(CHECKPOINT.relative_to(ROOT)), 'checkpoint_id': checkpoint['checkpoint_id']},
            'population': {'all_deals': len(rows), 'credit_deals': n, 'defaults': defaults, 'horizon_months': 12},
            'scorecard': {'intercept': checkpoint['intercept_beta_0'], 'dimensions': checkpoint['dimensions_24'],
                          'psi': '5.5 - 0.11 * health_score', 'interactions': [], 'maximum_replay_error': max_error},
            'metrics': metrics, 'mean_predicted_pd': mean_pd, 'deciles': deciles,
            'policy_scenario': {'id': 'unit-exposure-predicted-lgd-v1', 'exposure_per_deal': 1,
                                'recovery_rule': 'Loss on a default equals its recorded predicted LGD; non-default loss is zero. No discounting or additional costs.',
                                'order': 'ascending recorded PD, then assessment_token', 'target_approval_share': .70,
                                'rounding': 'floor(n * target_approval_share)', 'loss_limit': .045,
                                'target_70_percent': policy(math.floor(.7 * n)),
                                'maximum_within_loss_limit': policy(max(eligible_counts))},
            'fraud': lifecycle(rows, checkpoint['fraud_operating_threshold_65pct_recall']),
            'historical_auroc_context': [{'configuration': name, 'reported_auroc': value} for name, value in HISTORICAL]}


def metrics_table(data):
    m = data['metrics']
    rows = [('AUROC', 'auroc'), ('KS separation', 'ks'), ('Average precision (step integration)', 'average_precision'),
            ('Precision-recall area (trapezoidal integration)', 'trapezoidal_pr_auc'), ('Brier score', 'brier'),
            ('ECE, ten equal-count bins', 'decile_ece'), ('ECE, ten equal-width bins', 'equal_width_ece')]
    return '\n'.join(['| Measure | GAM-24 credit scorecard |', '| --- | ---: |'] +
                     [f"| {label} | {m[key]:.6f} |" for label, key in rows])


def calibration_table(data):
    lines = ['| Risk decile | Deals | Defaults | Observed default rate | Mean predicted PD | Absolute gap (percentage points) |',
             '| --- | ---: | ---: | ---: | ---: | ---: |']
    for d in data['deciles']:
        lines.append(f"| {d['decile']} | {d['deals']:,} | {d['defaults']:,} | {100*d['observed_rate']:.4f}% | {100*d['mean_predicted_pd']:.4f}% | {100*d['absolute_gap']:.4f} |")
    p = data['population']
    lines.append(f"| **Total** | **{p['credit_deals']:,}** | **{p['defaults']:,}** | **{100*p['defaults']/p['credit_deals']:.4f}%** | **{100*data['mean_predicted_pd']:.4f}%** | **{100*data['metrics']['decile_ece']:.4f}, weighted ECE** |")
    return '\n'.join(lines)


def policy_table(data):
    p = data['policy_scenario']
    lines = ['| Policy scenario | Accepted deals | Approval share | Count-default rate | Modeled loss rate |',
             '| --- | ---: | ---: | ---: | ---: |']
    for label, key in [('Target 70% approval', 'target_70_percent'), ('Largest prefix within 4.5% modeled loss', 'maximum_within_loss_limit')]:
        r = p[key]
        lines.append(f"| {label} | {r['accepted_deals']:,} | {100*r['approval_share']:.4f}% | {100*r['default_rate']:.4f}% | {100*r['modeled_loss_rate']:.4f}% |")
    return '\n'.join(lines)


def fraud_table(data):
    f = data['fraud']
    return '\n'.join([
        '| Stage at the locked 0.5 threshold | Fraud cases captured | Share of 742 confirmed cases |',
        '| --- | ---: | ---: |',
        f"| Pre-funding | {f['pre_funding_true_positives']} | {100*f['pre_funding_recall']:.2f}% |",
        f"| Additional post-funding, excluding pre-funding captures | {f['additional_post_funding']} | {100*f['additional_post_funding']/f['eligible_fraud']:.2f}% |",
        f"| **Unique lifecycle total** | **{f['lifecycle_captured']}** | **{100*f['lifecycle_recall']:.2f}%** |",
        '', f"The same threshold flags **{f['pre_funding_false_positives']} non-fraud deals** out of {f['eligible_clean']:,} ({100*f['false_positive_rate']:.4f}% false-positive rate). Pre-funding precision is **{100*f['precision']:.2f}%**. Post-funding flags overlap **{f['post_funding_overlap']}** pre-funding captures in this configuration."
    ])


def replace_marked(text, name, content):
    start = '{/* BEGIN CANONICAL ' + name + ' */}'
    end = '{/* END CANONICAL ' + name + ' */}'
    if start not in text:
        return text
    before, rest = text.split(start, 1)
    _, after = rest.split(end, 1)
    return before + start + '\n\n' + content + '\n\n' + end + after


def render_pages(data):
    result = {}
    for relative in ['research/resources/credit-results.mdx', 'whitepapers/02-financial-event-credit.mdx',
                     'research/credit-models.mdx', 'whitepapers/03-entity-network-risk.mdx', 'research/entity-relationships.mdx']:
        path = ROOT / relative
        body = path.read_text()
        for name, renderer in [('CREDIT METRICS', metrics_table), ('CREDIT DECILES', calibration_table),
                               ('CREDIT POLICY', policy_table), ('FRAUD LIFECYCLE', fraud_table)]:
            content = renderer(data)
            if path.parent == ROOT / 'research':
                def wrap_table(match):
                    table = match[0]
                    headings = [re.sub(r'[*`]', '', cell.strip())
                                for cell in table.splitlines()[0].strip('|').split('|')]
                    labels = {f'--lab-col-{i + 1}': json.dumps(label)
                              for i, label in enumerate(headings)}
                    return ('<div className="lab-reference-table" style={' + json.dumps(labels)
                            + '}>\n\n' + table.rstrip() + '\n\n</div>\n')
                content = re.sub(r'^\|[^\n]+\n\|[ \t:|\-]+\n(?:\|[^\n]*(?:\n|$))+',
                                 wrap_table, content, flags=re.M).rstrip()
            body = replace_marked(body, name, content)
        result[path] = body
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    data = compute()
    outputs = {OUTPUT: json.dumps(data, indent=2) + '\n', **render_pages(data)}
    stale = []
    for path, content in outputs.items():
        if not path.exists() or path.read_text() != content:
            stale.append(str(path.relative_to(ROOT)))
            if not args.check:
                path.write_text(content)
    if args.check and stale:
        raise SystemExit('Stale generated credit results: ' + ', '.join(stale))
    print(('Checked' if args.check else 'Synchronized') + ' canonical credit and fraud results.')


if __name__ == '__main__':
    main()
