#!/usr/bin/env python3
"""Execute generated facility paths anchored to the existing research cohort.

This is a controlled calculation study. Contracts, cash movements, collateral,
and event timestamps are modeled inputs, not retained lender records. The two
calculators are executable study implementations, not Insights or Signal.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP, localcontext
import hashlib
import json
import math
from pathlib import Path
import tempfile


VERSION = 'cohort-facility-calculation-study-v1'
FAMILIES = {
    'working_capital_term': (50_000, 2_000_000, (12, 24, 36, 48, 60)),
    'equipment_term': (50_000, 5_000_000, (12, 24, 36, 60, 84)),
    'business_acquisition_term': (250_000, 5_000_000, (24, 36, 60, 84)),
    'operating_cashflow_revolver': (50_000, 2_000_000, (6, 12, 18, 24)),
    'receivables_inventory_line': (100_000, 5_000_000, (6, 12, 18, 24)),
    'owner_occupied_commercial_property': (250_000, 5_000_000, (36, 60, 84, 120)),
}
REVOLVERS = {'operating_cashflow_revolver', 'receivables_inventory_line'}
DEFAULT_CONFIG = {
    'version': VERSION,
    'seed': 'facility-scenarios-1',
    'horizon_days': 365,
    'monthly_step_days': 30,
    'periods': 12,
    'money_rounding': 'decimal half-up to CAD cents',
    'rate_convention': 'nominal annual / 12; equal 30-day financial periods',
    'term_rate_reset_period': 7,
    'term_default_treatment': 'no further scheduled principal receipts from the modeled event onward',
    'revolver_default_treatment': 'no further draws or principal receipts from the modeled event onward',
    'availability_rule': 'known positive legal headroom, subject to modeled borrowing base; unknown collateral stays null',
    'ead_rule': 'latest modeled drawn principal at or before the shared modeled default timestamp',
    'status': 'generated-case calculation evaluation; not a product deployment or lender acceptance',
}


def stable_int(key, tag):
    return int.from_bytes(hashlib.sha256((key + '|' + tag).encode()).digest()[:8], 'big')


def choice(key, tag, items):
    return items[stable_int(key, tag) % len(items)]


def timestamp(value):
    return datetime.fromisoformat(value.replace('Z', '+00:00'))


def iso(value):
    return value.isoformat().replace('+00:00', 'Z')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def emit(path, rows):
    with Path(path).open('w') as f:
        for row in rows:
            record = {'scenario_id': VERSION, 'record_origin': 'generated_facility_scenario', **row}
            f.write(json.dumps(record, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n')


def cents(value):
    return int(Decimal(str(value)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def candidate_interest(principal_cents, annual_rate):
    """Rates are integer basis points; exact integer half-up avoids float ties."""
    basis_points = int(Decimal(annual_rate) * 10000)
    return (principal_cents * basis_points + 60000) // 120000


def candidate_payment(principal_cents, annual_rate, periods):
    """Independent float implementation, returning CAD cents."""
    r = float(annual_rate) / 12
    if periods <= 0:
        raise ValueError('A positive amortization period is required.')
    p = principal_cents / periods if r == 0 else principal_cents * r / -math.expm1(-periods * math.log1p(r))
    return cents(p)


def oracle_payment(principal_cents, annual_rate, periods):
    """Exact Decimal annuity identity, separate from candidate math."""
    with localcontext() as ctx:
        ctx.prec = 48
        r = Decimal(annual_rate) / 12
        if r == 0:
            return cents(Decimal(principal_cents) / periods)
        growth = (1 + r) ** periods
        return cents(Decimal(principal_cents) * r * growth / (growth - 1))


def default_time(profile):
    for key in ('generated_event_at', 'modeled_default_at', 'modeled_default_timestamp', 'default_event_at'):
        if profile.get(key):
            return timestamp(profile[key])
    return None


def profile_key(profile):
    return profile['borrower_id']


def family(profile):
    return profile.get('facility_family', profile.get('family'))


def make_contract(profile, config):
    key = config['seed'] + '|' + profile_key(profile)
    kind = family(profile)
    low, high, maturities = FAMILIES[kind]
    principal = (low + stable_int(key, 'principal') % (high - low + 1)) * 100
    maturity = choice(key, 'maturity', maturities)
    if kind == 'owner_occupied_commercial_property':
        amort = choice(key, 'amort', (120, 180, 240, 300))
    elif kind == 'business_acquisition_term':
        amort = choice(key, 'amort', [n for n in (24, 36, 60, 84, 120) if n >= maturity])
    else:
        amort = maturity
    floating = stable_int(key, 'floating') % 3 == 0
    annual = Decimal(400 + stable_int(key, 'rate') % 1051) / 10000
    demand = kind in REVOLVERS and stable_int(key, 'demand') % 5 == 0
    return {
        'record_kind': 'generated_contract', 'facility_id': profile['facility_id'],
        'borrower_id': profile['borrower_id'], 'source_assessment_id': profile['source_assessment_id'],
        'family': kind, 'currency': 'CAD', 'index_at': profile['as_of'],
        'evidence_pattern': profile.get('evidence_pattern', 'richer_sources'),
        'principal_or_commitment_cents': principal,
        'contractual_maturity_months': None if demand else maturity,
        'amortization_months': None if kind in REVOLVERS else amort,
        'demand_feature': demand, 'review_horizon_months': 12,
        'rate_type': 'floating' if floating else 'fixed',
        'annual_rate': str(annual),
        'reset_annual_rate': str(annual + Decimal('0.02')) if floating else str(annual),
        'reset_period': 7 if floating else None,
        'renewal_scenario': choice(key, 'renewal', ('renewed', 'reduced', 'not_renewed')) if kind in REVOLVERS else None,
        'demand_called_period': 8 if demand and stable_int(key, 'call') % 2 == 0 else None,
        'modeled_default_at': iso(default_time(profile)) if default_time(profile) else None,
        'generated_fields_are_observed_facility_facts': False,
    }


def term_oracle(contract):
    principal = contract['principal_or_commitment_cents']
    maturity = contract['contractual_maturity_months']
    amort = contract['amortization_months']
    rate = Decimal(contract['annual_rate'])
    payment = oracle_payment(principal, str(rate), amort)
    rows = []
    for n in range(1, maturity + 1):
        if n == contract['reset_period']:
            rate = Decimal(contract['reset_annual_rate'])
            payment = oracle_payment(principal, str(rate), amort - n + 1)
        interest = cents(Decimal(principal) * rate / 12)
        repayment = principal if n == amort else min(principal, max(0, payment - interest))
        rows.append({'period': n, 'opening_cents': principal, 'interest_cents': interest,
                     'payment_cents': repayment + interest, 'principal_receipt_cents': repayment,
                     'closing_cents': principal - repayment, 'rate': str(rate)})
        principal -= repayment
    return rows


def term_candidate(contract):
    balance = contract['principal_or_commitment_cents']
    rate = contract['annual_rate']
    payment = candidate_payment(balance, rate, contract['amortization_months'])
    rows = []
    for n in range(1, contract['contractual_maturity_months'] + 1):
        if n == contract['reset_period']:
            rate = contract['reset_annual_rate']
            payment = candidate_payment(balance, rate, contract['amortization_months'] - n + 1)
        interest = candidate_interest(balance, rate)
        paid_principal = balance if n == contract['amortization_months'] else max(0, min(balance, payment - interest))
        rows.append({'period': n, 'opening_cents': balance, 'interest_cents': interest,
                     'payment_cents': paid_principal + interest, 'principal_receipt_cents': paid_principal,
                     'closing_cents': balance - paid_principal, 'rate': rate})
        balance -= paid_principal
    return rows


def make_collateral(contract, period, config):
    key = config['seed'] + '|' + contract['borrower_id']
    limit = contract['principal_or_commitment_cents']
    absent = contract['evidence_pattern'] == 'bank_only' or stable_int(key, 'missing-collateral-' + str(period)) % 19 == 0
    ar = limit * (55 + stable_int(key, 'ar-' + str(period)) % 96) // 100
    inventory = limit * (20 + stable_int(key, 'inventory-' + str(period)) % 81) // 100
    expiry = inventory * (stable_int(key, 'expiry-' + str(period)) % 31) // 100
    # Every twentieth modeled state contains only fully expired inventory.
    if stable_int(key, 'fully-expired-' + str(period)) % 20 == 0:
        expiry = inventory
    return {'supported': not absent, 'ar_carrying_cents': ar,
            'ar_ineligible_cents': ar * (stable_int(key, 'ineligible-' + str(period)) % 31) // 100,
            'inventory_carrying_after_booked_writeoffs_cents': inventory,
            'expired_remaining_carrying_cents': expiry,
            'additional_partial_impairment_cents': (inventory - expiry) * 5 // 100,
            'ar_advance_rate': choice(key, 'ar-advance', ('0.75', '0.80', '0.85')),
            'inventory_advance_rate': choice(key, 'inv-advance', ('0.45', '0.55', '0.65')),
            'residual_reserve_cents': limit * 3 // 100,
            'residual_priority_claim_cents': limit * 2 // 100}


def base_candidate(collateral):
    if not collateral['supported']:
        return None
    ar = max(0, collateral['ar_carrying_cents'] - collateral['ar_ineligible_cents'])
    inventory = max(0, collateral['inventory_carrying_after_booked_writeoffs_cents']
                    - collateral['expired_remaining_carrying_cents'] - collateral['additional_partial_impairment_cents'])
    ar_percent = int(Decimal(collateral['ar_advance_rate']) * 100)
    inventory_percent = int(Decimal(collateral['inventory_advance_rate']) * 100)
    return max(0, (ar * ar_percent + inventory * inventory_percent + 50) // 100
               - collateral['residual_reserve_cents'] - collateral['residual_priority_claim_cents'])


def base_oracle(collateral):
    if not collateral['supported']:
        return None
    amounts = (max(0, collateral['ar_carrying_cents'] - collateral['ar_ineligible_cents']),
               max(0, collateral['inventory_carrying_after_booked_writeoffs_cents']
                   - collateral['expired_remaining_carrying_cents'] - collateral['additional_partial_impairment_cents']))
    rates = (Decimal(collateral['ar_advance_rate']), Decimal(collateral['inventory_advance_rate']))
    gross = sum(Decimal(a) * r for a, r in zip(amounts, rates))
    return max(0, cents(gross - Decimal(collateral['residual_reserve_cents'])
                        - Decimal(collateral['residual_priority_claim_cents'])))


def candidate_availability(commitment, balance, collateral, legally_open):
    if not legally_open:
        return 0
    if collateral is None:
        return max(0, commitment - balance)
    base = base_candidate(collateral)
    return None if base is None else max(0, min(commitment, base) - balance)


def oracle_availability(commitment, balance, collateral, legally_open):
    if not legally_open:
        return 0
    if collateral is not None and not collateral['supported']:
        return None
    ceilings = [Decimal(commitment)]
    if collateral is not None:
        ceilings.append(Decimal(base_oracle(collateral)))
    return int(max(Decimal(0), min(ceilings) - Decimal(balance)))


def score(check_id, case_id, name, expected, calculated, period=None):
    # Monetary values are integral cents: no tolerance hides cents-level errors.
    return {'check_id': check_id, 'facility_id': case_id, 'period': period,
            'check': name, 'expected': expected, 'calculated': calculated,
            'matched': expected == calculated}


def evaluate_contract(contract, profile, config):
    checks, states, bases = [], [], []
    case = contract['facility_id']
    def add(name, expected, calculated, period=None):
        checks.append(score(case + ':' + str(len(checks) + 1), case, name, expected, calculated, period))
    index = timestamp(contract['index_at'])
    event = default_time(profile)
    low, high, _ = FAMILIES[contract['family']]
    add('principal_within_assigned_panel', True, low * 100 <= contract['principal_or_commitment_cents'] <= high * 100)
    balances = [(index, contract['principal_or_commitment_cents'])]
    if contract['family'] not in REVOLVERS:
        expected, calculated = term_oracle(contract), term_candidate(contract)
        add('maturity_not_greater_than_amortization', True,
            contract['contractual_maturity_months'] <= contract['amortization_months'])
        for e, a in zip(expected, calculated):
            for key in ('interest_cents', 'payment_cents', 'principal_receipt_cents', 'closing_cents'):
                add('contract_' + key, e[key], a[key], e['period'])
        # A maturity residual is a contractual amount, distinct from a realized
        # path under default. This avoids treating future renewal as payment.
        add('contractual_maturity_residual_cents', expected[-1]['closing_cents'], calculated[-1]['closing_cents'])
        contract['contractual_residual_at_maturity_cents'] = expected[-1]['closing_cents']
        contract['automatic_refinancing_assumed'] = False
        actual = contract['principal_or_commitment_cents']
        for n in range(1, config['periods'] + 1):
            at = index + timedelta(days=config['monthly_step_days'] * n)
            principal_receipt = 0 if event and at >= event else expected[n - 1]['principal_receipt_cents']
            opening = actual
            actual -= principal_receipt
            state = {'facility_id': case, 'period': n, 'at': iso(at), 'opening_drawn_cents': opening,
                     'principal_draw_cents': 0, 'principal_repayment_cents': principal_receipt,
                     'closing_drawn_cents': actual, 'commitment_cents': None, 'available_cents': None,
                     'contract_rate': expected[n - 1]['rate'], 'default_has_occurred': bool(event and at >= event)}
            add('principal_conservation_cents', opening - principal_receipt, state['closing_drawn_cents'], n)
            states.append(state)
            balances.append((at, actual))
    else:
        key = config['seed'] + '|' + contract['borrower_id']
        limit = contract['principal_or_commitment_cents']
        actual = limit * (10 + stable_int(key, 'opening-drawn') % 71) // 100
        contract['opening_drawn_cents'] = actual
        balances = [(index, actual)]
        for n in range(1, config['periods'] + 1):
            at = index + timedelta(days=config['monthly_step_days'] * n)
            commitment = limit
            legally_open, contract_state = True, 'active'
            if contract['demand_called_period'] and n >= contract['demand_called_period']:
                commitment, legally_open, contract_state = 0, False, 'called_on_demand'
            elif contract['contractual_maturity_months'] and n >= contract['contractual_maturity_months']:
                renewal = contract['renewal_scenario']
                if renewal == 'not_renewed':
                    commitment, legally_open, contract_state = 0, False, 'expired_without_renewal'
                elif renewal == 'reduced':
                    commitment, contract_state = limit * 3 // 5, 'renewed_with_lower_limit'
                else:
                    contract_state = 'renewed_explicitly'
            defaulted = bool(event and at >= event)
            opening = actual
            draw = limit * (stable_int(key, 'draw-' + str(n)) % 21) // 100 if legally_open and not defaulted else 0
            repay = min(opening, limit * (stable_int(key, 'repay-' + str(n)) % 21) // 100) if not defaulted else 0
            # Rare observed-path stress has an over-limit draw. Keep the
            # evidence and flag the breach, never silently cap the balance.
            stress_draw = n == 5 and stable_int(key, 'overlimit-stress') % 17 == 0 and not defaulted
            if stress_draw:
                draw = max(draw, limit + limit // 20 - opening + repay)
            actual = opening + draw - repay
            collateral = make_collateral(contract, n, config) if contract['family'] == 'receivables_inventory_line' else None
            if collateral is not None:
                bases.append({'facility_id': case, 'period': n, 'at': iso(at), **collateral,
                              'expected_borrowing_base_cents': base_oracle(collateral),
                              'calculated_borrowing_base_cents': base_candidate(collateral)})
                add('borrowing_base_cents', base_oracle(collateral), base_candidate(collateral), n)
            available = candidate_availability(commitment, actual, collateral, legally_open)
            expected_available = oracle_availability(commitment, actual, collateral, legally_open)
            rate = contract['reset_annual_rate'] if contract['reset_period'] and n >= contract['reset_period'] else contract['annual_rate']
            interest = candidate_interest(opening, rate)
            expected_interest = cents(Decimal(opening) * Decimal(rate) / 12)
            utilization = actual / commitment if commitment else None
            state = {'facility_id': case, 'period': n, 'at': iso(at), 'opening_drawn_cents': opening,
                     'principal_draw_cents': draw, 'principal_repayment_cents': repay,
                     'closing_drawn_cents': actual, 'commitment_cents': commitment,
                     'commitment_headroom_cents': commitment - actual,
                     'available_cents': available, 'utilization': utilization,
                     'over_limit': actual > commitment, 'contract_state': contract_state,
                     'legally_open': legally_open, 'contract_rate': rate,
                     'interest_cents': interest, 'collateral_supported': collateral['supported'] if collateral else None,
                     'stress_draw': stress_draw, 'default_has_occurred': defaulted}
            add('principal_conservation_cents', opening + draw - repay, actual, n)
            add('available_cents', expected_available, available, n)
            add('interest_cents', expected_interest, interest, n)
            add('zero_commitment_utilization_is_null', True, commitment != 0 or utilization is None, n)
            add('over_limit_balance_preserved', actual > commitment, state['over_limit'], n)
            add('withdrawal_closed_after_demand_or_expiry', True, legally_open or draw == 0, n)
            states.append(state)
            balances.append((at, actual))
    ead = None
    if event:
        latest = max((at, amount) for at, amount in balances if at <= event)
        relevant = [row for row in states if timestamp(row['at']) <= event]
        initial = contract.get('opening_drawn_cents', contract['principal_or_commitment_cents'])
        independent = initial + sum(r['principal_draw_cents'] - r['principal_repayment_cents'] for r in relevant)
        add('modeled_default_exposure_cents', independent, latest[1])
        ead = {'facility_id': case, 'modeled_default_at': iso(event), 'ead_principal_cents': latest[1],
               'source_default_label': int(profile['source_default_12m']),
               'is_observed_lender_ead': False}
    return checks, states, bases, ead


def self_test():
    """Counterexamples test domain behavior and independent scorer detection."""
    checks = 0
    for amount, rate, periods in [(120000, '0', 12), (10000000, '.12', 24), (87332199, '.055', 180)]:
        assert candidate_payment(amount, rate, periods) == oracle_payment(amount, rate, periods)
        checks += 1
    collateral = {'supported': True, 'ar_carrying_cents': 0, 'ar_ineligible_cents': 0,
                  'inventory_carrying_after_booked_writeoffs_cents': 20000,
                  'expired_remaining_carrying_cents': 10000, 'additional_partial_impairment_cents': 0,
                  'ar_advance_rate': '.85', 'inventory_advance_rate': '.5',
                  'residual_reserve_cents': 0, 'residual_priority_claim_cents': 0}
    assert base_candidate(collateral) == base_oracle(collateral) == 5000
    checks += 1
    collateral['expired_remaining_carrying_cents'] = 20000
    assert base_candidate(collateral) == base_oracle(collateral) == 0
    checks += 1
    collateral['supported'] = False
    assert candidate_availability(10000, 1000, collateral, True) is None
    assert oracle_availability(10000, 1000, collateral, True) is None
    checks += 1
    assert candidate_availability(10000, 11000, None, True) == 0
    assert 11000 / 10000 > 1
    checks += 1
    assert candidate_availability(10000, 1000, collateral, False) == 0
    checks += 1
    assert not score('x', 'f', 'deliberately_wrong_availability', 100, 101)['matched']
    assert not score('x', 'f', 'missing_is_not_zero', None, 0)['matched']
    checks += 2
    # The first full run exposed this half-cent tie under binary float.
    assert candidate_interest(114554000, '.1410') == 1346010
    assert candidate_interest(114554000, '.1410') == cents(Decimal(114554000) * Decimal('.1410') / 12)
    checks += 2
    p = {'borrower_id': 'UNIT', 'facility_id': 'UNIT_F', 'source_assessment_id': 'UNIT_A',
         'family': 'owner_occupied_commercial_property', 'as_of': '2025-01-01T00:00:00Z',
         'source_default_12m': 0}
    c = make_contract(p, DEFAULT_CONFIG)
    c.update({'principal_or_commitment_cents': 10000000, 'contractual_maturity_months': 12,
              'amortization_months': 120, 'annual_rate': '.12', 'reset_annual_rate': '.12', 'reset_period': None})
    oracle = term_oracle(c)
    assert 0 < oracle[-1]['closing_cents'] < 10000000
    assert sum(r['principal_receipt_cents'] for r in oracle) + oracle[-1]['closing_cents'] == 10000000
    assert [(r['payment_cents'], r['closing_cents']) for r in term_candidate(c)] == [(r['payment_cents'], r['closing_cents']) for r in oracle]
    checks += 3
    return checks


def run(cohort_path, output_dir, config=None):
    cfg = {**DEFAULT_CONFIG, **(config or {})}
    if cfg['periods'] != 12 or cfg['monthly_step_days'] != 30 or cfg['horizon_days'] != 365:
        raise ValueError('This version fixes twelve 30-day states inside a 365-day horizon.')
    profiles = [json.loads(line) for line in Path(cohort_path).read_text().splitlines() if line]
    selected = [p for p in profiles if p.get('workflow_selected')]
    if not selected:
        raise ValueError('No selected complete-path cases.')
    if len({p['borrower_id'] for p in profiles}) != len(profiles):
        raise ValueError('One index case per borrower required.')
    if any(family(p) not in FAMILIES for p in profiles):
        raise ValueError('Unexpected assigned facility family.')
    for profile in profiles:
        event = default_time(profile)
        if bool(int(profile['source_default_12m'])) != bool(event):
            raise ValueError('Shared modeled event availability must match the retained source label.')
        if event and not (timestamp(profile['as_of']) < event <= timestamp(profile['maturity'])):
            raise ValueError('Modeled event must lie inside the retained 365-day outcome window.')
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'configuration.json').write_text(json.dumps(cfg, indent=2, sort_keys=True) + '\n')
    counts = defaultdict(Counter)
    contracts, states, bases, checks, eads, cases = [], [], [], [], [], []
    for profile in selected:
        contract = make_contract(profile, cfg)
        c, s, b, ead = evaluate_contract(contract, profile, cfg)
        contracts.append(contract)
        checks.extend(c)
        states.extend(s)
        bases.extend(b)
        if ead:
            eads.append(ead)
        failures = [row for row in c if not row['matched']]
        case = {'facility_id': profile['facility_id'], 'borrower_id': profile['borrower_id'],
                'source_assessment_id': profile['source_assessment_id'], 'family': family(profile),
                'language': profile['language'], 'evidence_pattern': profile['evidence_pattern'],
                'region': profile['region'], 'checks': len(c), 'mismatches': len(failures),
                'calculation_case_matched': not failures,
                'unsupported_availability_states': sum(r['available_cents'] is None for r in s) if family(profile) in REVOLVERS else 0,
                'over_limit_states': sum(r.get('over_limit', False) for r in s),
                'contract_residual_cents': contract.get('contractual_residual_at_maturity_cents'),
                'modeled_ead_cents': ead['ead_principal_cents'] if ead else None}
        cases.append(case)
        for dimension, value in (('family', family(profile)), ('language', profile['language']),
                                 ('evidence_pattern', profile['evidence_pattern']), ('region', profile['region']),
                                 ('sector', profile['sector'])):
            counter = counts[dimension + ':' + value]
            counter['cases'] += 1
            counter['matched_cases'] += int(not failures)
            counter['checks'] += len(c)
            counter['mismatches'] += len(failures)
            counter['unsupported_availability_states'] += case['unsupported_availability_states']
    grouped = {}
    for dim in ('family', 'language', 'evidence_pattern', 'region', 'sector'):
        grouped[dim] = [{'label': k.split(':', 1)[1], **dict(v)} for k, v in sorted(counts.items()) if k.startswith(dim + ':')]
    mismatch_types = Counter(r['check'] for r in checks if not r['matched'])
    revolver_states = [r for r in states if r['commitment_cents'] is not None]
    term_contracts = [r for r in contracts if r['family'] not in REVOLVERS]
    summary = {
        'study_id': VERSION, 'evaluation_type': 'completed generated-case calculation experiment',
        'scope': 'Generated facility-calculation scenario variant, joined to other modules by borrower and study identity but not interchangeable with their financial histories. Contracts and exposure paths are anchored to existing assessment IDs; no observed facility distribution, real product execution, predictive EAD validation or lender acceptance claim.',
        'cohort_borrowers': len(profiles), 'selected_borrowers': len(selected),
        'selection': 'Shared deterministic facility-balanced sample using workflow_selected; one index assessment per borrower. Exact selected counts appear below.',
        'assigned_panel_counts_full_cohort': dict(sorted(Counter(family(p) for p in profiles).items())),
        'selected_panel_counts': dict(sorted(Counter(family(p) for p in selected).items())),
        'contracts': len(contracts), 'monthly_exposure_states': len(states),
        'borrowing_base_states': len(bases), 'checks': len(checks),
        'matched_checks': sum(r['matched'] for r in checks), 'mismatch_checks': sum(not r['matched'] for r in checks),
        'matched_cases': sum(r['calculation_case_matched'] for r in cases),
        'mismatch_cases': sum(not r['calculation_case_matched'] for r in cases),
        'mismatch_types': dict(sorted(mismatch_types.items())),
        'matched_case_fraction': sum(r['calculation_case_matched'] for r in cases) / len(cases),
        'revolver_states': len(revolver_states),
        'revolver_known_availability_states': sum(r['available_cents'] is not None for r in revolver_states),
        'revolver_unknown_availability_states': sum(r['available_cents'] is None for r in revolver_states),
        'zero_commitment_states': sum(r['commitment_cents'] == 0 for r in revolver_states),
        'over_limit_states': sum(r['over_limit'] for r in revolver_states),
        'utilization_above_one_states': sum(r['utilization'] is not None and r['utilization'] > 1 for r in revolver_states),
        'borrowing_base_missing_states': sum(not r['supported'] for r in bases),
        'fully_expired_inventory_states': sum(r['expired_remaining_carrying_cents'] == r['inventory_carrying_after_booked_writeoffs_cents'] for r in bases),
        'floating_rate_contracts': sum(r['rate_type'] == 'floating' for r in contracts),
        'demand_contracts': sum(r['demand_feature'] for r in contracts),
        'contracts_with_positive_maturity_residual': sum(r['contractual_residual_at_maturity_cents'] > 0 for r in term_contracts),
        'modeled_ead_records': len(eads),
        'defaulted_selected_cases_without_modeled_event_time': sum(int(p['source_default_12m']) and not default_time(p) for p in selected),
        'subgroups': grouped, 'counterexample_checks': self_test(),
        'statistical_scope': 'Exact finite generated-case counts, without an inferential claim about lender populations.',
        'product_acceptance': 'not_evaluated', 'all_calculations_matched': all(r['matched'] for r in checks),
    }
    files = {'contracts.jsonl': contracts, 'monthly-exposures.jsonl': states,
             'borrowing-bases.jsonl': bases, 'scored-checks.jsonl': checks,
             'modeled-default-exposures.jsonl': eads, 'case-results.jsonl': cases}
    for name, records in files.items():
        emit(out / name, records)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2, sort_keys=True, allow_nan=False) + '\n')
    manifest = {'study_id': VERSION, 'input_cohort_sha256': digest(cohort_path),
                'generator_sha256': digest(__file__), 'source_records_modified': False,
                'scenario_identity': 'Facility records form their own generated scenario variant; other module histories are not substituted for these records.',
                'artifacts': {name: {'rows': len(rows), 'sha256': digest(out / name)} for name, rows in files.items()},
                'configuration_sha256': digest(out / 'configuration.json'), 'summary_sha256': digest(out / 'summary.json')}
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cohort', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--check', action='store_true')
    args = p.parse_args()
    if args.check:
        with tempfile.TemporaryDirectory(prefix='amlok-facility-check-') as tmp:
            summary = run(args.cohort, tmp)
            for source in Path(tmp).iterdir():
                target = args.out / source.name
                if not target.exists() or digest(source) != digest(target):
                    raise SystemExit('Stale generated facility artifact: ' + source.name)
    else:
        summary = run(args.cohort, args.out)
    print(json.dumps({k: summary[k] for k in ('study_id', 'selected_borrowers', 'checks', 'mismatch_checks',
                                             'mismatch_cases', 'modeled_ead_records', 'counterexample_checks')}, indent=2))


if __name__ == '__main__':
    main()
