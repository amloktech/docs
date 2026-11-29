export const SupplementRecords = ({ columns, rows, formulaColumn = -1, titleColumn = 0, compactMetadata = false }) => <div>
  {rows.map(row => <section className="lab-visual" key={row.source_row}>
    <h3 className="lab-chart-title">{row.values[titleColumn]}</h3>
    <dl style={{display:'grid',gridTemplateColumns:compactMetadata ? 'minmax(0, 1.4fr) minmax(0, 2fr) minmax(0, 1.1fr) minmax(0, .7fr)' : 'repeat(auto-fit, minmax(min(100%, 180px), 1fr))',gap:compactMetadata ? '12px' : '14px 24px',margin:'20px 0 0'}}>
      {columns.map((column, i) => i !== titleColumn && i !== formulaColumn && <div key={column} style={{minWidth:0,overflowWrap:'anywhere'}}>
        <dt style={{fontSize:compactMetadata ? '11px' : '12px',color:'var(--lab-muted)',marginBottom:'4px'}}>{column.replaceAll('_',' ')}</dt>
        <dd style={{margin:0,padding:compactMetadata ? 0 : undefined,fontSize:compactMetadata ? '12px' : '14px'}}>{row.values[i] === null ? 'Not supplied' : typeof row.values[i] === 'number' ? Number(row.values[i].toPrecision(15)).toLocaleString('en-US',{maximumFractionDigits:15}) : row.values[i]}</dd>
      </div>)}
    </dl>
    {formulaColumn >= 0 && <div className="lab-formula"><p><strong>Formula</strong></p><code style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>{row.values[formulaColumn]}</code></div>}
  </section>)}
</div>;

export const SupplementLines = ({ title, rows, columns, indices }) => {
  const colors=['#2454c5','#14837d'];
  const max=Math.max(...rows.flatMap(r=>indices.map(i=>r.values[i])))*1.1;
  const point=(r,k,i)=>`${54+k*620/Math.max(1,rows.length-1)},${240-r.values[i]/max*200}`;
  return <figure className="lab-visual" aria-label={title}>
    <figcaption><h3 className="lab-chart-title">{title}</h3><p className="lab-chart-description">Exact values and row labels follow below. The horizontal axis follows the displayed row order.</p></figcaption>
    <ul className="lab-chart-legend">{indices.map((i,k)=><li key={i}><span className="lab-chart-key" style={{background:colors[k]}}/>{columns[i].replaceAll('_',' ')}</li>)}</ul>
    <svg viewBox="0 0 720 285" role="img" aria-label={title} style={{width:'100%',height:'auto'}}>
      {[0,.25,.5,.75,1].map(t=><g key={t}><line x1="54" x2="674" y1={240-t*200} y2={240-t*200} stroke="currentColor" opacity=".12"/><text x="46" y={244-t*200} textAnchor="end" fontSize="11" fill="currentColor">{(max*t).toFixed(3)}</text></g>)}
      {indices.map((i,k)=><g key={i}><polyline points={rows.map((r,j)=>point(r,j,i)).join(' ')} fill="none" stroke={colors[k]} strokeWidth="2.5"/>{rows.map((r,j)=><circle key={j} cx={54+j*620/Math.max(1,rows.length-1)} cy={240-r.values[i]/max*200} r="4" fill={colors[k]}/>)}</g>)}
      {rows.map((r,j)=><text key={j} x={54+j*620/Math.max(1,rows.length-1)} y="266" textAnchor="middle" fontSize="11" fill="currentColor">{j+1}</text>)}
    </svg>
  </figure>;
};
