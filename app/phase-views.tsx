"use client";

import { useMemo, useState } from "react";
import { SNAP_API_BASE } from "./config";
import type { DashboardData } from "./data";
import { calculateScenario } from "./scenario";

function WorkspaceHeader({
  phase,
  title,
  description,
  status,
}: {
  phase: string;
  title: string;
  description: string;
  status: string;
}) {
  return (
    <header className="workspace-header panel">
      <div>
        <span className="eyebrow">Phase {phase}</span>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      <span className="workspace-status">{status}</span>
    </header>
  );
}

export function RadarView({ data }: { data: DashboardData }) {
  const [query, setQuery] = useState("");
  const records = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    if (!normalized) return data.radar.records;
    return data.radar.records.filter((record) =>
      [record.title, record.excerpt, record.tags.join(" ")]
        .join(" ")
        .toLowerCase()
        .includes(normalized),
    );
  }, [data.radar.records, query]);

  return (
    <div className="view-stack">
      <WorkspaceHeader
        phase="01"
        title="Evidence Radar"
        description="Search the indexed evidence that grounds every downstream strategy and simulation."
        status="4 chunks indexed"
      />
      <section className="radar-layout">
        <article className="panel evidence-panel">
          <div className="search-box">
            <span aria-hidden="true">⌕</span>
            <label className="sr-only" htmlFor="evidence-search">Search indexed evidence</label>
            <input
              id="evidence-search"
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search themes, concerns, or source text"
              type="search"
              value={query}
            />
            <kbd>⌘ K</kbd>
          </div>
          <div className="evidence-meta">
            <span>{records.length} results</span>
            <span>Hashing embedder · 128 dimensions</span>
          </div>
          <div className="evidence-list">
            {records.map((record) => (
              <article className="evidence-row" key={record.id}>
                <div className="evidence-score">
                  <strong>{record.score.toFixed(2)}</strong>
                  <span>match</span>
                </div>
                <div className="evidence-copy">
                  <div><span>{record.id}</span><strong>{record.title}</strong></div>
                  <p>{record.excerpt}</p>
                  <div className="tag-row">
                    {record.tags.map((tag) => <span key={tag}>{tag}</span>)}
                  </div>
                </div>
              </article>
            ))}
            {records.length === 0 ? (
              <div className="empty-state">No evidence matches “{query}”.</div>
            ) : null}
          </div>
        </article>
        <aside className="panel radar-context">
          <span className="eyebrow">Active retrieval</span>
          <h2>Strategy context</h2>
          <p>{data.radar.query}</p>
          <dl>
            <div><dt>Documents received</dt><dd>4</dd></div>
            <div><dt>Duplicate records</dt><dd>0</dd></div>
            <div><dt>PII masking</dt><dd className="positive-text">Active</dd></div>
            <div><dt>Graph sync</dt><dd>Local only</dd></div>
          </dl>
          <div className="context-note">
            <span aria-hidden="true">i</span>
            <p>Evidence informs the strategy review. It does not automatically authorise a decision.</p>
          </div>
        </aside>
      </section>
    </div>
  );
}

export function TwinView({ data }: { data: DashboardData }) {
  return (
    <div className="view-stack">
      <WorkspaceHeader
        phase="02"
        title="Population Twin"
        description="Inspect the synthetic population produced by iterative proportional fitting."
        status="240 synthetic agents"
      />
      <section className="twin-summary-grid">
        <article className="panel compact-stat"><span>Fit status</span><strong className="positive-text">{data.twin.convergence}</strong><small>Maximum error 9.67e−9</small></article>
        <article className="panel compact-stat"><span>Iterations</span><strong>{data.twin.iterations}</strong><small>Tolerance 1e−8</small></article>
        <article className="panel compact-stat"><span>Seed cells</span><strong>12</strong><small>Four supplied margins</small></article>
        <article className="panel compact-stat"><span>Profile origin</span><strong className="small-value">Synthetic</strong><small>Not individual inference</small></article>
      </section>
      <section className="twin-layout">
        <article className="panel distribution-panel">
          <div className="section-heading compact"><div><span className="eyebrow">Population structure</span><h2>Marginal distributions</h2></div></div>
          <div className="distribution-grid">
            {data.twin.distributions.map((distribution) => (
              <div className="distribution-group" key={distribution.label}>
                <h3>{distribution.label}</h3>
                {distribution.values.map((item) => (
                  <div className="bar-row" key={item.name}>
                    <div><span>{item.name}</span><strong>{item.value}%</strong></div>
                    <div className="bar-track"><span style={{ width: `${item.value}%` }} /></div>
                  </div>
                ))}
              </div>
            ))}
          </div>
        </article>
        <aside className="panel value-panel">
          <div className="section-heading compact"><div><span className="eyebrow">Demo attributes</span><h2>Average value profile</h2></div></div>
          <div className="value-radar">
            {data.twin.valueProfile.map((item) => (
              <div className="value-row" key={item.name}>
                <span>{item.name}</span>
                <div className="bar-track"><i style={{ width: `${item.value}%` }} /></div>
                <strong>{item.value}</strong>
              </div>
            ))}
          </div>
          <div className="context-note"><span aria-hidden="true">!</span><p>These values are synthetic demo traits. They are not claims about real people.</p></div>
        </aside>
      </section>
    </div>
  );
}

export function ArchitectView({ data }: { data: DashboardData }) {
  return (
    <div className="view-stack">
      <WorkspaceHeader
        phase="03"
        title="Strategy Architect"
        description="Trace the intervention hypothesis, independent reviews, and operating guardrails."
        status="Simulation authorised"
      />
      <section className="architect-layout">
        <article className="panel strategy-card">
          <span className="eyebrow">Objective</span>
          <h2>{data.architect.objective}</h2>
          <div className="strategy-block">
            <span>Intervention</span>
            <strong>{data.architect.intervention}</strong>
          </div>
          <div className="strategy-block">
            <span>Hypothesis</span>
            <p>{data.architect.hypothesis}</p>
          </div>
        </article>
        <aside className="panel guardrail-card">
          <span className="eyebrow">Mandatory guardrails</span>
          <ol>
            {data.architect.guardrails.map((guardrail, index) => (
              <li key={guardrail}><span>{String(index + 1).padStart(2, "0")}</span>{guardrail}</li>
            ))}
          </ol>
        </aside>
      </section>
      <section className="review-grid">
        {data.architect.reviews.map((review) => (
          <article className="panel review-card" key={review.reviewer}>
            <div><span className="reviewer-mark">{review.reviewer.slice(0, 1)}</span><span>{review.reviewer}</span></div>
            <strong className={review.tone === "positive" ? "positive-text" : "cyan-text"}>{review.decision}</strong>
            <p>{review.note}</p>
          </article>
        ))}
        <article className="panel review-card evidence-review">
          <div><span className="reviewer-mark">E</span><span>Evidence context</span></div>
          <strong>3 source excerpts attached</strong>
          <p>Retrieved from trust, clarity, accessibility, and employment evidence.</p>
        </article>
      </section>
    </div>
  );
}

type ScenarioResult = {
  adoption: number;
  trust: number;
  saturation: number;
  status: "blocked" | "review";
};

function calculateScenarioResult(reach: number, clarity: number, dosage: number): ScenarioResult {
  const preview = calculateScenario({ reach, clarity, dosage });
  return {
    adoption: preview.adoption_rate,
    trust: preview.final_trust,
    saturation: preview.saturation_score,
    status: preview.governance_status.startsWith("blocked") ? "blocked" : "review",
  };
}

export function SimulationView() {
  const [reach, setReach] = useState(0.62);
  const [clarity, setClarity] = useState(0.85);
  const [dosage, setDosage] = useState(0.45);
  const [result, setResult] = useState<ScenarioResult>({
    adoption: 99.67,
    trust: 54.54,
    saturation: 94.48,
    status: "blocked",
  });
  const [runCount, setRunCount] = useState(5);
  const [isRunning, setIsRunning] = useState(false);

  const runPreview = async () => {
    setIsRunning(true);
    try {
      const response = await fetch(`${SNAP_API_BASE}/api/scenario/preview`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reach, clarity, dosage }),
      });
      if (!response.ok) throw new Error("Scenario preview failed");
      const preview = (await response.json()) as {
        adoption_rate: number;
        final_trust: number;
        saturation_score: number;
        governance_status: string;
      };
      setResult({
        adoption: preview.adoption_rate,
        trust: preview.final_trust,
        saturation: preview.saturation_score,
        status: preview.governance_status.startsWith("blocked") ? "blocked" : "review",
      });
    } catch {
      setResult(calculateScenarioResult(reach, clarity, dosage));
    } finally {
      setRunCount((value) => value + 1);
      setIsRunning(false);
    }
  };

  return (
    <div className="view-stack">
      <WorkspaceHeader
        phase="04"
        title="Simulation Lab"
        description="Adjust the intervention and preview how reach, clarity, and dosage affect outcomes."
        status={`${runCount} replications`}
      />
      <section className="simulation-layout">
        <aside className="panel scenario-controls">
          <div className="section-heading compact"><div><span className="eyebrow">Scenario controls</span><h2>Intervention parameters</h2></div></div>
          <div className="slider-stack">
            <label>
              <span><strong>Reach</strong><output>{Math.round(reach * 100)}%</output></span>
              <input aria-label="Reach" max="1" min="0" onChange={(event) => setReach(Number(event.target.value))} step="0.01" type="range" value={reach} />
            </label>
            <label>
              <span><strong>Clarity</strong><output>{Math.round(clarity * 100)}%</output></span>
              <input aria-label="Clarity" max="1" min="0" onChange={(event) => setClarity(Number(event.target.value))} step="0.01" type="range" value={clarity} />
            </label>
            <label>
              <span><strong>Dosage</strong><output>{Math.round(dosage * 100)}%</output></span>
              <input aria-label="Dosage" max="1" min="0" onChange={(event) => setDosage(Number(event.target.value))} step="0.01" type="range" value={dosage} />
            </label>
          </div>
          <button className="primary-button wide-button" disabled={isRunning} onClick={runPreview} type="button">{isRunning ? "Calculating…" : "Run scenario preview"} <span aria-hidden="true">→</span></button>
          <p className="control-caption">Preview calculations are directional. A real run uses the Python simulation engine.</p>
        </aside>
        <article className="panel simulation-result">
          <div className="simulation-decision">
            <div><span className="eyebrow">Predicted governance state</span><h2>{result.status === "blocked" ? "Blocked pending revision" : "Pending human approval"}</h2></div>
            <span className={result.status === "blocked" ? "result-orb blocked" : "result-orb review"}>{result.status === "blocked" ? "!" : "✓"}</span>
          </div>
          <div className="result-metrics">
            <div><span>Adoption</span><strong>{result.adoption}%</strong><i style={{ width: `${result.adoption}%` }} /></div>
            <div><span>Final trust</span><strong>{result.trust}%</strong><i style={{ width: `${result.trust}%` }} /></div>
            <div className={result.saturation >= 70 ? "danger-metric" : ""}><span>Saturation</span><strong>{result.saturation}</strong><i style={{ width: `${result.saturation}%` }} /></div>
          </div>
          <div className="threshold-line"><span>Safe saturation range</span><strong>&lt; 70</strong></div>
        </article>
      </section>
      <section className="panel model-note">
        <span>Model note</span>
        <p>Simulated outcomes compare assumptions. They do not forecast individual behaviour or authorise real deployment.</p>
        <strong>Seed 42 · 240 agents · 12 steps</strong>
      </section>
    </div>
  );
}

export function PersonasView({ data }: { data: DashboardData }) {
  return (
    <div className="view-stack">
      <WorkspaceHeader
        phase="05"
        title="Persona Forge"
        description="Explore privacy-preserving audience cohorts created from synthetic agents."
        status="5 aggregate personas"
      />
      <section className="persona-grid">
        {data.personas.map((persona) => (
          <article className="panel persona-card" key={persona.id}>
            <div className="persona-topline"><span>{persona.id}</span><span>{persona.cohortSize} agents</span></div>
            <div className="persona-avatar" aria-hidden="true">{persona.name.split(" ").map((word) => word[0]).join("").slice(0, 2)}</div>
            <h2>{persona.name}</h2>
            <dl>
              <div><dt>Primary information need</dt><dd>{persona.primaryNeed}</dd></div>
              <div><dt>Dominant demo value</dt><dd>{persona.dominantValue}</dd></div>
              <div><dt>Age mix</dt><dd>{persona.ageMix}</dd></div>
            </dl>
            <span className="permitted-chip">Aggregate research only</span>
          </article>
        ))}
        <article className="panel persona-privacy">
          <span className="privacy-lock" aria-hidden="true">◇</span>
          <span className="eyebrow">Privacy boundary</span>
          <h2>No individual personas</h2>
          <p>Small cohorts are suppressed. Names, contact details, precise addresses, and device identifiers are prohibited.</p>
        </article>
      </section>
    </div>
  );
}

export function GovernanceView({ data }: { data: DashboardData }) {
  const components = [
    { label: "Frequency pressure", value: 100, note: "7.39 mean exposures" },
    { label: "Mean fatigue", value: 81.6, note: "Above safe range" },
    { label: "Message concentration", value: 100, note: "Single intervention" },
  ];
  return (
    <div className="view-stack">
      <WorkspaceHeader
        phase="06"
        title="Governance Centre"
        description="Review stopping rules, subgroup gaps, saturation, and the immutable decision trail."
        status="Deployment blocked"
      />
      <section className="governance-hero panel">
        <div className="governance-score"><span>Saturation index</span><strong>{data.outcome.saturation}</strong><i>High</i></div>
        <div className="governance-copy">
          <span className="eyebrow">Decision</span>
          <h2>Pause exposure and revise the intervention.</h2>
          <p>The run crossed the maximum saturation threshold. Real deployment remains unauthorised regardless of simulated adoption.</p>
        </div>
        <div className="governance-seal"><span aria-hidden="true">×</span><strong>Blocked</strong><small>Human revision required</small></div>
      </section>
      <section className="governance-layout">
        <article className="panel component-card">
          <div className="section-heading compact"><div><span className="eyebrow">Index composition</span><h2>Why saturation is high</h2></div></div>
          <div className="component-list">
            {components.map((component) => (
              <div key={component.label}>
                <div><span>{component.label}</span><strong>{component.value}%</strong></div>
                <div className="bar-track danger-track"><i style={{ width: `${component.value}%` }} /></div>
                <small>{component.note}</small>
              </div>
            ))}
          </div>
        </article>
        <article className="panel threshold-card">
          <div className="section-heading compact"><div><span className="eyebrow">Guardrails</span><h2>Threshold review</h2></div></div>
          <div className="threshold-table">
            <div><span>Saturation score</span><strong className="danger-text">94.48 / 70 max</strong><i>Failed</i></div>
            <div><span>Group outcome gap</span><strong className="positive-text">1.35% / 25% max</strong><i>Passed</i></div>
            <div><span>Minimum cohort</span><strong className="positive-text">29 / 10 min</strong><i>Passed</i></div>
            <div><span>Human approval</span><strong>Not requested</strong><i>Pending</i></div>
          </div>
        </article>
      </section>
      <section className="panel audit-trail">
        <div className="section-heading compact"><div><span className="eyebrow">Audit trail</span><h2>Latest decision events</h2></div><span className="quiet-label">Append only</span></div>
        <div className="audit-row"><span>03:42:18</span><strong>Demo pipeline completed</strong><p>4 inputs and 4 outputs hashed</p><i>Recorded</i></div>
        <div className="audit-row"><span>03:42:17</span><strong>Governance gate evaluated</strong><p>Saturation threshold exceeded</p><i className="danger-text">Blocked</i></div>
        <div className="audit-row"><span>03:42:16</span><strong>Five replications aggregated</strong><p>Maximum group gap 1.35%</p><i>Recorded</i></div>
      </section>
    </div>
  );
}
