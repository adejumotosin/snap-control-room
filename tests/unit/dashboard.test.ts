import { describe, expect, it } from "vitest";
import { dashboardData, formatCheckValue, isBlocked, pipelineSteps, statusLabel } from "../../app/lib/dashboard";

describe("generated dashboard data", () => {
  it("is internally consistent", () => {
    const { personas, twin, simulation, governance } = dashboardData;
    const inPersonas = personas.items.reduce((total, item) => total + item.cohortSize, 0);
    expect(inPersonas + personas.suppressedAgents).toBe(twin.populationSize);
    expect(simulation.agents).toBe(twin.populationSize);
    expect(simulation.runs).toHaveLength(simulation.replications);
    expect(simulation.timeline).toHaveLength(simulation.steps);
    expect(governance.saturation.replicationScores).toHaveLength(simulation.replications);
    for (const item of personas.items) expect(item.cohortSize).toBeGreaterThanOrEqual(personas.minimumCohort);
  });

  it("reports message variants consistently", () => {
    const { architect, simulation, governance } = dashboardData;
    expect(simulation.messageMix.map((item) => item.id)).toEqual(architect.messages.map((item) => item.id));
    const total = simulation.messageMix.reduce((sum, item) => sum + item.share, 0);
    expect(total).toBeGreaterThan(99.5);
    expect(total).toBeLessThan(100.5);
    expect(governance.saturation.availableMessages).toBe(architect.messages.length);
  });

  it("never authorises real deployment", () => {
    expect(dashboardData.governance.realDeploymentAuthorised).toBe(false);
  });

  it("derives the pipeline from the gate", () => {
    const last = pipelineSteps(dashboardData).at(-1);
    expect(last?.status).toBe(isBlocked(dashboardData.governance.status) ? "blocked" : "complete");
  });
});

describe("formatting", () => {
  it("formats gate checks", () => {
    expect(
      formatCheckValue({ id: "maximum_group_outcome_gap", label: "", value: 0.0542, limit: 0.25, rule: "at_most", passed: true }),
    ).toBe("5.42% / 25% max");
    expect(formatCheckValue({ id: "minimum_cohort", label: "", value: 31, limit: 10, rule: "at_least", passed: true })).toBe(
      "31 / 10 min",
    );
    expect(statusLabel("blocked_by_risk_review")).toBe("Blocked by risk review");
  });
});
