#!/usr/bin/env python3
"""Independent numerical checks for canonical credit and revised network math."""
import csv
import importlib.util
import json
import math
import re
from bisect import bisect_left, bisect_right
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('credit_results', ROOT / 'scripts/research/sync-credit-results.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

# Verify tied-pair handling against direct pair enumeration, not a sorted-rank
# copy of the implementation. Include distinct, tied, reversed, and perfect scores.
for observations in [
    [(.1, 0), (.1, 1), (.3, 1), (.8, 0)],
    [(.4, 0), (.4, 1)], [(.1, 0), (.9, 1)], [(.9, 0), (.1, 1)],
]:
    positive = [p for p, y in observations if y]
    negative = [p for p, y in observations if not y]
    pairs = sum(1 if p > q else .5 if p == q else 0 for p in positive for q in negative)
    expected = pairs / (len(positive) * len(negative))
    actual = module.ranking_metrics(observations)
    assert math.isclose(actual['auroc'], expected, abs_tol=1e-15)
    assert 0 <= actual['ks'] <= 1
    assert 0 <= actual['average_precision'] <= 1

computed = module.compute()
saved = json.loads(module.OUTPUT.read_text())
assert computed == saved, 'Canonical JSON must reproduce from the untouched source tape.'
assert sum(d['deals'] for d in computed['deciles']) == 40508
assert [d['defaults'] for d in computed['deciles']] == [3, 13, 22, 42, 52, 104, 159, 287, 473, 1403]
assert sum(d['defaults'] for d in computed['deciles']) == 2558
assert math.isclose(computed['metrics']['auroc'], .8760017656251127, abs_tol=1e-12)
assert math.isclose(computed['metrics']['ks'], .5895394025923991, abs_tol=1e-12)
assert computed['scorecard']['maximum_replay_error'] < .0000005
for relative, body in module.render_pages(computed).items():
    assert relative.read_text() == body, f'Stale generated page section: {relative}'

# Lowering the fraud threshold changes overlap: a fixed post-only count must not
# be added a second time. Validate union, marginal contributions, and FP budget.
with module.TAPE.open(newline='') as handle:
    rows = list(csv.DictReader(handle))
assert len({r['assessment_token'] for r in rows}) == len(rows), 'Lifecycle set counts require unique assessment IDs.'

# Recalculate the full-population ranking metrics independently using separate
# positive/negative score arrays and binary searches, rather than the generator's
# sorted groups. This catches tie treatment and CDF endpoint errors on the tape.
credit_rows = [r for r in rows if r['y_fraud_confirmed'] == '0']
positive_scores = sorted(float(r['pred_pd_monogam24d']) for r in credit_rows
                         if r['y_credit_default_12m'] == '1.0')
negative_scores = sorted(float(r['pred_pd_monogam24d']) for r in credit_rows
                         if r['y_credit_default_12m'] == '0.0')
pair_credit = sum(bisect_left(negative_scores, p)
                  + .5*(bisect_right(negative_scores, p)-bisect_left(negative_scores, p))
                  for p in positive_scores)
independent_auc = pair_credit / (len(positive_scores)*len(negative_scores))
independent_ks = max(abs(bisect_right(positive_scores, p)/len(positive_scores)
                         - bisect_right(negative_scores, p)/len(negative_scores))
                     for p in set(positive_scores+negative_scores))
assert math.isclose(computed['metrics']['auroc'], independent_auc, abs_tol=1e-15)
assert math.isclose(computed['metrics']['ks'], independent_ks, abs_tol=1e-15)
decimal_brier = sum((Decimal(r['y_credit_default_12m'])-Decimal(r['pred_pd_monogam24d']))**2
                    for r in credit_rows) / Decimal(len(credit_rows))
assert math.isclose(computed['metrics']['brier'], float(decimal_brier), abs_tol=1e-14)

locked = module.lifecycle(rows, .5)
assert (locked['pre_funding_true_positives'], locked['pre_funding_false_positives'],
        locked['additional_post_funding'], locked['lifecycle_captured']) == (482, 254, 210, 692)

# The paired published fixed-recall figures share the current 482-TP count.
# Check their numeric relation directly. Decimal half-up handles the network
# row's exact 60.25% midpoint without Python's default half-even rounding.
network_page = (ROOT / 'whitepapers/03-entity-network-risk.mdx').read_text()
published = {}
for title in ['False-positive review workload', 'Precision at 65% fraud recall']:
    match = re.search(r'<PaperBars\s+title=\{"' + re.escape(title)
                      + r'"\}.*?rows=\{(\[.*?\])\}\s+series=', network_page, re.S)
    assert match, f'Missing fixed-recall chart: {title}'
    published[title] = {r['label']: r['values'] for r in json.loads(match.group(1))}
false_positives = published['False-positive review workload']
precisions = published['Precision at 65% fraud recall']
assert false_positives.keys() == precisions.keys()
for label, values in false_positives.items():
    expected = (Decimal(100)*locked['pre_funding_true_positives']
                / (locked['pre_funding_true_positives']+values['fp'])).quantize(
                    Decimal('.1'), rounding=ROUND_HALF_UP)
    assert expected == Decimal(str(precisions[label]['precision'])), label

changed = module.lifecycle(rows, .141482)
assert (changed['pre_funding_true_positives'], changed['pre_funding_false_positives'],
        changed['additional_post_funding'], changed['post_funding_overlap'], changed['lifecycle_captured']) == (732, 409, 9, 201, 741)

# Independently select the accepted IDs and total severity for the policy curve.
credit = sorted((r for r in rows if r['y_fraud_confirmed'] == '0'),
                key=lambda r: (float(r['pred_pd_monogam24d']), r['assessment_token']))
accepted = credit[:28355]
assert sum(int(float(r['y_credit_default_12m'])) for r in accepted) == 395
loss_units = sum(float(r['pred_lgd_hurdle_beta']) for r in accepted if r['y_credit_default_12m'] == '1.0')
assert math.isclose(loss_units, 131.9703, abs_tol=1e-9)
assert sum(Decimal(r['pred_lgd_hurdle_beta']) for r in accepted
           if r['y_credit_default_12m'] == '1.0') == Decimal('131.9703')
assert sum(Decimal(r['pred_lgd_hurdle_beta']) for r in credit
           if r['y_credit_default_12m'] == '1.0') == Decimal('985.4852')
policy = computed['policy_scenario']
assert policy['target_70_percent']['accepted_deals'] == 28355
assert policy['maximum_within_loss_limit']['accepted_deals'] == 40508
assert policy['maximum_within_loss_limit']['modeled_loss_rate'] <= .045

# Exhaust feasible allocations in integer tenths, including opaque mass assigned
# to known suppliers and shared across two opaque channels. Every allocation
# must lie within the overlap-safe global bounds.
for known in [[], [5], [2, 3], [1, 1, 2], [10]]:
    residual = 10 - sum(known)
    a = [v / 10 for v in known]
    u = residual / 10
    low = sum(v*v for v in a)
    high = low + 2*max(a, default=0)*u + u*u
    slots = len(known) + 2
    def allocations(total, size):
        if size == 1:
            yield [total]
        else:
            for first in range(total + 1):
                for rest in allocations(total-first, size-1):
                    yield [first] + rest
    base = known + [0, 0]
    for allocation in allocations(residual, slots):
        hhi = sum(((v+x)/10)**2 for v, x in zip(base, allocation))
        assert low - 1e-12 <= hhi <= high + 1e-12
assert .5**2 + 2*.5*.5 + .5**2 == 1

# Stress haircuts positive surplus, carrying an existing deficit unchanged.
for cash in [-100, 0, 100]:
    series = [min(cash, 0) + max(cash, 0)*math.exp(-.65*v) for v in [0, .1, 1, 5]]
    assert all(b <= a for a, b in zip(series, series[1:]))
    assert all(value <= cash for value in series)
assert min(-100, 0) + max(-100, 0)*math.exp(-.65) == -100

# A fixed-cutoff point process must score the additional supported silence.
def poisson_negative_log_likelihood(event_count, rate, duration):
    return rate*duration - event_count*math.log(rate)
assert math.isclose(poisson_negative_log_likelihood(1, .1, 20)
                    - poisson_negative_log_likelihood(1, .1, 10), 1.)

# Monotone lattice interpolation plus scalar centering preserves directions.
knots = [[0., 1.], [2., 4.]]
def lattice(x, y):
    return ((1-x)*(1-y)*knots[0][0] + (1-x)*y*knots[0][1]
            + x*(1-y)*knots[1][0] + x*y*knots[1][1]) - 1.75
for x in [i/10 for i in range(10)]:
    for y in [i/10 for i in range(10)]:
        assert lattice(x+.1, y) >= lattice(x, y)-1e-12
        assert lattice(x, y+.1) >= lattice(x, y)-1e-12

print('PASS: reference metrics, deciles, scorecard replay, policy, lifecycle union, HHI allocations, sign-safe stress, censoring, and monotone lattice checks.')
