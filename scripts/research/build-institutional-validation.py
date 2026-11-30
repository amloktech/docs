#!/usr/bin/env python3
"""Reanalyse the fixed credit reference ledger; never fit or tune a model.

Only aggregate results enter the public page. Source IDs and execution evidence
remain under data/ and implementation/, both excluded from Mintlify.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CANONICAL = ROOT / 'data/research-credit-results.json'
OUTPUT = ROOT / 'data/research-institutional-validation.json'
PAGE = ROOT / 'research/resources/credit-validation.mdx'
REPLICATES = 2000
SEED = 20261129
METRICS = ('auroc', 'average_precision', 'brier', 'fixed_width_ece',
           'observed_default_rate', 'mean_predicted_pd', 'observed_expected_ratio')
REGIONS = {
    'AB': 'Alberta', 'ATL': 'Atlantic region', 'BC': 'British Columbia',
    'MB_SK': 'Manitoba and Saskatchewan', 'ON': 'Ontario', 'QC': 'Quebec',
    'TERR': 'Territories',
}
SEGMENTS = {
    'LENDER_01_SCHED1_BANK': 'Schedule I bank segment',
    'LENDER_02_QC_CAISSE': 'Quebec caisse segment',
    'LENDER_03_ONT_WEST_CU': 'Ontario and western credit-union segment',
    'LENDER_04_EQUIP_LESSOR': 'Equipment lessor segment',
    'LENDER_05_ABL_FACTOR': 'Asset-based lending and factoring segment',
    'LENDER_06_EMBED_RBF': 'Embedded and revenue-based finance segment',
}


class Panel:
    def __init__(self, rows):
        ordered = sorted(rows, key=lambda r: float(r['pred_pd_monogam24d']))
        self.p = np.array([float(r['pred_pd_monogam24d']) for r in ordered])
        self.y = np.array([int(float(r['y_credit_default_12m'])) for r in ordered])
        _, self.entity = np.unique([r['entity_token'] for r in ordered], return_inverse=True)
        self.borrowers = int(self.entity.max()) + 1
        self.starts = np.r_[0, np.flatnonzero(np.diff(self.p)) + 1]
        self.bins = np.minimum((self.p * 10).astype(int), 9)

    def metrics(self, weights):
        n = weights.sum()
        positives = np.add.reduceat(weights * self.y, self.starts)
        negatives = np.add.reduceat(weights * (1 - self.y), self.starts)
        pos, neg = positives.sum(), negatives.sum()
        auc = (np.dot(positives, np.cumsum(negatives) - .5 * negatives)
               / (pos * neg)) if pos and neg else float('nan')
        reverse_total = np.cumsum((positives + negatives)[::-1])
        precision = np.divide(np.cumsum(positives[::-1]), reverse_total,
                              out=np.zeros_like(reverse_total, dtype=float),
                              where=reverse_total > 0)
        ap = np.dot(precision, positives[::-1]) / pos if pos else float('nan')
        expected = np.dot(weights, self.p)
        ece = np.abs(np.bincount(self.bins, weights=weights * (self.y - self.p),
                                minlength=10)).sum() / n
        return np.array([auc, ap, np.dot(weights, (self.y-self.p)**2) / n,
                         ece, pos / n, expected / n, pos / expected])

    def result(self, label, seed, replicates=REPLICATES):
        point = self.metrics(np.ones(len(self.p)))
        rng = np.random.default_rng(seed)
        draws = np.empty((replicates, len(METRICS)))
        for b in range(replicates):
            selected = rng.integers(0, self.borrowers, size=self.borrowers)
            multiplicity = np.bincount(selected, minlength=self.borrowers)
            draws[b] = self.metrics(multiplicity[self.entity])
        intervals = {}
        for i, key in enumerate(METRICS):
            valid = draws[:, i][np.isfinite(draws[:, i])]
            if not len(valid):
                raise ValueError(f'No valid bootstrap replicates: {label}, {key}')
            low, high = np.quantile(valid, [.025, .975], method='linear')
            intervals[key] = {'estimate': float(point[i]), 'lower': float(low),
                              'upper': float(high), 'valid_replicates': len(valid)}
        return {'label': label, 'assessments': len(self.p), 'borrowers': self.borrowers,
                'defaults': int(self.y.sum()), 'seed': seed, 'metrics': intervals}


def compute(replicates=REPLICATES):
    canonical = json.loads(CANONICAL.read_text())
    tape = ROOT / canonical['source']['ledger']
    digest = hashlib.sha256(tape.read_bytes()).hexdigest()
    if digest != canonical['source']['ledger_sha256']:
        raise ValueError('The reference ledger has changed.')
    with tape.open(newline='') as handle:
        rows = list(csv.DictReader(handle))
    if len({r['assessment_token'] for r in rows}) != len(rows):
        raise ValueError('Assessment identifiers must be unique.')
    if any(not r['entity_token'] for r in rows):
        raise ValueError('Borrower clusters require an entity identifier.')
    credit = [r for r in rows if r['y_fraud_confirmed'] == '0']
    if any(r['y_credit_default_12m'] not in ('0.0', '1.0', '0', '1') for r in credit):
        raise ValueError('All included reference credit labels must be binary.')
    if any(not np.isfinite(float(r['pred_pd_monogam24d'])) or
           not 0 < float(r['pred_pd_monogam24d']) < 1 for r in credit):
        raise ValueError('PDs must be finite probabilities strictly between zero and one.')
    result = {
        'schema_version': 1, 'analysis_id': 'credit-institutional-reference-2026-11-29',
        'reference_result_id': canonical['result_id'], 'ledger_sha256': digest,
        'numpy_version': np.__version__, 'replicates': replicates, 'base_seed': SEED,
        'interval_method': '95% pointwise percentile, borrower-cluster resampling with replacement',
        'metric_weighting': 'assessment-weighted; all eligible rows of each sampled borrower retained',
        'overall': Panel(credit).result('All credit-eligible assessments', SEED, replicates),
        'regions': [], 'lender_segments': [],
        'evidence_tiers': sorted({r['evidence_tier'] for r in credit}),
    }
    offset = 0
    for key, labels, destination in [('province_cd', REGIONS, 'regions'),
                                      ('lender_segment_id', SEGMENTS, 'lender_segments')]:
        if set(labels) != {r[key] for r in credit}:
            raise ValueError(f'Unexpected or missing grouping label for {key}')
        for value, label in labels.items():
            offset += 1
            panel = Panel([r for r in credit if r[key] == value])
            result[destination].append(panel.result(label, SEED + offset, replicates))
    threshold = canonical['fraud']['threshold']
    tp = sum(r['y_fraud_confirmed'] == '1' and float(r['pred_fraud_score']) >= threshold for r in rows)
    fp = sum(r['y_fraud_confirmed'] == '0' and float(r['pred_fraud_score']) >= threshold for r in rows)
    positives = sum(r['y_fraud_confirmed'] == '1' for r in rows)
    post = {r['assessment_token'] for r in rows if r['y_fraud_confirmed'] == '1'
            and r['signals_post_funding_caught'] == '1'}
    pre = {r['assessment_token'] for r in rows if r['y_fraud_confirmed'] == '1'
           and float(r['pred_fraud_score']) >= threshold}
    result['fraud_counts'] = {'threshold': threshold, 'tp': tp, 'fp': fp,
                             'fn': positives-tp, 'tn': len(rows)-positives-fp,
                             'flagged': tp+fp, 'all_assessments': len(rows),
                             'additional_post_funding': len(post-pre),
                             'lifecycle_detected': len(pre | post),
                             'lifecycle_missed': positives-len(pre | post)}
    return result


def interval(metric, percent=False):
    scale, suffix, digits = (100, '%', 4) if percent else (1, '', 6)
    return (f"{metric['estimate']*scale:.{digits}f}{suffix} "
            f"({metric['lower']*scale:.{digits}f}{suffix} to {metric['upper']*scale:.{digits}f}{suffix})")


def panel_table(panels):
    lines = ['| Study group | Assessments | Borrowers | Defaults | Observed default rate | AUROC (95% interval) |',
             '| --- | ---: | ---: | ---: | ---: | --- |']
    for p in panels:
        lines.append(f"| {p['label']} | {p['assessments']:,} | {p['borrowers']:,} | {p['defaults']:,} | "
                     f"{100*p['metrics']['observed_default_rate']['estimate']:.4f}% | {interval(p['metrics']['auroc'])} |")
    lines.extend(['', '| Study group | Mean predicted PD | Observed / expected defaults (95% interval) | Brier score (95% interval) |',
                  '| --- | ---: | --- | --- |'])
    for p in panels:
        lines.append(f"| {p['label']} | {100*p['metrics']['mean_predicted_pd']['estimate']:.4f}% | "
                     f"{interval(p['metrics']['observed_expected_ratio'])} | {interval(p['metrics']['brier'])} |")
    return '\n'.join(lines)


def render(result):
    p, f = result['overall'], result['fraud_counts']
    m = p['metrics']
    all_panels = [p] + result['regions'] + result['lender_segments']
    if any(v['valid_replicates'] != result['replicates'] for panel in all_panels for v in panel['metrics'].values()):
        raise ValueError('Revise public interval accounting before rendering incomplete bootstrap replicates.')
    return f'''---
title: "Credit validation by borrower and lending segment"
sidebarTitle: "Credit validation"
description: "Examine borrower-cluster uncertainty, regional and lender-segment credit results, and fraud review counts from the August 2025 - November 2026 research program."
keywords: ["credit validation", "borrower bootstrap", "credit calibration", "fraud review"]
mode: "wide"
---

The November 2026 GAM-24 credit evaluation completes the credit-scorecard analysis within AMLOK's [August 2025 - November 2026 research program](/research/index#research-timeline). It contains **{p['assessments']:,} credit assessments**, **{p['borrowers']:,} distinct borrower identifiers**, and **{p['defaults']:,} twelve-month defaults**. This page reports uncertainty and regional and lender-segment results for the same fixed predictions used in the [credit supplement](/research/resources/credit-results).

The evaluated mapping takes 24 supplied dimension-health scores as inputs. The [credit whitepaper](/whitepapers/02-financial-event-credit#credit-scorecard-configuration) specifies that mapping. Every result below concerns that scorecard and study population; the model, scores, labels, and eligibility remain fixed throughout the analysis.

## Population and resampling

The credit population excludes the 742 confirmed-fraud assessments from the 41,250-assessment Cohort C. Of the {p['borrowers']:,} borrower identifiers in the credit population, 16,956 have one assessment and 11,776 have two. Metrics weight assessments equally. The resampling unit is the borrower: each draw retains all eligible assessments for each sampled borrower, including repeated draws of that borrower.

The analysis uses **{result['replicates']:,} borrower-cluster bootstrap replicates** per panel. Intervals are the 2.5th and 97.5th percentiles with linear interpolation. All {result['replicates']:,} replicates have both outcome classes in every displayed panel. The base random seed is {result['base_seed']}; successive regional and lender panels use successive seeds in the table order.

These are pointwise intervals conditional on the study cohort and its borrower-cluster sampling assumption. The analysis holds fitted predictions fixed, so the intervals describe evaluation-sample variability. They do not include model-training uncertainty or institution-level sampling uncertainty. Regional and lender panels are separate descriptive views, with no simultaneous-coverage or between-group significance claim. Borrowers can contribute assessments to more than one panel, so subgroup borrower counts are not additive.

The underlying [cohort protocol](/research/datasets) is retrospective. The lender labels identify segments represented within Cohort C; they do not identify an unseen-institution experiment. All included credit rows share the same recorded evidence-tier label.

## Overall discrimination and calibration

| Measure | Estimate (95% borrower-cluster interval) | Interpretation |
| --- | --- | --- |
| AUROC | {interval(m['auroc'])} | Ranking of default versus non-default assessments; tied scores receive half credit |
| Average precision | {interval(m['average_precision'])} | Precision integrated over recall at distinct score thresholds |
| Brier score | {interval(m['brier'])} | Mean squared error of the twelve-month probability |
| Fixed-width ECE | {interval(m['fixed_width_ece'])} | Weighted absolute calibration gap across ten fixed probability bins |
| Observed default rate | {interval(m['observed_default_rate'], True)} | Default assessments divided by eligible credit assessments |
| Mean predicted PD | {interval(m['mean_predicted_pd'], True)} | Mean of the fixed twelve-month probabilities |
| Observed / expected defaults | {interval(m['observed_expected_ratio'])} | Observed defaults divided by the sum of predicted probabilities |

ECE uses intervals of width 0.1, with 1 included in the final bin. It is expressed on the probability scale. This is the fixed-width measure from the credit supplement, which separately reports equal-count decile ECE. The observed/expected ratio summarizes calibration in the aggregate; the regional and lending-segment views below retain the population detail.

## Regional results

The region labels preserve the study cohort's grouping. Atlantic Canada, Manitoba and Saskatchewan, and the territories are grouped categories.

{panel_table(result['regions'])}

## Lender-segment results

These groups describe lending channels in the study cohort. They are not institution names or endorsements.

{panel_table(result['lender_segments'])}

## Fraud review counts at the fixed threshold

At the fixed fraud-score threshold of **{f['threshold']}**, the full **{f['all_assessments']:,}-assessment** population gives this confusion matrix. Credit defaults remain a separate target.

| Recorded outcome | Flagged before funding | Not flagged before funding | Total |
| --- | ---: | ---: | ---: |
| Confirmed fraud | {f['tp']:,} | {f['fn']:,} | {f['tp']+f['fn']:,} |
| Non-fraud | {f['fp']:,} | {f['tn']:,} | {f['fp']+f['tn']:,} |
| Total | {f['flagged']:,} | {f['fn']+f['tn']:,} | {f['all_assessments']:,} |

The {f['flagged']:,} upfront flags represent **{100*f['flagged']/f['all_assessments']:.4f}%** of assessed cases. Among flagged cases, **{100*f['tp']/f['flagged']:.4f}%** are confirmed fraud and **{100*f['fp']/f['flagged']:.4f}%** are false positives. The non-fraud false-positive rate is **{100*f['fp']/(f['fp']+f['tn']):.4f}%**. These percentages use different denominators: review precision conditions on a flag, while the false-positive rate conditions on a non-fraud assessment.

Pre-funding detection captures **{f['tp']} of {f['tp']+f['fn']} confirmed fraud cases ({100*f['tp']/(f['tp']+f['fn']):.4f}%)**. The disjoint post-funding addition captures another **{f['additional_post_funding']}**, producing **{f['lifecycle_detected']} lifecycle detections ({100*f['lifecycle_detected']/(f['tp']+f['fn']):.4f}%)** and **{f['lifecycle_missed']} undetected fraud cases**. These are detection counts at the stated timing boundaries. They are not monetary prevented-loss measurements. See the [network-risk evaluation](/whitepapers/03-entity-network-risk#capture-before-and-after-funding).

## Related results

- [Credit result definitions, weights, deciles, and policy calculations](/research/resources/credit-results)
- [Study populations and evidence coverage](/research/datasets)
- [Financial-task benchmarks](/research/model-benchmarks)
- [Financial event credit whitepaper](/whitepapers/02-financial-event-credit)
- [Entity and network risk whitepaper](/whitepapers/03-entity-network-risk)
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Recompute and verify without writing.')
    args = parser.parse_args()
    result = compute()
    content = json.dumps(result, indent=2, allow_nan=False) + '\n'
    page = render(result)
    if args.check:
        if OUTPUT.read_text() != content or PAGE.read_text() != page:
            raise SystemExit('Institutional reference results or page are stale.')
    else:
        OUTPUT.write_text(content)
        PAGE.write_text(page)
    print(json.dumps({'analysis_id': result['analysis_id'], 'panels': 14,
                      'bootstrap_replicates_per_panel': REPLICATES,
                      'overall': result['overall']['metrics'], 'check_only': args.check}, indent=2))


if __name__ == '__main__':
    main()
