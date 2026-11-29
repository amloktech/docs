"""Counterexamples and publication checks for the financial review corrections."""
import json
import importlib.util
import tempfile
import math
from pathlib import Path
import re
import statistics
import unittest

from review_financial_definitions import *

ROOT = Path(__file__).resolve().parents[2]
SYNC_SPEC = importlib.util.spec_from_file_location('financial_sync', ROOT/'scripts/research/sync-financial-definitions.py')
SYNC = importlib.util.module_from_spec(SYNC_SPEC)
SYNC_SPEC.loader.exec_module(SYNC)


def cash(key, category, amount, **extra):
    return dict(cash_event_id=key, category=category, amount=amount, **extra)


class FinancialCounterexamples(unittest.TestCase):
    def test_refund_chargeback_recovery_and_reversal(self):
        sale = cash('sale','revenue.sales.goods',1000)
        self.assertEqual(operating_cash_flow([sale,cash('refund','refund.customer',-1000)]),0)
        self.assertEqual(operating_cash_flow([sale,cash('partial','refund.customer',-200)]),800)
        self.assertEqual(operating_cash_flow([sale,cash('cb','dispute.chargeback_debit',-1000)]),0)
        purchase = cash('purchase','expense.technology.software_subscription',-100)
        recovery = cash('recovery','refund.purchase',100,original_operating=True)
        self.assertEqual(operating_cash_flow([purchase,recovery]),0)
        self.assertEqual(operating_cash_flow([purchase,cash('rev','adjustment.reversal',100,original_operating=True)]),0)
        with self.assertRaises(Unsupported): operating_cash_flow([cash('u','refund.purchase',100)])

    def test_netted_processor_adjustments_and_duplicate_sources(self):
        payout=cash('deposit','transfer.processor_payout',880,matched_operating=True)
        records=[payout,payout,cash('gross','revenue.sales.goods',1000,cash_effect=False),
                 cash('refund','refund.customer',-100,cash_effect=False),
                 cash('fee','financial.fee.card_processing',-20,cash_effect=False)]
        self.assertEqual(operating_cash_flow(records),880)
        self.assertEqual(operating_cash_flow(records+[cash('later','refund.customer',-80)]),800)
        with self.assertRaises(Unsupported): operating_cash_flow([cash('u','transfer.processor_payout',880)])

    def test_capex_excludes_financial_investments(self):
        financial=[cash('s','investing.acquisition.security',-60000),
                   cash('d','investing.acquisition.deposit_investment',-30000),
                   cash('l','investing.acquisition.loan_advance',-10000)]
        self.assertEqual(free_cash_flow(100000, financial),100000)
        equipment=cash('e','investing.acquisition.equipment',-20000,supported_capex=True)
        self.assertEqual(free_cash_flow(100000, financial+[equipment,equipment]),80000)

    def test_revenue_adjustments_must_intersect_included_revenue(self):
        revenue=[dict(revenue_id='sale',included=1000,excluded_slices=[])]
        self.assertEqual(verified_revenue(revenue),1000)  # unrelated treasury loop is not an input
        revenue[0]['excluded_slices']=[(0,200),(100,250)]
        self.assertEqual(verified_revenue(revenue+revenue),750)
        with self.assertRaises(Unsupported): union_amount([(0,1100)],1000)

    def test_ar_union_before_concentration(self):
        invoices=[dict(invoice_id='bad',debtor='A',balance=100,excluded_slices=[(0,100),(0,100)]),
                  dict(invoice_id='good',debtor='B',balance=100,excluded_slices=[])]
        self.assertEqual(eligible_receivables(invoices,{}),100)
        self.assertEqual(eligible_receivables(invoices,{'B':70}),70)
        self.assertEqual(union_amount([(0,60),(40,80)],100),80)

    def test_inventory_order_and_booked_losses(self):
        lot=dict(lot_id='x',owned=True,carrying=200,excluded=100,incremental_impairment=0)
        self.assertEqual(collateral(0,eligible_inventory([lot]),.5),50)
        lot['excluded']=200
        self.assertEqual(collateral(0,eligible_inventory([lot]),.5),0)
        lot.update(carrying=100,excluded=0) # original 200 less booked 100; do not deduct again
        self.assertEqual(collateral(0,eligible_inventory([lot]),.5),50)
        lot.update(excluded=80,incremental_impairment=30)
        with self.assertRaises(Unsupported): eligible_inventory([lot])

    def test_guarantee_limit_and_shared_collectibility(self):
        guarantee=dict(guarantee_id='g',guarantor_id='person',remaining_limit=10000,allocated_support=500000)
        self.assertEqual(guarantee_coverage(100000,[guarantee],{'person':500000}),.1)
        other=dict(guarantee,guarantee_id='g2')
        with self.assertRaises(Unsupported): guarantee_coverage(100000,[guarantee,other],{'person':500000})
        with self.assertRaises(Unsupported): guarantee_coverage(0,[guarantee],{'person':500000})

    def test_debt_identity_and_refinance(self):
        one=dict(facility_id='A',installment_id='1',due_date='2026-12-01',principal=900,interest=100,fees=0)
        two=dict(one,facility_id='B')
        self.assertEqual(debt_service([one,two,one]),2000)
        payoff=dict(one,installment_id='payoff',principal=5000,interest=0)
        self.assertEqual(debt_service([one,two,payoff],{('A','1','2026-12-01')}),6000)
        with self.assertRaises(Unsupported): debt_service([one,dict(one,principal=950)])

    def test_settlement_uses_only_allocated_denominator(self):
        allocations=[dict(allocation_id='a',sale_id='s1',receipt_id='b',amount=100,delay_days=5)]
        self.assertEqual(settlement_delay(allocations,{'s1':100,'unmatched':100},{'b':100}),5)
        allocations.append(dict(allocation_id='b',sale_id='s1',receipt_id='b',amount=1,delay_days=5))
        with self.assertRaises(Unsupported): settlement_delay(allocations,{'s1':100},{'b':100})

    def test_circular_zero_resultant_and_minimum(self):
        with self.assertRaisesRegex(Unsupported,'UNBOUNDED'):
            circular_dispersion([0,2*math.pi/3,4*math.pi/3],3)
        self.assertEqual(circular_dispersion([0,0,0],3),0)
        with self.assertRaises(Unsupported): circular_dispersion([0,.1],2)

    def test_frozen_income_due_with_explicit_grace(self):
        self.assertEqual(income_interruption(15,10,2),3)
        self.assertEqual(income_interruption(15,10,0),5)
        with self.assertRaises(Unsupported): income_interruption(15,10,None)

    def test_shock_frozen_reference_and_recovery_completion(self):
        episodes=cash_shocks([100]*60+[50]*90+[90]*5,0)
        self.assertEqual(len(episodes),1)
        self.assertEqual(episodes[0].baseline,100)
        self.assertEqual(episodes[0].start,60)
        self.assertEqual(episodes[0].recovered,154)
        self.assertIsNone(cash_shocks([100]*60+[50]*90,0)[0].recovered)
        self.assertEqual(cash_shocks([100]*60+[50]+[90]*4+[None]+[90]*5,0)[0].recovered,70)
        with self.assertRaises(Unsupported): cash_shocks([100]*30,0)
        with self.assertRaises(Unsupported): cash_shocks([0]*100,0)

    def test_prefix_matches_direct_intervals(self):
        for values in ([1,2,9,11,15,22],[1e8+x for x in [1,2,9,11,15,22]]):
            states=prefix_moments(values)
            for a in range(len(values)-1):
                for b in range(a+2,len(values)+1):
                    self.assertAlmostEqual(prefix_sample_sd(states,a,b),statistics.stdev(values[a:b]),places=6)
        with self.assertRaises(Unsupported): prefix_sample_sd(prefix_moments([1,2]),0,1)

    def test_matching_prevents_reuse(self):
        self.assertTrue(validate_assignment([('p1','b1'),('p2','b2')]))
        for pairs in [[('p1','b1'),('p2','b1')],[('p1','b1'),('p1','b2')]]:
            with self.assertRaises(Unsupported): validate_assignment(pairs)

    def test_case_weighted_not_pooled(self):
        self.assertAlmostEqual(case_weighted_wape([.2,.1],[1,1]),.15)
        self.assertEqual((20+90)/(100+900),.11)
        for rates, expected in [([31.4,23.8],26.3),([22.8,18.4],19.8),([34.8,14.1],20.8),([21.4,13.6],16.1),([20.1,12.3],14.8)]:
            self.assertEqual(round(case_weighted_wape(rates,[12952,26978]),1),expected)


class PublicationConsistency(unittest.TestCase):
    def test_all_184_expressions_match_register_and_copies(self):
        register=json.loads((ROOT/'data/research-calculation-versions.json').read_text())
        metrics={r['key']:r for r in register['metrics']}
        self.assertEqual(len(metrics),184)
        spec=(ROOT/'research/resources/metric-specifications.mdx').read_text()
        for key, record in metrics.items():
            found=re.search(r'\*\*`'+re.escape(key)+r'`\*\*.*?<code>\{(".*?")\}</code>',spec,re.S)
            self.assertIsNotNone(found,key)
            self.assertEqual(json.loads(found.group(1)),record['expression'],key)
        taxonomy=(ROOT/'research/resources/metric-taxonomy.mdx').read_text()
        rows=json.loads(re.search(r'rows=\{(\[.*?\])\} formulaColumn',taxonomy).group(1))
        self.assertEqual({r['values'][1]:r['values'][5] for r in rows}, {k:v['expression'] for k,v in metrics.items()})
        for rel in ['whitepapers/01-transaction-reconciliation.mdx','whitepapers/04-lending-capacity.mdx']:
            source=(ROOT/rel).read_text()
            text_rows = re.findall(r'\*\*`([^`]+)`\*\*.*?```text\n(.*?)\n```',source,re.S)
            code_rows = [(k,json.loads(v)) for k,v in re.findall(r'\*\*`([^`]+)`\*\*.*?<code>\{(".*?")\}</code>',source,re.S)]
            self.assertEqual(len(text_rows)+len(code_rows),79 if '/01-' in rel else 58)
            for key, expression in text_rows+code_rows:
                self.assertEqual(expression,metrics[key]['expression'],f'{rel}:{key}')

    def test_preserved_hierarchy_and_vocabulary(self):
        hierarchy=json.loads((ROOT/'data/research-transaction-hierarchy.json').read_text())
        cats=hierarchy['categories']
        self.assertEqual(len({c['key'] for c in cats}),327)
        self.assertEqual(len({c['group_id'] for c in cats}),45)
        self.assertEqual(len({c['macro_id'] for c in cats}),14)
        self.assertEqual(len({c['display_group'] for c in cats}),40)
        for group in {c['group_id'] for c in cats}:
            self.assertEqual(len({c['macro_id'] for c in cats if c['group_id']==group}),1)
        for rel in ['whitepapers/01-transaction-reconciliation.mdx','research/resources/metric-specifications.mdx','research/resources/metric-taxonomy.mdx']:
            self.assertNotIn('processor_payout_matched',(ROOT/rel).read_text())
            self.assertNotIn('g_{L2}.\\text{unspecified}',(ROOT/rel).read_text())


class RegisterSynchronization(unittest.TestCase):
    def test_all_five_papers_are_current(self):
        self.assertEqual(SYNC.synchronize(ROOT, check=True), {})

    def test_stale_payload_is_detected_without_rewriting_matching_prose(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for relative in [SYNC.REGISTER,SYNC.SPEC,SYNC.TAXONOMY,*SYNC.PAPERS]:
                destination=root/relative
                destination.parent.mkdir(parents=True,exist_ok=True)
                destination.write_text((ROOT/relative).read_text())
            paper=Path('whitepapers/02-financial-event-credit.mdx')
            path=root/paper
            source=path.read_text()
            key,start,end,kind,value=next(r for r in SYNC.metric_payloads(source) if r[0]=='verified_gross_monthly_income')
            stale='obsolete expression'
            replacement=json.dumps(stale) if kind=='json' else stale
            changed=source[:start]+replacement+source[end:]+'\nProse preserves obsolete expression.\n'
            path.write_text(changed)
            self.assertEqual(SYNC.synchronize(root,check=True),{str(paper):[key]})
            self.assertEqual(path.read_text(),changed)
            self.assertEqual(SYNC.synchronize(root),{str(paper):[key]})
            self.assertIn('Prose preserves obsolete expression.',path.read_text())
            self.assertEqual(SYNC.synchronize(root,check=True),{})

    def test_unknown_key_or_duplicate_section_is_rejected(self):
        metrics={'known':{'expression':'correct'}}
        unknown='**`unknown`**\n\n```text\nold\n```'
        with self.assertRaises(ValueError): SYNC.render_paper(unknown,metrics,1)
        duplicate='**`known`**\n\n```text\nold\n```\n'*2
        with self.assertRaises(ValueError): SYNC.render_paper(duplicate,metrics,2)


if __name__=='__main__':
    unittest.main()
