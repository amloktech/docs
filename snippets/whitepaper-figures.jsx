export const PaperBars = ({ title, description, rows = [], series = [], unit = "", decimals = 2, max, sources = [], note }) => {
  const palette = ["#2454c5", "#14837d", "#9365c4", "#b06b23"];
  const values = rows.flatMap(row => series.map(item => row.values[item.key])).filter(value => typeof value === "number" && Number.isFinite(value));
  const extent = max || Math.max(1, ...values);
  const format = value => typeof value === "number" && Number.isFinite(value)
    ? `${value.toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}${unit ? (unit === "%" ? "%" : ` ${unit}`) : ""}`
    : "Not reported";
  return <figure className="lab-visual paper-figure" aria-label={title}>
    <figcaption>
      <h3 className="lab-chart-title">{title}</h3>
      {description && <p className="lab-chart-description">{description}</p>}
    </figcaption>
    {series.length > 1 && <ul className="lab-chart-legend">{series.map((item, index) => <li key={item.key}><span className="lab-chart-key" style={{ background: item.color || palette[index % palette.length] }} />{item.label}</li>)}</ul>}
    <div className="paper-bar-plot" aria-hidden="true">
      <div className="paper-bar-axis"><span /><div>{[0, .25, .5, .75, 1].map(tick => <span key={tick}>{(extent * tick).toLocaleString("en-US", { maximumFractionDigits: decimals })}</span>)}</div></div>
      {rows.map(row => <div className="paper-bar-row" key={row.label}>
        <span className="paper-bar-label">{row.label}</span>
        <div className="paper-bar-series">{series.map((item, index) => {
          const value = row.values[item.key];
          const valid = typeof value === "number" && Number.isFinite(value);
          return <div className="paper-bar-value-row" key={item.key}>
            <div className="paper-bar-track"><span style={{ width: valid ? `${Math.min(100, Math.max(0, value / extent * 100))}%` : "0%", background: item.color || palette[index % palette.length] }} /></div>
            <span className="paper-bar-number">{format(value)}</span>
          </div>;
        })}</div>
      </div>)}
    </div>
    {note && <p className="lab-chart-context">{note}</p>}
    <div className="paper-data-table" role="region" aria-label={`${title}: exact values`} tabIndex={0}>
      <table>
        <caption>Exact values{unit ? ` (${unit})` : ""}</caption>
        <thead><tr><th scope="col">Method or group</th>{series.map(item => <th scope="col" key={item.key}>{item.label}</th>)}</tr></thead>
        <tbody>{rows.map(row => <tr key={row.label}><th scope="row">{row.label}</th>{series.map(item => <td key={item.key}>{format(row.values[item.key])}</td>)}</tr>)}</tbody>
      </table>
    </div>
    {sources.length > 0 && <p className="paper-figure-sources">Sources: {sources.map((source, index) => <span key={source.url + (source.detail || "")}>{index > 0 ? " · " : ""}<a href={source.url}>{source.label}</a>{source.detail ? `, ${source.detail}` : ""}</span>)}</p>}
  </figure>;
};

export const PaperFlow = ({ title, description, steps = [], sources = [] }) => <figure className="lab-visual paper-figure" aria-label={title}>
  <figcaption><h3 className="lab-chart-title">{title}</h3>{description && <p className="lab-chart-description">{description}</p>}</figcaption>
  <ol className="paper-flow">{steps.map((step, index) => <li key={step.title}>
    <span className="paper-flow-number" aria-hidden="true">{index + 1}</span>
    <div><h4>{step.title}</h4><p>{step.body}</p></div>
  </li>)}</ol>
  {sources.length > 0 && <p className="paper-figure-sources">Sources: {sources.map((source, index) => <span key={source.url + (source.detail || "")}>{index > 0 ? " · " : ""}<a href={source.url}>{source.label}</a>{source.detail ? `, ${source.detail}` : ""}</span>)}</p>}
</figure>;
