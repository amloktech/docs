"""Executable examples for research-financial-v2 (not a product API implementation).

Run the companion unittest file to verify financial counterexamples and the
published version register. Historical benchmark results are not regenerated.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from math import cos, sin, pi, sqrt, log, fsum
from statistics import median

VERSION = 'research-financial-v2'


class Unsupported(ValueError):
    """Required evidence or a numerical domain condition is unsupported."""


def unique_records(records, identity):
    by_id = {}
    for row in records:
        key = identity(row)
        if key in by_id and by_id[key] != row:
            raise Unsupported(f'Conflicting record: {key}')
        by_id[key] = row
    return list(by_id.values())


def operating_cash_effects(records):
    """Rows are settled bank cash effects, not processor reconciliation components.

    A resolved original_operating boolean is required for refunds/reversals.
    Embedded components have cash_effect=False and never add another cash effect.
    """
    selected = []
    for r in unique_records(records, lambda x: x['cash_event_id']):
        if not r.get('cash_effect', True):
            continue
        if not r.get('settled', True):
            continue
        c = r['category']
        if c.startswith(('revenue.', 'expense.', 'tax.', 'financial.fee.')):
            operating = True
        elif c == 'transfer.processor_payout':
            operating = r.get('matched_operating')
        elif c == 'refund.customer' or c == 'dispute.chargeback_debit':
            operating = True
        elif c.startswith(('refund.', 'adjustment.', 'dispute.')):
            operating = r.get('original_operating')
        elif c == 'unknown.unclassified' or c == 'transfer.external_unresolved':
            operating = None
        else:
            operating = False
        if operating is None:
            raise Unsupported('Unresolved operating classification')
        if operating:
            selected.append(r)
    return selected


def operating_cash_flow(records):
    return fsum(r['amount'] for r in operating_cash_effects(records))


CAPEX = {'equipment', 'vehicle', 'real_estate', 'leasehold_improvement',
         'hardware', 'software', 'intellectual_property', 'other'}


def free_cash_flow(operating, records):
    capex = 0
    for r in unique_records(records, lambda x: x['cash_event_id']):
        if not r.get('cash_effect', True) or not r.get('settled', True):
            continue
        if r['category'].startswith('investing.acquisition.'):
            leaf = r['category'].rsplit('.', 1)[-1]
            if leaf in CAPEX:
                if 'supported_capex' not in r:
                    raise Unsupported('Capitalization support is missing')
                if r['supported_capex'] and r['amount'] < 0:
                    capex -= r['amount']
    return operating - capex


def union_amount(slices, balance):
    """Amount of the union of half-open supported currency slices [lo,hi)."""
    if balance < 0:
        raise Unsupported('Negative invoice balance')
    merged = []
    for lo, hi in sorted(slices):
        if not 0 <= lo <= hi <= balance:
            raise Unsupported('Exclusion outside the included balance')
        if merged and lo <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    return fsum(hi - lo for lo, hi in merged)


def verified_revenue(records):
    return fsum(r['included'] - union_amount(r.get('excluded_slices', []), r['included'])
                for r in unique_records(records, lambda x: x['revenue_id']))


def eligible_receivables(invoices, debtor_limits):
    """Absolute scenario limits apply after invoice exclusion union.

    Percentage limits are converted to fixed amounts using the surviving pool,
    before any concentration reductions; remaining balances are pro rata.
    """
    by_debtor = defaultdict(float)
    for r in unique_records(invoices, lambda x: x['invoice_id']):
        by_debtor[r['debtor']] += r['balance'] - union_amount(r['excluded_slices'], r['balance'])
    if any(v < 0 for v in debtor_limits.values()):
        raise Unsupported('Negative concentration limit')
    return fsum(min(balance, debtor_limits.get(debtor, balance))
                for debtor, balance in by_debtor.items())


def eligible_inventory(lots):
    total = 0
    for r in unique_records(lots, lambda x: x['lot_id']):
        if not r['owned']:
            continue
        carrying, exclusion, incremental = r['carrying'], r['excluded'], r['incremental_impairment']
        if min(carrying, exclusion, incremental) < 0 or exclusion + incremental > carrying:
            raise Unsupported('Overlapping or excess inventory deductions')
        total += carrying - exclusion - incremental
    return total


def collateral(ar, inventory, haircut, residual_unfulfilled=0, residual_priority=0):
    if not 0 <= haircut <= 1 or min(ar, inventory, residual_unfulfilled, residual_priority) < 0:
        raise Unsupported('Invalid collateral domain')
    return max(0, .85 * ar + (1 - haircut) * inventory - residual_unfulfilled - residual_priority)


def guarantee_coverage(exposure, guarantees, support_budgets):
    """Budgets are collectible support net of all other allocated obligations."""
    if exposure <= 0:
        raise Unsupported('Nonpositive exposure')
    by_guarantor = defaultdict(float)
    contributions = []
    for r in unique_records(guarantees, lambda x: x['guarantee_id']):
        limit, support = r['remaining_limit'], r['allocated_support']
        if limit is None or support is None or min(limit, support) < 0:
            raise Unsupported('Missing or invalid guarantee support')
        by_guarantor[r['guarantor_id']] += support
        contributions.append(min(limit, support))
    for guarantor, allocated in by_guarantor.items():
        if guarantor not in support_budgets or allocated > support_budgets[guarantor]:
            raise Unsupported('Collectible support allocated more than once')
    return min(exposure, fsum(contributions)) / exposure


def debt_service(payments, replaced_payment_ids=frozenset()):
    """Input is already the supported as-of schedule version for each record.

    Replacement IDs come from explicit effective refinance mappings. The payoff
    must appear as its own uniquely identified payment, not an inferred amount.
    """
    rows = unique_records(payments, lambda x: (x['facility_id'], x['installment_id'], x['due_date']))
    total = 0
    for r in rows:
        key = (r['facility_id'], r['installment_id'], r['due_date'])
        if key not in replaced_payment_ids:
            amounts = (r['principal'], r['interest'], r['fees'])
            if min(amounts) < 0:
                raise Unsupported('Negative scheduled payment')
            total += sum(amounts)
    return total


def settlement_delay(allocations, sale_amounts, receipt_amounts):
    rows = unique_records(allocations, lambda x: x['allocation_id'])
    sale_totals, receipt_totals = defaultdict(float), defaultdict(float)
    for r in rows:
        if r['amount'] <= 0 or r['delay_days'] < 0:
            raise Unsupported('Invalid allocation amount or delay')
        sale_totals[r['sale_id']] += r['amount']
        receipt_totals[r['receipt_id']] += r['amount']
    for totals, bounds in ((sale_totals, sale_amounts), (receipt_totals, receipt_amounts)):
        if any(k not in bounds or v > bounds[k] for k, v in totals.items()):
            raise Unsupported('Allocation exceeds cash evidence')
    denominator = fsum(r['amount'] for r in rows)
    if not denominator:
        raise Unsupported('No matched amount')
    return fsum(r['amount'] * r['delay_days'] for r in rows) / denominator


def circular_dispersion(angles, distinct_date_count):
    if distinct_date_count < 3 or len(angles) < 3:
        raise Unsupported('At least three distinct receipt dates required')
    resultant = sqrt((fsum(map(cos, angles))/len(angles))**2 +
                     (fsum(map(sin, angles))/len(angles))**2)
    if resultant > 1 + 1e-12:
        raise Unsupported('Invalid resultant')
    resultant = min(1, max(0, resultant))
    if resultant <= 1e-12:
        raise Unsupported('NULL_UNBOUNDED')
    return 30.4375 / (2*pi) * sqrt(-2*log(resultant))


def income_interruption(now, expected_next_due, grace):
    from math import floor
    if expected_next_due is None or grace is None or grace < 0:
        raise Unsupported('Missing due forecast or explicit grace')
    return max(0, floor(now - expected_next_due - grace))


@dataclass
class Episode:
    start: int
    baseline: float
    recovered: int | None = None


def cash_shocks(balances, floor):
    """One entry per calendar day, None for unsupported daily balance.

    Scan full supported history so requested windows can filter episode starts
    without restarting the episode state. An open episode never changes baseline.
    """
    episodes = []
    active = None
    run = 0
    eligible_history = False
    for day, value in enumerate(balances):
        if active is not None:
            run = run + 1 if value is not None and value >= .9 * active.baseline else 0
            if run == 5:
                active.recovered = day
                active, run = None, 0
            continue
        if day < 60 or value is None:
            continue
        prior = balances[day-60:day]
        if any(v is None for v in prior):
            continue
        baseline = median(prior)
        if baseline <= 0:
            continue
        eligible_history = True
        mad = median(abs(v-baseline) for v in prior)
        if value < max(floor, baseline - 2.5*mad):
            active = Episode(day, baseline)
            episodes.append(active)
            run = 1 if value >= .9*baseline else 0
    if not eligible_history:
        raise Unsupported('No eligible pre-shock history')
    return episodes


def prefix_moments(values):
    states = [(0, 0.0, 0.0)]
    for n, x in enumerate(values, 1):
        _, mean, moment = states[-1]
        next_mean = mean + (x-mean)/n
        states.append((n, next_mean, moment + (x-mean)*(x-next_mean)))
    return states


def prefix_sample_sd(states, a, b):
    if not 0 <= a < b < len(states) or b-a < 2:
        raise Unsupported('Interval needs at least two observations')
    _, mean_a, moment_a = states[a]
    _, mean_b, moment_b = states[b]
    n = b-a
    mean_interval = (b*mean_b-a*mean_a)/n
    correction = a*n/b * (mean_a-mean_interval)**2 if a else 0
    moment = moment_b-moment_a-correction
    tolerance = 1e-12*max(1, abs(moment_b), abs(moment_a), abs(correction))
    if moment < -tolerance:
        raise Unsupported('Recompute interval: negative residual moment')
    return sqrt(max(0, moment)/(n-1))


def validate_assignment(pairs):
    if len({p for p,b in pairs}) != len(pairs) or len({b for p,b in pairs}) != len(pairs):
        raise Unsupported('Payout or deposit assigned twice')
    return True


def case_weighted_wape(rates, counts):
    if len(rates) != len(counts) or not counts or min(counts) <= 0 or min(rates) < 0:
        raise Unsupported('Invalid subgroup statistic')
    return fsum(r*n for r,n in zip(rates,counts))/sum(counts)
