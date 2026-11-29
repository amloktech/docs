import { PaperBars, PaperFlow } from '/snippets/whitepaper-figures.jsx';

const papers = {
  capacity: [{ label: 'RP-2026-04', url: '/whitepapers/04-lending-capacity', detail: 'Capacity benchmark table and Figure 4.1' }],
  monitoring: [{ label: 'RP-2026-05', url: '/whitepapers/05-monitoring-investigation', detail: '600-case comparison table and Figure 5.1' }],
  catalog: [{ label: 'RP-2026-06', url: '/whitepapers/06-financial-evidence-catalog', detail: 'Catalog factorization and Figure 6.1' }],
};

const capacityRows = [
  { label: 'Three-month mean + frequency rules', values: { short: 31.4, established: 23.8, weighted: 26.3, recovery: 24.6, breach: 18.9 } },
  { label: 'Industry XGBoost + gross collateral', values: { short: 22.8, established: 18.4, weighted: 19.8, recovery: 24.6, breach: 12.4 } },
  { label: 'Uniform monthly transformer', values: { short: 34.8, established: 14.1, weighted: 20.8, recovery: 18.2, breach: 14.7 } },
  { label: 'AMLOK three-tier model + event timing', values: { short: 21.4, established: 13.6, weighted: 16.1, recovery: 14.8, breach: 9.4 } },
  { label: 'AMLOK supplier-stressed model + priority-adjusted collateral', values: { short: 20.1, established: 12.3, weighted: 14.8, recovery: 5.1, breach: 8.5 } },
];

export function CapacityRoutingFigure() {
  return <PaperFlow title="Figure 4.1 - Forecast routing" description="Match model complexity to the business history available at assessment." steps={[
    { title: 'Insufficient activity', body: 'Fewer than 30 annual operating transactions: the study assigns no autonomous capacity.' },
    { title: 'Short history', body: 'Less than 12 months: industry-and-province shrinkage with quantile boosting and conformal intervals. 12,952 active cases.' },
    { title: 'Established history', body: 'At least 12 months: monthly temporal forecasting with a causal event-timing head. 26,978 active cases.' },
    { title: 'Shared sizing constraints', body: 'Combine stressed debt coverage, a 13-week cash floor and supported collateral value.' },
  ]} sources={papers.capacity} />;
}

export function CapacityResultsFigures() {
  return <>
    <PaperBars title="Figure 4.2 - Forecast error by history length" description="Net-cash-flow WAPE. Lower is better. Short-history and established businesses remain separate." rows={capacityRows} series={[{ key: 'short', label: 'Under 12 months', color: '#b45309' }, { key: 'established', label: 'At least 12 months', color: '#1947d2' }]} unit="%" decimals={1} max={40} sources={papers.capacity} />
    <PaperBars title="Figure 4.3 - Overall forecast error" description="Case-weighted mean of short-history and established-history subgroup WAPEs (12,952 and 26,978 cases). Lower is better." rows={capacityRows} series={[{ key: 'weighted', label: 'Case-weighted subgroup WAPE' }]} unit="%" decimals={1} max={30} sources={papers.capacity} />
    <PaperBars title="Figure 4.4 - Collateral recovery error" description="Mean absolute percentage error of collateral recovery estimates. Lower is better." rows={capacityRows} series={[{ key: 'recovery', label: 'Recovery MAPE' }]} unit="%" decimals={1} max={30} sources={papers.capacity} />
    <PaperBars title="Figure 4.5 - Debt-service coverage breaches" description="Share of assessed cases that breach the study's DSCR requirement. Lower is better." rows={capacityRows} series={[{ key: 'breach', label: 'DSCR breach rate' }]} unit="%" decimals={1} max={20} sources={papers.capacity} note="The source figure uses a 10% research scenario reference. It is not a product policy or a guarantee." />
  </>;
}

const monitoringRows = [
  { label: 'Claude Sonnet 4.6', values: { rawF1: 61.4, calibratedF1: 69.8, rawFP: 2.41, calibratedFP: 1.08, rawHallucination: 3.1, calibratedHallucination: 0.6, rawBias: 28.4, calibratedBias: 3.1, rawStale: 18.9, calibratedStale: 0 } },
  { label: '72B open-weight comparator', values: { rawF1: 71.2, calibratedF1: 80.4, rawFP: 2.15, calibratedFP: 0.84, rawHallucination: 4.4, calibratedHallucination: 0.6, rawBias: 22.6, calibratedBias: 2.2, rawStale: 18.9, calibratedStale: 0 } },
  { label: 'DeepSeek V4 Pro', values: { rawF1: 77.4, calibratedF1: 77.6, rawFP: 1.48, calibratedFP: 1.19, rawHallucination: 2.7, calibratedHallucination: 0.8, rawBias: 19.5, calibratedBias: 2.8, rawStale: 18.9, calibratedStale: 0 } },
  { label: 'GPT-5.5', values: { rawF1: 80.1, calibratedF1: 84.3, rawFP: 1.82, calibratedFP: 0.88, rawHallucination: 1.9, calibratedHallucination: 0.3, rawBias: 24.2, calibratedBias: 2, rawStale: 18.9, calibratedStale: 0 } },
  { label: 'Gemini 3.1 Pro', values: { rawF1: 81.5, calibratedF1: 86.8, rawFP: 1.14, calibratedFP: 0.42, rawHallucination: 1.6, calibratedHallucination: 0.2, rawBias: 26.8, calibratedBias: 1.9, rawStale: 18.9, calibratedStale: 0 } },
];

const investigationMeasures = [
  ['F1', 'Finding the right financial issues', 'Case F1 balances precision and recall on 600 investigation cases. Higher is better.', '%', 1, 100, 'Change (pp)', 'For Gemini 3.1 Pro, the reported case F1 rises from 81.5% to 86.8%: a 5.3 percentage-point increase.'],
  ['FP', 'Reducing false financial alerts', 'Average false-positive flags per case in the same investigation test. Lower is better.', '', 2, 3, 'Change per case', 'For Gemini 3.1 Pro, false-positive flags fall from 1.14 to 0.42 per case, a reduction of 0.72 per case.'],
  ['Hallucination', 'Reducing unsupported factual claims', 'Reported unsupported-claim rate in the investigation test. Lower is better.', '%', 1, 5, 'Change (pp)', 'For Gemini 3.1 Pro, the reported rate falls from 1.6% to 0.2%, a reduction of 1.4 percentage points.'],
  ['Bias', 'Counterfactual name disparity', 'Absolute paired false-positive case-rate gap under the reference scoring definition. Lower is better.', 'percentage points', 1, 30, 'Change (pp)', 'This counterfactual name test measures a particular disparity; it does not establish fairness across all populations.'],
  ['Stale', 'Stale-feed false alerts', 'False monitoring alerts under the stale-feed test. Lower is better.', '%', 1, 20, 'Change (pp)', 'Zero describes the tested stale-feed configuration, not a guarantee for every monitoring condition.'],
];

export function InvestigationComparisonFigure({ measure = 'F1', numbered = false }) {
  const index = investigationMeasures.findIndex(item => item[0] === measure);
  if (index < 0) return null;
  const [key, title, description, unit, decimals, max, differenceLabel, takeaway] = investigationMeasures[index];
  return <PaperBars
    title={numbered ? `Figure 5.${index + 1} - ${title}` : title}
    description={description}
    rows={key === 'Stale' ? [{label:'Shared comparable-scope control',values:{rawStale:18.9,calibratedStale:0}}] : monitoringRows}
    series={[{ key: `raw${key}`, label: key === 'Stale' ? 'Unadjusted account scope' : 'Model-only assessment', color: '#64748b' }, { key: `calibrated${key}`, label: key === 'Stale' ? 'Comparable account scope' : 'AMLOK + same model', color: '#2454c5' }]}
    difference={{baselineKey: `raw${key}`, resultKey: `calibrated${key}`, label: differenceLabel, decimals}}
    unit={unit} decimals={decimals} max={max} sources={papers.monitoring}
    note={key === 'Stale' ? 'One shared deterministic scope-control test; these values are not independent results for each backbone.' : `${takeaway} Each pair compares the whole control stack with the same backbone. Model-family labels require exact run-manifest revisions. pp means percentage points.`}
  />;
}

export function MonitoringResultsFigures() {
  return <>{investigationMeasures.map(([key]) => <InvestigationComparisonFigure key={key} measure={key} numbered />)}</>;
}

export function CatalogCountFigures() {
  return <>
    <PaperBars title="Figure 6.1 - Catalog structure" description="Definition counts for the study's dimensions, metrics, groups, categories and cross-system attributes." rows={[
      { label: 'Dimensions', values: { count: 24 } }, { label: 'Metrics', values: { count: 184 } }, { label: 'Groups', values: { count: 45 } }, { label: 'Leaf categories', values: { count: 327 } }, { label: 'Cross-system attributes', values: { count: 150 } },
    ]} series={[{ key: 'count', label: 'Definitions' }]} unit="" decimals={0} max={350} sources={papers.catalog} />
    <PaperBars title="Figure 6.2 - Windowed attributes by transaction rail" description="The bank and card rails contribute 12,805 windowed attributes in total." rows={[
      { label: 'Bank cash-flow attributes', values: { count: 7044 } }, { label: 'Card-activity attributes', values: { count: 5761 } },
    ]} series={[{ key: 'count', label: 'Definitions' }]} unit="" decimals={0} max={8000} sources={papers.catalog} />
  </>;
}

export function CatalogEconomicFigure() {
  const rows = [
    { label: 'Fraud losses avoided', value: 765600, low: 0, high: 765600, color: '#0f766e', kind: 'Contribution' },
    { label: 'Credit losses avoided', value: 570400, low: 765600, high: 1336000, color: '#1947d2', kind: 'Contribution' },
    { label: 'Gross losses avoided', value: 1336000, low: 0, high: 1336000, color: '#1e3a5f', kind: 'Subtotal' },
    { label: 'Platform cost assumption', value: -115000, low: 1221000, high: 1336000, color: '#b91c1c', kind: 'Deduction' },
    { label: 'Review and API operations', value: -36400, low: 1184600, high: 1221000, color: '#b45309', kind: 'Deduction' },
    { label: 'Net annual benefit', value: 1184600, low: 0, high: 1184600, color: '#047857', kind: 'Total' },
  ];
  const money = value => `${value < 0 ? '-' : ''}CAD ${Math.abs(value).toLocaleString('en-CA', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  const y = value => 345 - value / 1500000 * 290;
  return <figure className="lab-visual paper-figure">
    <figcaption><h3 className="lab-chart-title">Figure 6.3 - Annual portfolio economics</h3><p className="lab-chart-description">The source's CAD 100 million origination scenario keeps fraud and credit benefits disjoint. Costs are scenario assumptions.</p></figcaption>
    <div style={{ overflowX: 'auto' }}>
      <svg viewBox="0 0 900 460" style={{ display: 'block', width: '100%', minWidth: '650px' }} role="img" aria-label="Waterfall showing 1,336,000 Canadian dollars of gross avoided losses, 151,400 dollars of costs and 1,184,600 dollars of net annual benefit.">
        {[0, 500000, 1000000, 1500000].map(v => <g key={v}><line x1="65" x2="885" y1={y(v)} y2={y(v)} stroke="currentColor" opacity="0.14" /><text x="58" y={y(v) + 4} textAnchor="end" fontSize="11" fill="currentColor">{v / 1000000}m</text></g>)}
        {rows.map((row, i) => <g key={row.label}>
          <rect x={85 + i * 134} y={y(row.high)} width="95" height={Math.max(2, y(row.low) - y(row.high))} fill={row.color} rx="2" />
          <text x={132.5 + i * 134} y={y(row.high) - 8} textAnchor="middle" fontSize="12" fill="currentColor">{`${row.value < 0 ? '-' : ''}${(Math.abs(row.value) / 1000).toFixed(1)}k`}</text>
          <text x={132.5 + i * 134} y="370" textAnchor="middle" fontSize="11" fill="currentColor">{row.label.split(' ').slice(0, 2).join(' ')}</text>
          <text x={132.5 + i * 134} y="387" textAnchor="middle" fontSize="11" fill="currentColor">{row.label.split(' ').slice(2).join(' ')}</text>
        </g>)}
        <text x="65" y="428" fontSize="12" fill="currentColor">Axis: CAD millions; bar labels: CAD thousands. Totals are not additional contributions.</text>
      </svg>
    </div>
    <div className="paper-data-table" role="region" aria-label="Portfolio scenario exact amounts" tabIndex={0}><table><caption>Exact amounts in the portfolio scenario</caption><thead><tr><th scope="col">Component</th><th scope="col">Role</th><th scope="col">Annual amount</th></tr></thead><tbody>{rows.map(row => <tr key={row.label}><th scope="row">{row.label}</th><td>{row.kind}</td><td>{money(row.value)}</td></tr>)}</tbody></table></div>
    <p className="paper-figure-sources">Source: <a href={papers.catalog[0].url}>RP-2026-06</a>, Figure 6.1 and portfolio equation. These scenario costs do not define current product prices.</p>
  </figure>;
}
