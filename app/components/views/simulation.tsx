"use client";

import { useState } from "react";
import { SNAP_API_BASE } from "../../lib/config";
import { isBlocked, statusLabel, type DashboardData } from "../../lib/dashboard";
import {
  CHECK_LABELS,
  methodLabel,
  previewFromGrid,
  type ScenarioGrid,
  type ScenarioInputs,
  type ScenarioPreview,
} from "../../lib/scenario";
import { LineChart, WorkspaceHeader } from "../ui";

type Props = {
  simulation: DashboardData["simulation"];
  governance: DashboardData["governance"];
  grid: ScenarioGrid;
};

function committedPreview(simulation: Props["simulation"], governance: Props["governance"]): ScenarioPreview {
  return {
    preview_only: true,
    method: "committed_engine_run",
    inputs: simulation.intervention,
    adoption_rate: simulation.meanAdoption,
    informed_rate: simulation.meanInformed,
    final_trust: simulation.meanTrust,
    saturation_score: governance.saturation.score,
    maximum_group_outcome_gap: simulation.groupGap,
    mean_exposures: governance.saturation.components.meanExposures,
    failed_checks: governance.failedChecks.filter((id) => id !== "minimum_cohort"),
    risk_review: { decision: "proceed_to_simulation", risks: [] },
    governance_status: governance.status,
    real_deployment_authorised: false,
  };
}

const sliders: Array<{ key: keyof ScenarioInputs; label: string; hint: string }> = [
  { key: "reach", label: "Reach", hint: "Share of agents exposed per step" },
  { key: "clarity", label: "Clarity", hint: "How understandable the material is" },
  { key: "dosage", label: "Dosage", hint: "Message intensity per exposure" },
];

export function SimulationView({ simulation, governance, grid }: Props) {
  const [inputs, setInputs] = useState<ScenarioInputs>(simulation.intervention);
  const [result, setResult] = useState<ScenarioPreview>(() => committedPreview(simulation, governance));
  const [note, setNote] = useState<string>("");
  const [isRunning, setIsRunning] = useState(false);
  const threshold = grid.thresholds.maximumSaturation;
  const exposureLimit = grid.thresholds.maximumMeanExposures;

  const runPreview = async () => {
    setIsRunning(true);
    setNote("");
    try {
      const response = await fetch(`${SNAP_API_BASE}/api/scenario/preview`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(inputs),
      });
      if (!response.ok) throw new Error(`Scenario preview failed (${response.status})`);
      setResult((await response.json()) as ScenarioPreview);
    } catch {
      setResult(previewFromGrid(grid, inputs));
      setNote("The API could not be reached, so this result was interpolated in your browser from the same grid.");
    } finally {
      setIsRunning(false);
    }
  };

  const blocked = isBlocked(result.governance_status);
  const stale =
    result.inputs.reach !== inputs.reach ||
    result.inputs.clarity !== inputs.clarity ||
    result.inputs.dosage !== inputs.dosage;

  return (
    <div className="view-stack">
      <WorkspaceHeader
        phase="04"
        title="Simulation Lab"
        description="Adjust the intervention and preview how reach, clarity, and dosage affect outcomes."
        status={`${simulation.replications} replications · ${simulation.agents} agents`}
      />
      <section className="simulation-layout">
        <form
          className="panel scenario-controls"
          onSubmit={(event) => {
            event.preventDefault();
            void runPreview();
          }}
          aria-labelledby="controls-heading"
        >
          <div className="section-heading compact">
            <div>
              <span className="eyebrow">Scenario controls</span>
              <h2 id="controls-heading">Intervention parameters</h2>
            </div>
          </div>
          <div className="slider-stack">
            {sliders.map((slider) => {
              const percent = `${Math.round(inputs[slider.key] * 100)}%`;
              return (
                <div className="slider-field" key={slider.key}>
                  <span>
                    <label htmlFor={`slider-${slider.key}`}>{slider.label}</label>
                    <output aria-hidden="true">{percent}</output>
                  </span>
                  <input
                    aria-describedby={`hint-${slider.key}`}
                    aria-valuetext={percent}
                    id={`slider-${slider.key}`}
                    max="1"
                    min="0"
                    onChange={(event) =>
                      setInputs((value) => ({ ...value, [slider.key]: Number(event.target.value) }))
                    }
                    step="0.01"
                    type="range"
                    value={inputs[slider.key]}
                  />
                  <small className="slider-hint" id={`hint-${slider.key}`}>
                    {slider.hint}
                  </small>
                </div>
              );
            })}
          </div>
          <button className="primary-button wide-button" disabled={isRunning} type="submit">
            {isRunning ? "Calculating…" : "Run scenario preview"} <span aria-hidden="true">→</span>
          </button>
          <p className="control-caption">
            The hosted dashboard interpolates {grid.engine.runs.toLocaleString("en-GB")} precomputed engine runs
            (grid step {(grid.axis[1] - grid.axis[0]).toFixed(1)}). Point the dashboard at the local engine for an
            exact run.
          </p>
        </form>
        <article className="panel simulation-result" aria-live="polite" aria-busy={isRunning}>
          <div className="simulation-decision">
            <div>
              <span className="eyebrow">Predicted governance state</span>
              <h2>{statusLabel(result.governance_status)}</h2>
              <p className="method-label">
                {methodLabel(result, simulation.replications)}
                {stale ? " · sliders changed, run again to update" : ""}
              </p>
            </div>
            <span className={blocked ? "result-orb blocked" : "result-orb review"} aria-hidden="true">
              {blocked ? "!" : "✓"}
            </span>
          </div>
          {note ? <p className="method-note">{note}</p> : null}
          {result.risk_review.decision !== "revise" && result.failed_checks.length > 0 ? (
            <p className="blocked-reason">
              Blocked because of {result.failed_checks.map((id) => CHECK_LABELS[id] ?? id).join(" and ")}.
            </p>
          ) : null}
          {result.risk_review.risks.length > 0 ? (
            <ul className="risk-list" aria-label="Risk review findings">
              {result.risk_review.risks.map((risk) => (
                <li key={risk.risk}>
                  <strong>{risk.severity}</strong> {risk.risk}
                </li>
              ))}
            </ul>
          ) : null}
          <div className="result-metrics">
            <div>
              <span>Adoption</span>
              <strong>{result.adoption_rate}%</strong>
              <i aria-hidden="true" style={{ width: `${result.adoption_rate}%` }} />
            </div>
            <div>
              <span>Final trust</span>
              <strong>{result.final_trust}%</strong>
              <i aria-hidden="true" style={{ width: `${result.final_trust}%` }} />
            </div>
            <div className={result.saturation_score >= threshold ? "danger-metric" : ""}>
              <span>Saturation</span>
              <strong>{result.saturation_score}</strong>
              <i aria-hidden="true" style={{ width: `${result.saturation_score}%` }} />
            </div>
            <div className={result.mean_exposures > exposureLimit ? "danger-metric" : ""}>
              <span>Exposures per person</span>
              <strong>{result.mean_exposures.toFixed(1)}</strong>
              <i
                aria-hidden="true"
                style={{ width: `${Math.min(100, (result.mean_exposures / (exposureLimit * 2)) * 100)}%` }}
              />
            </div>
          </div>
          <div className="threshold-line">
            <span>
              Informed {result.informed_rate}% · group gap {result.maximum_group_outcome_gap}%
            </span>
            <strong>
              Limits: saturation &lt; {threshold} · exposures ≤ {exposureLimit}
            </strong>
          </div>
        </article>
      </section>
      <section className="panel outcome-card" aria-labelledby="timeline-heading">
        <div className="section-heading compact">
          <div>
            <span className="eyebrow">Committed demo run</span>
            <h2 id="timeline-heading">Step-by-step outcomes</h2>
          </div>
          <span className="status-chip">Seeds {simulation.runs.map((run) => run.seed).join(", ")}</span>
        </div>
        <LineChart
          caption="Mean across replications by simulation step"
          labels={simulation.timeline.map((row) => `S${row.step}`)}
          series={[
            { name: "Adoption %", values: simulation.timeline.map((row) => row.adoption) },
            { name: "Trust %", values: simulation.timeline.map((row) => row.trust), className: "series-cyan" },
            { name: "Fatigue %", values: simulation.timeline.map((row) => row.fatigue), className: "series-danger" },
          ]}
        />
        <div className="message-mix">
          <h3>
            Exposure share by message ·{" "}
            {simulation.messageRotation === "round_robin" ? "rotated per agent" : "weighted by share"}
          </h3>
          {simulation.messageMix.map((message) => (
            <div className="bar-row" key={message.id}>
              <div>
                <span>{message.name}</span>
                <strong>{message.share}%</strong>
              </div>
              <div className="bar-track" aria-hidden="true">
                <i style={{ width: `${message.share}%` }} />
              </div>
            </div>
          ))}
        </div>
        <table className="data-table">
          <caption className="sr-only">Results for each replication</caption>
          <thead>
            <tr>
              <th scope="col">Run</th>
              <th scope="col">Seed</th>
              <th scope="col">Adoption</th>
              <th scope="col">Trust</th>
              <th scope="col">Saturation</th>
            </tr>
          </thead>
          <tbody>
            {simulation.runs.map((run) => (
              <tr key={run.replication}>
                <th scope="row">{run.replication}</th>
                <td>{run.seed}</td>
                <td>{run.adoption}%</td>
                <td>{run.trust}%</td>
                <td className={run.saturation >= threshold ? "danger-text" : ""}>{run.saturation}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      <section className="panel model-note">
        <span>Model note</span>
        <p>
          Simulated outcomes compare assumptions. They do not forecast individual behaviour or authorise real
          deployment.
        </p>
        <strong>
          Seed {simulation.seed} · {simulation.agents} agents · {simulation.steps} steps
        </strong>
      </section>
    </div>
  );
}
