export type ScenarioPreview = {
  preview_only: true;
  adoption_rate: number;
  final_trust: number;
  saturation_score: number;
  governance_status: "blocked_pending_revision" | "pending_human_approval";
  real_deployment_authorised: false;
};

export type ScenarioInputs = {
  reach: number;
  clarity: number;
  dosage: number;
};

export function isScenarioInputs(value: unknown): value is ScenarioInputs {
  if (!value || typeof value !== "object") return false;
  const candidate = value as Record<string, unknown>;
  return ["reach", "clarity", "dosage"].every((key) => {
    const field = candidate[key];
    return typeof field === "number" && Number.isFinite(field) && field >= 0 && field <= 1;
  });
}

export function calculateScenario({ reach, clarity, dosage }: ScenarioInputs): ScenarioPreview {
  const exposurePressure = Math.min(1, reach * 1.25 + dosage * 0.65);
  const saturation = Number((100 * (0.54 * exposurePressure + 0.3 * dosage + 0.16)).toFixed(2));
  const adoption = Number(Math.min(99.9, 28 + clarity * 45 + reach * 31 - dosage * 7).toFixed(2));
  const trust = Number(Math.min(100, 34 + clarity * 31 - Math.max(0, dosage - 0.45) * 28).toFixed(2));
  const blocked = saturation >= 70;

  return {
    preview_only: true,
    adoption_rate: adoption,
    final_trust: trust,
    saturation_score: saturation,
    governance_status: blocked ? "blocked_pending_revision" : "pending_human_approval",
    real_deployment_authorised: false,
  };
}
