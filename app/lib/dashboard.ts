// Types for app/generated/dashboard.json, which is written by
// `python engine/snap.py export-dashboard` from real engine outputs.
// Nothing in the dashboard should display an engine figure that is not read
// from this file; engine/tests/test_dashboard_export.py fails if it drifts.

import generated from "../generated/dashboard.json";

export type GovernanceStatus =
  | "blocked_pending_revision"
  | "pending_human_approval"
  | "blocked_by_risk_review";

export type GateCheck = {
  id: string;
  label: string;
  value: number | null;
  limit: number;
  rule: "below" | "at_most" | "at_least";
  passed: boolean;
};

export type DashboardData = {
  schemaVersion: number;
  version: string;
  run: {
    generatedAt: string | null;
    durationSeconds: number | null;
    runId: string | null;
    audit: {
      valid: boolean;
      events: number;
      headHash: string | null;
      latest: Array<{
        timestamp: string;
        eventType: string;
        status: string;
        inputs: number;
        outputs: number;
        hash: string;
      }>;
    };
  };
  radar: {
    query: string;
    topK: number;
    documentsReceived: number;
    documentsUnique: number;
    chunksStored: number;
    embeddingBackend: string;
    embeddingDimension: number;
    storageBackend: string;
    graphChunksStored: number;
    records: Array<{
      id: string;
      chunkId: string;
      title: string;
      excerpt: string;
      source: string;
      score: number;
      tags: string[];
      usedInStrategy: boolean;
    }>;
  };
  twin: {
    converged: boolean;
    iterations: number;
    maximumMarginalError: number;
    tolerance: number;
    seedCells: number;
    marginalFields: number;
    populationSize: number;
    distributions: Array<{
      field: string;
      label: string;
      values: Array<{ name: string; target: number; actual: number }>;
    }>;
    valueProfile: Array<{ name: string; value: number }>;
  };
  architect: {
    objective: string;
    hypothesis: string;
    intervention: { name: string; reach: number; clarity: number; dosage: number };
    messages: Array<{ id: string; name: string; summary: string; share: number }>;
    messageRotation: "round_robin" | "weighted";
    guardrails: string[];
    recommendations: string[];
    simulationAuthorised: boolean;
    humanApprovalRequired: boolean;
    reviews: Array<{
      reviewer: string;
      decision: string;
      passed: boolean;
      risks: Array<{ severity: string; risk: string }>;
      recommendations: string[];
    }>;
    evidence: Array<{ id: string; title: string; score: number }>;
  };
  simulation: {
    agents: number;
    steps: number;
    replications: number;
    seed: number;
    intervention: { reach: number; clarity: number; dosage: number };
    meanAdoption: number;
    minAdoption: number;
    maxAdoption: number;
    meanInformed: number;
    meanTrust: number;
    groupGap: number;
    messageRotation: "round_robin" | "weighted";
    messageMix: Array<{ id: string; name: string; share: number }>;
    timeline: Array<{
      step: number;
      adoption: number;
      informed: number;
      trust: number;
      fatigue: number;
      exposures: number;
    }>;
    runs: Array<{ replication: number; seed: number; adoption: number; trust: number; saturation: number }>;
  };
  personas: {
    minimumCohort: number;
    suppressedAgents: number;
    cohortFields: string[];
    items: Array<{
      id: string;
      personaId: string;
      name: string;
      cohortSize: number;
      primaryNeed: string;
      dominantValue: string;
      ageMix: string;
    }>;
  };
  governance: {
    status: GovernanceStatus;
    thresholdsPassed: boolean;
    realDeploymentAuthorised: false;
    failedChecks: string[];
    recommendedAction: string;
    humanApprovalStatus: string;
    checks: GateCheck[];
    saturation: {
      score: number;
      level: "low" | "moderate" | "high";
      aggregation: "mean" | "max";
      threshold: number;
      replicationScores: number[];
      minScore: number;
      maxScore: number;
      recommendedAction: string;
      recommendedExposures: number;
      availableMessages: number;
      components: {
        meanExposures: number;
        frequencyPressure: number;
        meanFatigue: number;
        messageConcentration: number;
      };
    };
  };
};

export const dashboardData = generated as unknown as DashboardData;

export type PhaseKey =
  | "overview"
  | "radar"
  | "twin"
  | "architect"
  | "simulation"
  | "personas"
  | "governance";

export const navigation: Array<{ key: PhaseKey; label: string; phase: string; href: string }> = [
  { key: "overview", label: "Overview", phase: "00", href: "/" },
  { key: "radar", label: "Radar", phase: "01", href: "/radar" },
  { key: "twin", label: "Population Twin", phase: "02", href: "/twin" },
  { key: "architect", label: "Architect", phase: "03", href: "/architect" },
  { key: "simulation", label: "Simulation", phase: "04", href: "/simulation" },
  { key: "personas", label: "Persona Forge", phase: "05", href: "/personas" },
  { key: "governance", label: "Governance", phase: "06", href: "/governance" },
];

export function isBlocked(status: GovernanceStatus): boolean {
  return status !== "pending_human_approval";
}

export function statusLabel(status: GovernanceStatus): string {
  switch (status) {
    case "pending_human_approval":
      return "Pending human approval";
    case "blocked_by_risk_review":
      return "Blocked by risk review";
    default:
      return "Blocked pending revision";
  }
}

export function formatCheckValue(check: GateCheck): string {
  if (check.value === null) return "n/a";
  if (check.id === "maximum_group_outcome_gap") {
    return `${(check.value * 100).toFixed(2)}% / ${(check.limit * 100).toFixed(0)}% max`;
  }
  if (check.rule === "at_least") return `${check.value} / ${check.limit} min`;
  if (check.id === "mean_exposures") return `${check.value.toFixed(2)} / ${check.limit} max`;
  return `${check.value} / ${check.limit} max`;
}

export function formatTimestamp(iso: string | null): string {
  if (!iso) return "not recorded";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat("en-GB", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "Africa/Lagos",
    timeZoneName: "short",
  }).format(date);
}

export function formatTime(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    timeZone: "Africa/Lagos",
  }).format(date);
}

export function humanise(value: string): string {
  const text = value.replace(/_/g, " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

export type PipelineStep = { phase: string; label: string; status: "complete" | "blocked" };

export function pipelineSteps(data: DashboardData): PipelineStep[] {
  return [
    { phase: "01", label: "Radar", status: data.radar.chunksStored > 0 ? "complete" : "blocked" },
    { phase: "02", label: "Twin", status: data.twin.converged ? "complete" : "blocked" },
    { phase: "03", label: "Architect", status: data.architect.simulationAuthorised ? "complete" : "blocked" },
    { phase: "04", label: "Simulation", status: data.simulation.runs.length > 0 ? "complete" : "blocked" },
    { phase: "05", label: "Personas", status: data.personas.items.length > 0 ? "complete" : "blocked" },
    { phase: "06", label: "Governance", status: isBlocked(data.governance.status) ? "blocked" : "complete" },
  ];
}
