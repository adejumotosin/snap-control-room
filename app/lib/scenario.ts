// Scenario preview for the hosted dashboard.
//
// The old preview used an invented formula that disagreed with the engine by
// up to 70 points. This version interpolates a grid of *real* engine runs
// (app/generated/scenario-grid.json, produced by `snap.py export-dashboard`)
// and labels the result as interpolated. The local FastAPI engine returns
// method "engine_run" instead: one full simulation per request.

import type { GovernanceStatus } from "./dashboard";

export type ScenarioInputs = { reach: number; clarity: number; dosage: number };

export type ScenarioGrid = {
  schemaVersion: number;
  version: string;
  method: string;
  axis: number[];
  order: ["reach", "clarity", "dosage"];
  engine: { agents: number; steps: number; replications: number; seed: number; runs: number };
  thresholds: { maximumSaturation: number; maximumGroupGap: number; maximumMeanExposures: number };
  riskRules: { maximumReach: number; maximumDosage: number; minimumClarity: number };
  fields: Record<GridField, number[]>;
};

export type GridField = "adoption" | "informed" | "trust" | "saturation" | "groupGap" | "exposures";

export type PreviewMethod = "engine_run" | "interpolated_engine_grid" | "committed_engine_run";

export type ScenarioPreview = {
  preview_only: true;
  method: PreviewMethod;
  inputs: ScenarioInputs;
  adoption_rate: number;
  informed_rate: number;
  final_trust: number;
  saturation_score: number;
  maximum_group_outcome_gap: number;
  mean_exposures: number;
  failed_checks: string[];
  risk_review: { decision: "revise" | "proceed_to_simulation"; risks: Array<{ severity: string; risk: string }> };
  governance_status: GovernanceStatus;
  real_deployment_authorised: false;
  grid?: { step: number; runs: number; replications: number };
};

export function isScenarioInputs(value: unknown): value is ScenarioInputs {
  if (!value || typeof value !== "object") return false;
  const candidate = value as Record<string, unknown>;
  return (["reach", "clarity", "dosage"] as const).every((key) => {
    const field = candidate[key];
    return typeof field === "number" && Number.isFinite(field) && field >= 0 && field <= 1;
  });
}

function bracket(axis: number[], value: number): { lower: number; upper: number; weight: number } {
  const last = axis.length - 1;
  if (value <= axis[0]) return { lower: 0, upper: 0, weight: 0 };
  if (value >= axis[last]) return { lower: last, upper: last, weight: 0 };
  let upper = 1;
  while (axis[upper] < value) upper += 1;
  const lower = upper - 1;
  return { lower, upper, weight: (value - axis[lower]) / (axis[upper] - axis[lower]) };
}

/** Trilinear interpolation over the flattened [reach][clarity][dosage] grid. */
export function interpolate(grid: ScenarioGrid, field: GridField, inputs: ScenarioInputs): number {
  const size = grid.axis.length;
  const values = grid.fields[field];
  const r = bracket(grid.axis, inputs.reach);
  const c = bracket(grid.axis, inputs.clarity);
  const d = bracket(grid.axis, inputs.dosage);
  const at = (ri: number, ci: number, di: number) => values[(ri * size + ci) * size + di];
  let total = 0;
  for (const [ri, rw] of [[r.lower, 1 - r.weight], [r.upper, r.weight]] as const) {
    for (const [ci, cw] of [[c.lower, 1 - c.weight], [c.upper, c.weight]] as const) {
      for (const [di, dw] of [[d.lower, 1 - d.weight], [d.upper, d.weight]] as const) {
        const weight = rw * cw * dw;
        if (weight > 0) total += weight * at(ri, ci, di);
      }
    }
  }
  return Number(total.toFixed(2));
}

/** Same rules as engine/phase3_architect/executive_agents/risk_agent.py (exported into the grid). */
export function reviewRisk(grid: ScenarioGrid, inputs: ScenarioInputs): ScenarioPreview["risk_review"] {
  const risks: Array<{ severity: string; risk: string }> = [];
  if (inputs.reach > grid.riskRules.maximumReach) {
    risks.push({ severity: "medium", risk: "Very high initial reach may create overexposure." });
  }
  if (inputs.dosage > grid.riskRules.maximumDosage) {
    risks.push({ severity: "high", risk: "Message dosage exceeds the safe demo threshold." });
  }
  if (inputs.clarity < grid.riskRules.minimumClarity) {
    risks.push({ severity: "high", risk: "Low clarity may produce uninformed participation." });
  }
  return {
    decision: risks.some((risk) => risk.severity === "high") ? "revise" : "proceed_to_simulation",
    risks,
  };
}

export type GateInputs = { saturation: number; groupGap: number; exposures: number };

/** Same checks as engine/phase6_governance/gate.py (without the persona cohort check). */
export function failedChecks(grid: ScenarioGrid, inputs: GateInputs): string[] {
  const failed: string[] = [];
  if (!(inputs.saturation < grid.thresholds.maximumSaturation)) failed.push("saturation_score");
  if (inputs.exposures > grid.thresholds.maximumMeanExposures) failed.push("mean_exposures");
  if (inputs.groupGap > grid.thresholds.maximumGroupGap) failed.push("maximum_group_outcome_gap");
  return failed;
}

export function governanceStatus(
  grid: ScenarioGrid,
  inputs: GateInputs,
  risk: ScenarioPreview["risk_review"],
): GovernanceStatus {
  if (risk.decision === "revise") return "blocked_by_risk_review";
  return failedChecks(grid, inputs).length === 0 ? "pending_human_approval" : "blocked_pending_revision";
}

export function previewFromGrid(grid: ScenarioGrid, inputs: ScenarioInputs): ScenarioPreview {
  const saturation = interpolate(grid, "saturation", inputs);
  const groupGap = interpolate(grid, "groupGap", inputs);
  const exposures = interpolate(grid, "exposures", inputs);
  const gate = { saturation, groupGap, exposures };
  const risk = reviewRisk(grid, inputs);
  return {
    preview_only: true,
    method: "interpolated_engine_grid",
    inputs,
    adoption_rate: interpolate(grid, "adoption", inputs),
    informed_rate: interpolate(grid, "informed", inputs),
    final_trust: interpolate(grid, "trust", inputs),
    saturation_score: saturation,
    maximum_group_outcome_gap: groupGap,
    mean_exposures: exposures,
    failed_checks: failedChecks(grid, gate),
    risk_review: risk,
    governance_status: governanceStatus(grid, gate, risk),
    real_deployment_authorised: false,
    grid: {
      step: grid.axis[1] - grid.axis[0],
      runs: grid.engine.runs,
      replications: grid.engine.replications,
    },
  };
}

export const CHECK_LABELS: Record<string, string> = {
  saturation_score: "saturation at or above the limit",
  mean_exposures: "too many exposures per person",
  maximum_group_outcome_gap: "group outcome gap too wide",
  minimum_cohort: "a cohort below the minimum size",
};

export function methodLabel(preview: Pick<ScenarioPreview, "method" | "grid">, replications: number): string {
  if (preview.method === "engine_run") {
    return `Real engine run · ${replications} replications`;
  }
  if (preview.method === "committed_engine_run") {
    return `Committed demo run · ${replications} replications`;
  }
  const runs = preview.grid?.runs.toLocaleString("en-GB") ?? "precomputed";
  return `Interpolated from ${runs} engine runs (grid step ${preview.grid?.step.toFixed(1) ?? "0.1"})`;
}
