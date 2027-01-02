import type { DashboardData } from "../../lib/dashboard";
import { WorkspaceHeader } from "../ui";

const percent = (value: number) => `${Math.round(value * 100)}%`;

export function ArchitectView({ architect }: { architect: DashboardData["architect"] }) {
  const { intervention } = architect;
  return (
    <div className="view-stack">
      <WorkspaceHeader
        phase="03"
        title="Strategy Architect"
        description="Trace the intervention hypothesis, independent reviews, and operating guardrails."
        status={architect.simulationAuthorised ? "Simulation authorised" : "Revision required"}
        tone={architect.simulationAuthorised ? "positive" : "danger"}
      />
      <section className="architect-layout">
        <article className="panel strategy-card">
          <span className="eyebrow">Objective</span>
          <h2>{architect.objective}</h2>
          <div className="strategy-block">
            <span>Intervention</span>
            <strong>{intervention.name}</strong>
          </div>
          <div className="strategy-block">
            <span>Parameters</span>
            <p>
              Reach {percent(intervention.reach)} · Clarity {percent(intervention.clarity)} · Dosage{" "}
              {percent(intervention.dosage)}
            </p>
          </div>
          <div className="strategy-block">
            <span>Hypothesis</span>
            <p>{architect.hypothesis}</p>
          </div>
        </article>
        <aside className="panel guardrail-card" aria-labelledby="guardrail-heading">
          <span className="eyebrow" id="guardrail-heading">
            Mandatory guardrails
          </span>
          <ol>
            {architect.guardrails.map((guardrail, index) => (
              <li key={guardrail}>
                <span aria-hidden="true">{String(index + 1).padStart(2, "0")}</span>
                {guardrail}
              </li>
            ))}
          </ol>
        </aside>
      </section>
      <section className="panel message-panel" aria-labelledby="messages-heading">
        <div className="section-heading compact">
          <div>
            <span className="eyebrow">Message variants</span>
            <h2 id="messages-heading">
              {architect.messages.length} framing{architect.messages.length === 1 ? "" : "s"} of the same campaign
            </h2>
          </div>
          <span className="status-chip">
            {architect.messageRotation === "round_robin" ? "Rotated per agent" : "Weighted by share"}
          </span>
        </div>
        <p className="panel-note">
          Every variant uses the campaign&apos;s reach, clarity and dosage. Each one speaks to a different concern from
          the evidence, so a person who sees the campaign repeatedly does not see the same message each time.
        </p>
        <ol className="message-list">
          {architect.messages.map((message) => (
            <li key={message.id}>
              <code>{message.id}</code>
              <div>
                <strong>{message.name}</strong>
                {message.summary ? <p>{message.summary}</p> : null}
              </div>
            </li>
          ))}
        </ol>
      </section>
      <section className="review-grid" aria-label="Reviews">
        {architect.reviews.map((review) => (
          <article className="panel review-card" key={review.reviewer}>
            <div>
              <span className="reviewer-mark" aria-hidden="true">
                {review.reviewer.slice(0, 1)}
              </span>
              <h3>{review.reviewer}</h3>
            </div>
            <strong className={review.passed ? "positive-text" : "danger-text"}>{review.decision}</strong>
            {review.risks.length > 0 ? (
              <ul>
                {review.risks.map((risk) => (
                  <li key={risk.risk}>
                    {risk.severity}: {risk.risk}
                  </li>
                ))}
              </ul>
            ) : review.recommendations.length > 0 ? (
              <ul>
                {review.recommendations.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            ) : (
              <p>No rule failures were found before simulation.</p>
            )}
          </article>
        ))}
        <article className="panel review-card evidence-review">
          <div>
            <span className="reviewer-mark" aria-hidden="true">
              E
            </span>
            <h3>Evidence context</h3>
          </div>
          <strong>
            {architect.evidence.length} source excerpt{architect.evidence.length === 1 ? "" : "s"} attached
          </strong>
          <ul>
            {architect.evidence.map((item) => (
              <li key={item.id}>
                {item.title} ({item.score.toFixed(2)})
              </li>
            ))}
          </ul>
        </article>
      </section>
    </div>
  );
}
