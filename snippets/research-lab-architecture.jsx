export const LabArchitecture = () => {
  const layers = [
    {title: "Authorized evidence", question: "What can you observe?", detail: "Establish the subject, purpose, source permissions, history, and as-of time. Preserve original source references and distinguish missing data from a real zero.", output: "Evidence, provenance, and source coverage", limit: "A connected source does not establish complete financial visibility."},
    {title: "Financial meaning", question: "What happened economically?", detail: "Classify transactions, reconcile orders and settlements, and resolve supported relationships. Keep fees, reversals, transfers, and unresolved discrepancies visible.", output: "Reconciled events and supported relationships", limit: "An ambiguous match remains uncertain; a discrepancy is not proof of fraud."},
    {title: "Deterministic measures", question: "What can you calculate?", detail: "Apply versioned formulas to supported inputs. Carry the subject, unit, window, and missingness rule with each value. Separate business and personal evidence while avoiding double counting.", output: "Financial values and explicit unknowns", limit: "A model cannot supply an absent denominator or invent an obligation."},
    {title: "Risk and capacity", question: "What does the evidence support?", detail: "Evaluate credit risk separately from fraud indicators. Explore financing capacity under supported cash flow, stress assumptions, collateral evidence, and lender policy.", output: "Risk assessments and conditional capacity scenarios", limit: "A research score or scenario is not an institution's credit commitment."},
    {title: "Monitoring", question: "What has changed?", detail: "Update affected findings when new evidence arrives. Compare consistent sources before identifying financial change, then explain material signals with their evidence.", output: "Explained changes and review signals", limit: "A disconnected feed is a coverage event, not automatically revenue deterioration."},
    {title: "Institutional decision", question: "Who decides and acts?", detail: "The institution applies its policies and authority to the assessment. Its staff handle lending decisions, borrower outreach, and interventions in their own systems.", output: "Institution-controlled decisions and actions", limit: "Research does not authorize autonomous contact, adverse action, or funds movement."}
  ];
  return <figure className="lab-visual lab-architecture not-prose" aria-label="Explore the six research layers">
    <figcaption className="lab-chart-title">From evidence to an explained decision</figcaption>
    <p className="lab-chart-description">Follow all six layers, with each responsibility, output, and boundary shown below. Conceptual research architecture.</p>
    <ol className="lab-flow">
      {layers.map((layer, index) => <li key={layer.title}>
        <section className="lab-flow-detail" aria-label={layer.title}>
          <p className="lab-eyebrow">Layer {index + 1} of {layers.length}</p>
          <h3>{layer.title}</h3>
          <p className="lab-flow-question">{layer.question}</p>
          <p>{layer.detail}</p>
          <dl><dt>Output</dt><dd>{layer.output}</dd><dt>Boundary</dt><dd>{layer.limit}</dd></dl>
        </section>
        {index < layers.length - 1 && <span className="lab-flow-arrow" aria-hidden="true">↓</span>}
      </li>)}
    </ol>
  </figure>;
};
