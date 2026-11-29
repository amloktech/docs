import { PaperBars } from '/snippets/whitepaper-figures.jsx';

export const ExtensionFigure = ({ figure }) => {
  const sources = {
    wp07: {label:'RP-2026-07',url:'/whitepapers/07-document-loss-models'},
    wp08: {label:'RP-2026-08',url:'/whitepapers/08-borrower-state-agents'},
    wp09: {label:'RP-2026-09',url:'/whitepapers/09-private-collaboration-transfer'},
    wp10: {label:'RP-2026-10',url:'/whitepapers/10-adaptive-defense-recourse'},
    wb06: {label:'RS-2026-06',url:'/research-lab/resources/lifecycle-results'},
    wb07: {label:'RS-2026-07',url:'/research-lab/resources/robustness-results'}
  };
  const one = (label,value) => ({label,values:{value}});
  const configs = {
    'applicant-ranking': {title:'All-applicant default-risk ranking',description:'AUROC for the 59,009-application out-of-time evaluation, including funded and rejected applications.',rows:[one('Funded-only estimator',0.859),one('DR-IPW + selection-adjusted GAM-24',0.881)],series:[{key:'value',label:'AUROC'}],max:1,decimals:3,sources:[sources.wp07,sources.wb06]},
    'applicant-bias': {title:'Borderline and declined-decile underestimation',description:'Magnitude of the source-reported D9-D10 probability bias. The signed values are -2.45 and -0.11 percentage points.',rows:[one('Funded-only estimator',2.45),one('Selection-adjusted estimator',0.11)],series:[{key:'value',label:'Underestimation magnitude'}],unit:'percentage points',max:3,decimals:2,sources:[sources.wp07,sources.wb06]},
    'refresh': {title:'Refresh-alert precision',description:'Precision is the share of alerts that identify a relevant pre-funding event. The selected method also reports 86.2% recall.',rows:[one('Static routing check',41.2),one('Beneficiary and new-obligation refresh',89.4)],series:[{key:'value',label:'Precision'}],unit:'%',max:100,decimals:1,sources:[sources.wp07,sources.wb06]},
    'lgd': {title:'Loss-given-default estimation error',description:'Mean absolute error on the loss fraction, expressed in percentage points. Lower is better.',rows:[one('Flat 45% LGD assumption',16.8),one('Hurdle-beta LGD model',5.4)],series:[{key:'value',label:'LGD mean absolute error'}],unit:'percentage points',max:20,decimals:1,sources:[sources.wp07]},
    'ead': {title:'Revolving-exposure underestimation',description:'Absolute size of the reported signed exposure bias: -22.4% for current drawn balance and -3.1% for the credit-conversion model.',rows:[one('Current drawn balance',22.4),one('Distressed credit-conversion model',3.1)],series:[{key:'value',label:'Underestimation magnitude'}],unit:'%',max:25,decimals:1,sources:[sources.wp07]},
    'raroc': {title:'Portfolio risk-adjusted return',description:'The reported portfolio comparison uses a 15.0% study hurdle. It is an experimental pricing constraint.',rows:[one('Static rate card',13.4),one('Expected-loss pricing',19.5),one('Study hurdle',15)],series:[{key:'value',label:'RAROC'}],unit:'%',max:25,decimals:1,sources:[sources.wp07,sources.wb06]},
    'state-nodes': {title:'Dependency-graph work by evidence change',description:'Share of the 13,535-node catalog recomputed for each source-reported event class. Figure 8.1A supplies the values.',rows:[one('Point-of-sale payout',4.1),one('Daily bank batch',6.2),one('Monthly general-ledger close',18.5),one('New security or tax-lien evidence',3.4),one('Full origination rebuild',100)],series:[{key:'value',label:'Nodes recomputed'}],unit:'%',max:100,decimals:1,sources:[sources.wp08]},
    'state-latency': {title:'Dependency-graph recomputation time',description:'The same evidence-change scenarios measured in milliseconds.',rows:[one('Point-of-sale payout',3.2),one('Daily bank batch',5.1),one('Monthly general-ledger close',14.6),one('New security or tax-lien evidence',4),one('Full origination rebuild',78.5)],series:[{key:'value',label:'Recomputation time'}],unit:'ms',max:80,decimals:1,sources:[sources.wp08]},
    'uplift': {title:'Outcome-specific uplift results',description:'The recovery result and renewal-income result use different outcomes. Their percentages are not interchangeable.',rows:[one('Distressed-principal recovery lift',11.4),one('Renewal net-interest-income lift',18.6)],series:[{key:'value',label:'Reported lift'}],unit:'%',max:20,decimals:1,sources:[sources.wp08,sources.wb06],note:'Figure 8.1B reports Qini = 0.318 for the intervention-ranking evaluation.'},
    'role-reliability': {title:'Reliability across six roles',description:'Source-reported aggregates from 2,400 multi-step workflows. Individual responsibilities are shown separately below.',rows:[{label:'A - Data and evidence',values:{tool:99.2,schema:99.9,abstention:99.6}},{label:'B - Financial and graph',values:{tool:99.4,schema:99.8,abstention:99.5}},{label:'C - Risk and collateral',values:{tool:98.8,schema:99.7,abstention:99.3}},{label:'D - Policy and capacity signals',values:{tool:99.6,schema:99.9,abstention:99.7}},{label:'E - Monitoring and investigation',values:{tool:98.1,schema:99.5,abstention:99.1}},{label:'F - Explainability',values:{tool:99.8,schema:99.8,abstention:99.4}}],series:[{key:'tool',label:'Tool precision'},{key:'schema',label:'Schema and reference validity'},{key:'abstention',label:'Abstention accuracy'}],unit:'%',max:100,decimals:1,sources:[sources.wp08]},
    'role-latency': {title:'Reported role latency',description:'Each bar is the source-reported p95 for that role. Individual role percentiles do not add to a workflow percentile.',rows:[one('A - Data and evidence',1.85),one('B - Financial and graph',1.42),one('C - Risk and collateral',1.64),one('D - Policy and capacity signals',1.38),one('E - Monitoring and investigation',3.15),one('F - Explainability',1.96)],series:[{key:'value',label:'Role p95'}],unit:'s',max:4,decimals:2,sources:[sources.wp08]},
    'recourse-capacity': {title:'Conditional capacity in the worked example',description:'The source example requests CAD 180,000. Each step changes verified evidence or an actionable financial condition.',rows:[one('Initial bank-only evidence',112000),one('Add processor and accounting evidence',168500),one('Also resolve CAD 14,500 tax arrears',196500)],series:[{key:'value',label:'Estimated capacity'}],unit:'CAD',max:200000,decimals:0,sources:[sources.wp10,sources.wb07],note:'The final estimate exceeds the example request by CAD 16,500. These are conditional study estimates, not promised terms.'},
    'recourse-rate': {title:'Conditional rate in the same example',description:'The final rate is 1.35 percentage points, or 135 basis points, below the initial estimate.',rows:[one('Initial bank-only evidence',14.90),one('Add processor and accounting evidence',13.95),one('Also resolve tax arrears',13.55)],series:[{key:'value',label:'Illustrative annual percentage rate'}],unit:'%',max:16,decimals:2,sources:[sources.wp10,sources.wb07]},
    'embedded-stages': {title:'Embedded-path stage budget',description:'The source allocates 66.1 milliseconds across four stages. This is a budget decomposition, not a sum of independently measured p99 values.',rows:[one('Borrower-state delta',5.1),one('TE-327 delta encoding',28),one('GAM-24 and capacity solver',19),one('Policy and refresh checks',14)],series:[{key:'value',label:'Stage allocation'}],unit:'ms',max:30,decimals:1,sources:[sources.wp10]},
    'embedded-percentiles': {title:'Reported embedded-path latency distribution',description:'Source-reported end-to-end percentiles for the evaluated path; the experimental target is 250 milliseconds.',rows:[one('Median (p50)',38.4),one('p95',54.2),one('p99',66.1)],series:[{key:'value',label:'Latency'}],unit:'ms',max:80,decimals:1,sources:[sources.wp10,sources.wb07]}
  };
  const config=configs[figure];
  return config ? <PaperBars {...config} /> : null;
};

export const PortfolioWaterfall = () => {
  const rows=[{label:'Fraud loss avoided',value:887},{label:'Credit expected loss avoided',value:707},{label:'Renewal net interest income',value:192},{label:'Recourse conversion income',value:246},{label:'Platform and operating assumption',value:-164}];
  let cumulative=0;
  const bars=rows.map(row=>{const start=cumulative;cumulative+=row.value;return {...row,start,end:cumulative};});
  bars.push({label:'Net annual benefit',value:1868,start:0,end:1868,total:true});
  const left=50,top=24,height=220,max=2250,width=760,step=112,barWidth=68;
  const y=value=>top+height-height*value/max;
  return <figure className="lab-visual paper-figure" aria-label="Portfolio economic scenario waterfall">
    <h3>Portfolio economic scenario</h3>
    <p>The paper models an annual CAD 1.868 million net benefit per CAD 100 million book. The components below are scenario contributions, not a guaranteed portfolio outcome.</p>
    <div style={{overflowX:'auto'}}><svg viewBox={`0 0 ${width} 345`} role="img" aria-label="Five signed contributions sum to CAD 1.868 million" style={{display:'block',width:'100%',minWidth:620}}>
      {[0,500,1000,1500,2000].map(tick=><g key={tick}><line x1={left} y1={y(tick)} x2={width-14} y2={y(tick)} stroke="#cbd5e1"/><text x={left-8} y={y(tick)+4} textAnchor="end" fontSize="11" fill="currentColor">{tick}</text></g>)}
      {bars.map((row,i)=><g key={row.label}><rect x={left+15+i*step} y={y(Math.max(row.start,row.end))} width={barWidth} height={Math.abs(y(row.start)-y(row.end))} fill={row.total?'#19365a':row.value<0?'#b45309':'#0f8f85'}/><text x={left+49+i*step} y={y(Math.max(row.start,row.end))-7} textAnchor="middle" fill="currentColor" fontSize="12">{row.value>0?'+':''}{row.value.toLocaleString()}</text><text x={left+49+i*step} y={top+height+20} textAnchor="middle" fontSize="11" fill="currentColor">{['Fraud','Credit loss','Renewal','Recourse','Operating','Net total'][i]}</text></g>)}
      <text x={left} y={315} fill="currentColor" fontSize="12">Annual contribution, CAD thousands</text>
    </svg></div>
    <table><caption>Exact scenario inputs, CAD</caption><thead><tr><th scope="col">Contribution</th><th scope="col">Annual amount</th></tr></thead><tbody>{bars.map(row=><tr key={row.label}><th scope="row">{row.label}</th><td>{row.value<0?'-':''}{(Math.abs(row.value)*1000).toLocaleString('en-CA',{minimumFractionDigits:2,maximumFractionDigits:2})}</td></tr>)}</tbody></table>
    <p>Source: <a href="/whitepapers/10-adaptive-defense-recourse">RP-2026-10, Figure 10.2B</a>; <a href="/research-lab/resources/robustness-results">RS-2026-07</a>.</p>
  </figure>;
};
