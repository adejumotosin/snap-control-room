import Link from "next/link";
import {
  formatTimestamp,
  isBlocked,
  pipelineSteps,
  statusLabel,
  type DashboardData,
} from "../../lib/dashboard";
import { LineChart } from "../ui";

export function OverviewView({ data }: { data: DashboardData }) {
  const { governance, simulation, radar, twin, personas } = data;
  const blocked = isBlocked(governance.status);
  const steps = pipelineSteps(data);
  const saturation = governance.saturation;
  const metrics = [
    { label: "Evidence", value: String(radar.chunksStored), detail: "chunks indexed", tone: "neutral" },
    { label: "Population", value: String(twin.populationSize), detail: "synthetic agents", tone: "positive" },
    {
      label: "Replications",
      value: String(simulation.replications),
      detail: "seeded simulation runs",
      tone: "neutral",
    },
    {
      label: "Governance",
      value: blocked ? "Blocked" : "Review",
      detail: blocked ? "revision required" : "awaiting human approval",
      tone: blocked ? "warning" : "positive",
    },
  ] as const;
  const artifacts = [
    { phase: "Radar", name: "Evidence index", format: "JSONL", ready: radar.chunksStored > 0 },
    { phase: "Twin", name: "Synthetic population", format: "JSONL", ready: twin.converged },
    { phase: "Architect", name: "Strategy review", format: "JSON", ready: data.architect.simulationAuthorised },
    { phase: "Simulation", name: "Aggregate summary", format: "JSON", ready: simulation.runs.length > 0 },
    { phase: "Personas", name: "Aggregate cohorts", format: "JSON", ready: personas.items.length > 0 },
    { phase: "Governance", name: "Saturation assessment", format: "JSON", ready: !blocked },
  ];

  return (
    <div className="view-stack">
      <section className="hero-grid">
        <div className="hero-copy panel">
          <div className="eyebrow-row">
            <span className="eyebrow">Current run · {data.run.runId ?? "not recorded"}</span>
            <span className="live-indicator">
              <span aria-hidden="true" /> Pipeline complete
            </span>
          </div>
          <h1>From evidence to governed action.</h1>
          <p>
            Inspect what the system found, how the synthetic population responded, and{" "}
            {blocked ? "why the current intervention cannot proceed." : "what a human reviewer must approve."}
          </p>
          <div className="hero-actions">
            <Link className="primary-button" href="/simulation">
              Review simulation <span aria-hidden="true">↗</span>
            </Link>
            <span className="timestamp">Generated {formatTimestamp(data.run.generatedAt)}</span>
          </div>
        </div>

        <aside className={blocked ? "decision-card panel" : "decision-card panel decision-pass"} aria-label="Governance decision">
          <div className="decision-topline">
            <span>Governance gate</span>
            <span className="severity-pill">{`${saturation.level.charAt(0).toUpperCase()}${saturation.level.slice(1)} saturation`}</span>
          </div>
          <div>
            <div className="decision-score">{saturation.score}</div>
            <div className="decision-label">
              Saturation index · {saturation.aggregation} of {saturation.replicationScores.length} runs
            </div>
          </div>
          <div className="decision-rule" />
          <div className="decision-status">
            <span className="blocked-mark" aria-hidden="true">
              {blocked ? "×" : "✓"}
            </span>
            <div>
              <strong>{blocked ? "Deployment blocked" : statusLabel(governance.status)}</strong>
              <p>{governance.recommendedAction}</p>
            </div>
          </div>
        </aside>
      </section>

      <section className="metric-grid" aria-label="Run metrics">
        {metrics.map((metric) => (
          <article className={`metric-card panel tone-${metric.tone}`} key={metric.label}>
            <span className="metric-label">{metric.label}</span>
            <strong>{metric.value}</strong>
            <span className="metric-detail">{metric.detail}</span>
          </article>
        ))}
      </section>

      <section className="pipeline panel" aria-labelledby="pipeline-heading">
        <div className="section-heading">
          <div>
            <span className="eyebrow">Pipeline</span>
            <h2 id="pipeline-heading">Six phases, one decision trail</h2>
          </div>
          <span className="quiet-label">
            {data.run.durationSeconds !== null ? `Last run ${data.run.durationSeconds.toFixed(1)} s` : "Run time not recorded"}
          </span>
        </div>
        <ol className="pipeline-track">
          {steps.map((item) => (
            <li className={`pipeline-step ${item.status}`} key={item.phase}>
              <span className="phase-node" aria-hidden="true">
                {item.status === "complete" ? "✓" : "!"}
              </span>
              <div>
                <span>Phase {item.phase}</span>
                <strong>{item.label}</strong>
                <span className="sr-only">{item.status === "complete" ? "complete" : "blocked"}</span>
              </div>
            </li>
          ))}
        </ol>
      </section>

      <section className="lower-grid">
        <article className="outcome-card panel" aria-labelledby="outcome-heading">
          <div className="section-heading compact">
            <div>
              <span className="eyebrow">Outcome pulse</span>
              <h2 id="outcome-heading">What changed in simulation</h2>
            </div>
            <span className="status-chip">{simulation.replications} replications</span>
          </div>
          <div className="outcome-layout">
            <div className="outcome-figures">
              <div>
                <span>Informed adoption</span>
                <strong>{simulation.meanAdoption}%</strong>
              </div>
              <div>
                <span>Final trust</span>
                <strong>{simulation.meanTrust}%</strong>
              </div>
              <div>
                <span>Group outcome gap</span>
                <strong>{simulation.groupGap}%</strong>
              </div>
            </div>
            <LineChart
              caption="Mean across replications by simulation step"
              labels={simulation.timeline.map((row) => `S${row.step}`)}
              series={[
                { name: "Adoption %", values: simulation.timeline.map((row) => row.adoption) },
                { name: "Fatigue %", values: simulation.timeline.map((row) => row.fatigue), className: "series-danger" },
              ]}
            />
          </div>
        </article>

        <article className="artifacts-card panel" aria-labelledby="artifacts-heading">
          <div className="section-heading compact">
            <div>
              <span className="eyebrow">Artifacts</span>
              <h2 id="artifacts-heading">Latest outputs</h2>
            </div>
          </div>
          <ul className="artifact-list">
            {artifacts.map((artifact) => (
              <li className="artifact-row" key={artifact.name}>
                <span className="artifact-phase" aria-hidden="true">
                  {artifact.phase.slice(0, 2).toUpperCase()}
                </span>
                <div>
                  <strong>{artifact.name}</strong>
                  <span>
                    {artifact.phase} · {artifact.format}
                  </span>
                </div>
                <span className={artifact.ready ? "artifact-ready" : "artifact-blocked"}>
                  {artifact.ready ? "Ready" : "Blocked"}
                </span>
              </li>
            ))}
          </ul>
        </article>
      </section>
    </div>
  );
}
