"use client";

import { useEffect, useState } from "react";
import type { DashboardData, PhaseKey } from "./data";
import { SNAP_API_BASE } from "./config";
import {
  ArchitectView,
  GovernanceView,
  PersonasView,
  RadarView,
  SimulationView,
  TwinView,
} from "./phase-views";

function MiniLine({ values }: { values: number[] }) {
  const points = values
    .map((value, index) => {
      const x = (index / (values.length - 1)) * 100;
      const y = 100 - value;
      return `${x},${y}`;
    })
    .join(" ");

  return (
    <svg
      className="mini-line"
      viewBox="0 0 100 100"
      preserveAspectRatio="none"
      role="img"
      aria-label="Saturation increased from 18 to 94 across twelve simulation steps"
    >
      <polyline points={points} fill="none" vectorEffect="non-scaling-stroke" />
    </svg>
  );
}

function Overview({ data, onNavigate }: { data: DashboardData; onNavigate: (phase: PhaseKey) => void }) {
  return (
    <div className="view-stack">
      <section className="hero-grid">
        <div className="hero-copy panel">
          <div className="eyebrow-row">
            <span className="eyebrow">Current run · {data.runId}</span>
            <span className="live-indicator"><span /> Pipeline complete</span>
          </div>
          <h1>From evidence to governed action.</h1>
          <p>
            Inspect what the system found, how the synthetic population responded,
            and why the current intervention cannot proceed.
          </p>
          <div className="hero-actions">
            <button className="primary-button" onClick={() => onNavigate("simulation")} type="button">
              Review simulation <span aria-hidden="true">↗</span>
            </button>
            <span className="timestamp">Generated {data.generatedAt}</span>
          </div>
        </div>

        <aside className="decision-card panel" aria-label="Governance decision">
          <div className="decision-topline">
            <span>Governance gate</span>
            <span className="severity-pill">High saturation</span>
          </div>
          <div>
            <div className="decision-score">94.48</div>
            <div className="decision-label">Saturation index</div>
          </div>
          <div className="decision-rule" />
          <div className="decision-status">
            <span className="blocked-mark" aria-hidden="true">×</span>
            <div>
              <strong>Deployment blocked</strong>
              <p>Pause exposure and revise frequency before human review.</p>
            </div>
          </div>
        </aside>
      </section>

      <section className="metric-grid" aria-label="Run metrics">
        {data.metrics.map((metric) => (
          <article className={`metric-card panel tone-${metric.tone}`} key={metric.label}>
            <span className="metric-label">{metric.label}</span>
            <strong>{metric.value}</strong>
            <span className="metric-detail">{metric.detail}</span>
          </article>
        ))}
      </section>

      <section className="pipeline panel">
        <div className="section-heading">
          <div>
            <span className="eyebrow">Pipeline</span>
            <h2>Six phases, one decision trail</h2>
          </div>
          <span className="quiet-label">Last run 18 seconds</span>
        </div>
        <div className="pipeline-track">
          {data.pipeline.map((item) => (
            <div className={`pipeline-step ${item.status}`} key={item.phase}>
              <span className="phase-node">{item.status === "complete" ? "✓" : "!"}</span>
              <div>
                <span>Phase {item.phase}</span>
                <strong>{item.label}</strong>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="lower-grid">
        <article className="outcome-card panel">
          <div className="section-heading compact">
            <div>
              <span className="eyebrow">Outcome pulse</span>
              <h2>What changed in simulation</h2>
            </div>
            <span className="status-chip">5 replications</span>
          </div>
          <div className="outcome-layout">
            <div className="outcome-figures">
              <div><span>Informed adoption</span><strong>{data.outcome.adoption}%</strong></div>
              <div><span>Final trust</span><strong>{data.outcome.trust}%</strong></div>
              <div><span>Group outcome gap</span><strong>{data.outcome.groupGap}%</strong></div>
            </div>
            <div className="chart-wrap">
              <div className="chart-labels"><span>100</span><span>50</span><span>0</span></div>
              <div className="chart-canvas">
                <div className="chart-grid" />
                <MiniLine values={data.outcome.exposureSeries} />
              </div>
            </div>
          </div>
          <div className="chart-footer">
            <span>S1</span><span>Simulation exposure by step</span><span>S12</span>
          </div>
        </article>

        <article className="artifacts-card panel">
          <div className="section-heading compact">
            <div>
              <span className="eyebrow">Artifacts</span>
              <h2>Latest outputs</h2>
            </div>
          </div>
          <div className="artifact-list">
            {data.artifacts.map((artifact) => (
              <div className="artifact-row" key={artifact.name}>
                <span className="artifact-phase">{artifact.phase.slice(0, 2).toUpperCase()}</span>
                <div><strong>{artifact.name}</strong><span>{artifact.phase} · {artifact.format}</span></div>
                <span className={artifact.status === "Blocked" ? "artifact-blocked" : "artifact-ready"}>
                  {artifact.status}
                </span>
              </div>
            ))}
          </div>
        </article>
      </section>
    </div>
  );
}

function ActivePhase({ phase, data, onNavigate }: { phase: PhaseKey; data: DashboardData; onNavigate: (phase: PhaseKey) => void }) {
  if (phase === "overview") return <Overview data={data} onNavigate={onNavigate} />;
  if (phase === "radar") return <RadarView data={data} />;
  if (phase === "twin") return <TwinView data={data} />;
  if (phase === "architect") return <ArchitectView data={data} />;
  if (phase === "simulation") return <SimulationView />;
  if (phase === "personas") return <PersonasView data={data} />;
  return <GovernanceView data={data} />;
}

export function DashboardShell({ data }: { data: DashboardData }) {
  const [activePhase, setActivePhase] = useState<PhaseKey>("overview");
  const [engineStatus, setEngineStatus] = useState<"checking" | "linked" | "offline">("checking");
  const currentLabel = data.navigation.find((item) => item.key === activePhase)?.label ?? "Overview";

  useEffect(() => {
    const controller = new AbortController();
    fetch(`${SNAP_API_BASE}/api/health`, { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error("Engine health check failed");
        setEngineStatus("linked");
      })
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === "AbortError") return;
        setEngineStatus("offline");
      });
    return () => controller.abort();
  }, []);

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand-block">
          <span className="brand-mark" aria-hidden="true"><i /><i /><i /><i /></span>
          <div><strong>SNAP</strong><span>Control Room</span></div>
        </div>
        <nav aria-label="Primary navigation">
          {data.navigation.map((item) => (
            <button
              className={activePhase === item.key ? "nav-item active" : "nav-item"}
              key={item.key}
              onClick={() => setActivePhase(item.key)}
              type="button"
            >
              <span>{item.phase}</span>
              {item.label}
            </button>
          ))}
        </nav>
        <div className="sidebar-footer">
          <span className="environment-dot" />
          <div><strong>{engineStatus === "linked" ? "Hosted API linked" : "Synthetic demo"}</strong><span>{engineStatus === "offline" ? "API offline" : "No personal data"}</span></div>
        </div>
      </aside>

      <div className="main-column">
        <header className="topbar">
          <div>
            <span className="breadcrumb">SNAP / {currentLabel}</span>
            <strong>{currentLabel}</strong>
          </div>
          <div className="topbar-actions">
            <span className={`mode-pill engine-${engineStatus}`}>
              {engineStatus === "linked" ? "API linked" : engineStatus === "checking" ? "Connecting API" : "API offline"}
            </span>
            <button className="icon-button" type="button" aria-label="Open activity log">•••</button>
            <span className="avatar" aria-label="Workspace owner">OA</span>
          </div>
        </header>
        <div className="page-content">
          <ActivePhase data={data} onNavigate={setActivePhase} phase={activePhase} />
        </div>
      </div>
    </main>
  );
}
