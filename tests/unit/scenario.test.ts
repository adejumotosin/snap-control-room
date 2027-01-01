import { describe, expect, it } from "vitest";
import grid from "../../app/generated/scenario-grid.json";
import {
  governanceStatus,
  interpolate,
  isScenarioInputs,
  previewFromGrid,
  reviewRisk,
  type ScenarioGrid,
} from "../../app/lib/scenario";

const scenarioGrid = grid as unknown as ScenarioGrid;
const size = scenarioGrid.axis.length;
const indexOf = (reach: number, clarity: number, dosage: number) => {
  const at = (value: number) => scenarioGrid.axis.indexOf(value);
  return (at(reach) * size + at(clarity)) * size + at(dosage);
};

describe("interpolate", () => {
  it("returns the engine value exactly on grid points", () => {
    for (const [reach, clarity, dosage] of [
      [0, 0, 0],
      [0.6, 0.8, 0.5],
      [1, 1, 1],
      [0.3, 0.7, 0.3],
    ]) {
      const expected = scenarioGrid.fields.saturation[indexOf(reach, clarity, dosage)];
      expect(interpolate(scenarioGrid, "saturation", { reach, clarity, dosage })).toBeCloseTo(expected, 2);
    }
  });

  it("lies between neighbouring grid values", () => {
    const low = scenarioGrid.fields.adoption[indexOf(0.3, 0.6, 0.3)];
    const high = scenarioGrid.fields.adoption[indexOf(0.3, 0.7, 0.3)];
    const mid = interpolate(scenarioGrid, "adoption", { reach: 0.3, clarity: 0.65, dosage: 0.3 });
    expect(mid).toBeGreaterThanOrEqual(Math.min(low, high));
    expect(mid).toBeLessThanOrEqual(Math.max(low, high));
    expect(mid).toBeCloseTo((low + high) / 2, 1);
  });

  it("clamps inputs at the edges", () => {
    const edge = interpolate(scenarioGrid, "trust", { reach: 1, clarity: 1, dosage: 1 });
    expect(edge).toBeCloseTo(scenarioGrid.fields.trust[indexOf(1, 1, 1)], 2);
  });
});

describe("clarity response", () => {
  it("rises smoothly rather than jumping at 0.65", () => {
    const clarities = [0.3, 0.5, 0.6, 0.65, 0.7, 0.9];
    const informed = clarities.map((clarity) =>
      interpolate(scenarioGrid, "informed", { reach: 0.6, clarity, dosage: 0.4 }),
    );
    expect([...informed].sort((a, b) => a - b)).toEqual(informed);
    expect(informed[2]).toBeGreaterThan(20); // clarity 0.6: was 0% in v0.2
    expect(informed[4]).toBeLessThan(95); // clarity 0.7: was ~100% in v0.2
  });
});

describe("risk review and status", () => {
  it("mirrors the engine risk agent thresholds", () => {
    expect(reviewRisk(scenarioGrid, { reach: 0.5, clarity: 0.9, dosage: 0.7 }).decision).toBe("revise");
    expect(reviewRisk(scenarioGrid, { reach: 0.5, clarity: 0.5, dosage: 0.3 }).decision).toBe("revise");
    const mediumOnly = reviewRisk(scenarioGrid, { reach: 0.9, clarity: 0.9, dosage: 0.3 });
    expect(mediumOnly.decision).toBe("proceed_to_simulation");
    expect(mediumOnly.risks).toHaveLength(1);
  });

  it("blocks on risk before looking at saturation", () => {
    const risk = reviewRisk(scenarioGrid, { reach: 0.1, clarity: 0.9, dosage: 0.9 });
    expect(governanceStatus(scenarioGrid, 10, 0, risk)).toBe("blocked_by_risk_review");
  });

  it("uses the exported governance thresholds", () => {
    const ok = reviewRisk(scenarioGrid, { reach: 0.2, clarity: 0.9, dosage: 0.2 });
    const limit = scenarioGrid.thresholds.maximumSaturation;
    expect(governanceStatus(scenarioGrid, limit - 0.01, 0, ok)).toBe("pending_human_approval");
    expect(governanceStatus(scenarioGrid, limit, 0, ok)).toBe("blocked_pending_revision");
  });

  it("labels hosted previews as interpolated and never authorises deployment", () => {
    const preview = previewFromGrid(scenarioGrid, { reach: 0.62, clarity: 0.85, dosage: 0.45 });
    expect(preview.method).toBe("interpolated_engine_grid");
    expect(preview.real_deployment_authorised).toBe(false);
    expect(preview.grid?.runs).toBe(size ** 3);
  });
});

describe("isScenarioInputs", () => {
  it("accepts values from 0 to 1 and rejects everything else", () => {
    expect(isScenarioInputs({ reach: 0, clarity: 1, dosage: 0.5 })).toBe(true);
    expect(isScenarioInputs({ reach: -0.1, clarity: 1, dosage: 0.5 })).toBe(false);
    expect(isScenarioInputs({ reach: 0.2, clarity: Number.NaN, dosage: 0.5 })).toBe(false);
    expect(isScenarioInputs({ reach: "0.2", clarity: 1, dosage: 0.5 })).toBe(false);
    expect(isScenarioInputs(null)).toBe(false);
  });
});
