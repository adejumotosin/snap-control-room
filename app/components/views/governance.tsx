import {
  formatCheckValue,
  formatTime,
  humanise,
  isBlocked,
  statusLabel,
  type DashboardData,
} from "../../lib/dashboard";
import { BarTrack, WorkspaceHeader } from "../ui";

export function GovernanceView({ governance, run }: { governance: DashboardData["governance"]; run: DashboardData["run"] }) {
  const blocked = isBlocked(governance.status);
  const { saturation } = governance;
  const components = [
    {
      label: "Frequency pressure",
      value: saturation.components.frequencyPressure,
      note: `${saturation.components.meanExposures.toFixed(1)} mean exposures vs ${saturation.recommendedExposures} recommended; capped at 100%, so the gate also checks exposures directly · weight 45%`,
    },
    { label: "Mean fatigue", value: saturation.components.meanFatigue, note: "Accumulated agent fatigue · weight 30%" },
    {
      label: "Message concentration",
      value: saturation.components.messageConcentration,
      note:
        saturation.availableMessages <= 1
          ? "Single message variant, so this is always at maximum · weight 25%"
          : `How often each person saw the same one of ${saturation.availableMessages} variants (0% = evenly rotated) · weight 25%`,
    },
  ];
  const approvalCheck = { label: "Human approval", value: humanise(governance.humanApprovalStatus) };

  return (
    <div className="view-stack">
      <WorkspaceHeader
        phase="06"
        title="Governance Centre"
        description="Review stopping rules, subgroup gaps, saturation, and the hash-chained decision trail."
        status={blocked ? "Deployment blocked" : "Awaiting human approval"}
        tone={blocked ? "danger" : "positive"}
      />
      <section className={blocked ? "governance-hero panel" : "governance-hero panel governance-pass"}>
        <div className="governance-score">
          <span>Saturation index</span>
          <strong>{saturation.score}</strong>
          <i>{saturation.level}</i>
        </div>
        <div className="governance-copy">
          <span className="eyebrow">Decision</span>
          <h2>{blocked ? governance.recommendedAction : "Thresholds passed; human review required."}</h2>
          <p>
            Saturation is the {saturation.aggregation} of {saturation.replicationScores.length} replications (range{" "}
            {saturation.minScore}–{saturation.maxScore}). Each person saw the campaign{" "}
            {saturation.components.meanExposures.toFixed(1)} times on average against a limit of{" "}
            {saturation.recommendedExposures}. Real deployment remains unauthorised regardless of simulated adoption.
          </p>
        </div>
        <div className="governance-seal">
          <span aria-hidden="true">{blocked ? "×" : "✓"}</span>
          <strong>{statusLabel(governance.status)}</strong>
          <small>{blocked ? "Human revision required" : "Approval not yet requested"}</small>
        </div>
      </section>
      <section className="governance-layout">
        <article className="panel component-card" aria-labelledby="components-heading">
          <div className="section-heading compact">
            <div>
              <span className="eyebrow">Index composition</span>
              <h2 id="components-heading">Why saturation is {saturation.level}</h2>
            </div>
          </div>
          <div className="component-list">
            {components.map((component) => (
              <div key={component.label}>
                <div>
                  <span>{component.label}</span>
                  <strong>{component.value}%</strong>
                </div>
                <BarTrack className="danger-track" value={component.value} />
                <small>{component.note}</small>
              </div>
            ))}
            <div>
              <div>
                <span>Per-replication scores</span>
                <strong>{saturation.replicationScores.join(" · ")}</strong>
              </div>
            </div>
          </div>
        </article>
        <article className="panel threshold-card" aria-labelledby="threshold-heading">
          <div className="section-heading compact">
            <div>
              <span className="eyebrow">Guardrails</span>
              <h2 id="threshold-heading">Threshold review</h2>
            </div>
          </div>
          <table className="threshold-table">
            <caption className="sr-only">Governance threshold checks</caption>
            <tbody>
              {governance.checks.map((check) => (
                <tr key={check.id}>
                  <th scope="row">{check.label}</th>
                  <td className={check.passed ? "positive-text" : "danger-text"}>{formatCheckValue(check)}</td>
                  <td>{check.passed ? "Passed" : "Failed"}</td>
                </tr>
              ))}
              <tr>
                <th scope="row">{approvalCheck.label}</th>
                <td>{approvalCheck.value}</td>
                <td>Pending</td>
              </tr>
            </tbody>
          </table>
        </article>
      </section>
      <section className="panel audit-trail" id="audit-trail" aria-labelledby="audit-heading" tabIndex={-1}>
        <div className="section-heading compact">
          <div>
            <span className="eyebrow">Audit trail</span>
            <h2 id="audit-heading">Latest decision events</h2>
          </div>
          <span className={run.audit.valid ? "quiet-label positive-text" : "quiet-label danger-text"}>
            {run.audit.valid
              ? `Hash chain verified · ${run.audit.events} event${run.audit.events === 1 ? "" : "s"}`
              : "Hash chain broken"}
          </span>
        </div>
        <table className="audit-table">
          <caption className="sr-only">Most recent audit events</caption>
          <thead>
            <tr>
              <th scope="col">Time (WAT)</th>
              <th scope="col">Event</th>
              <th scope="col">Files hashed</th>
              <th scope="col">Outcome</th>
              <th scope="col">Event hash</th>
            </tr>
          </thead>
          <tbody>
            {run.audit.latest.map((event) => (
              <tr key={event.hash || event.timestamp}>
                <td>{formatTime(event.timestamp)}</td>
                <th scope="row">{humanise(event.eventType)}</th>
                <td>
                  {event.inputs} inputs · {event.outputs} outputs
                </td>
                <td className={event.status.startsWith("blocked") ? "danger-text" : ""}>{humanise(event.status)}</td>
                <td>
                  <code>{event.hash || "unchained"}</code>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {run.audit.headHash ? (
          <p className="audit-head">
            Head hash <code>{run.audit.headHash}</code>. Verify locally with{" "}
            <code>python engine/snap.py verify-audit</code>.
          </p>
        ) : null}
      </section>
    </div>
  );
}
