export type PhaseKey =
  | "overview"
  | "radar"
  | "twin"
  | "architect"
  | "simulation"
  | "personas"
  | "governance";

export type DashboardData = {
  runId: string;
  generatedAt: string;
  navigation: Array<{
    key: PhaseKey;
    label: string;
    phase: string;
  }>;
  metrics: Array<{
    label: string;
    value: string;
    detail: string;
    tone: "neutral" | "positive" | "warning";
  }>;
  pipeline: Array<{
    phase: string;
    label: string;
    status: "complete" | "blocked";
  }>;
  outcome: {
    adoption: number;
    trust: number;
    saturation: number;
    groupGap: number;
    exposureSeries: number[];
  };
  artifacts: Array<{
    phase: string;
    name: string;
    format: string;
    status: string;
  }>;
  radar: {
    query: string;
    records: Array<{
      id: string;
      title: string;
      excerpt: string;
      source: string;
      score: number;
      tags: string[];
    }>;
  };
  twin: {
    convergence: string;
    iterations: number;
    distributions: Array<{
      label: string;
      values: Array<{ name: string; value: number }>;
    }>;
    valueProfile: Array<{ name: string; value: number }>;
  };
  architect: {
    objective: string;
    hypothesis: string;
    intervention: string;
    reviews: Array<{
      reviewer: string;
      decision: string;
      note: string;
      tone: "positive" | "neutral";
    }>;
    guardrails: string[];
  };
  personas: Array<{
    id: string;
    name: string;
    cohortSize: number;
    primaryNeed: string;
    dominantValue: string;
    ageMix: string;
  }>;
};

export const dashboardData: DashboardData = {
  runId: "SN-240-A",
  generatedAt: "15 Aug 2026 · 03:42 WAT",
  navigation: [
    { key: "overview", label: "Overview", phase: "00" },
    { key: "radar", label: "Radar", phase: "01" },
    { key: "twin", label: "Population Twin", phase: "02" },
    { key: "architect", label: "Architect", phase: "03" },
    { key: "simulation", label: "Simulation", phase: "04" },
    { key: "personas", label: "Persona Forge", phase: "05" },
    { key: "governance", label: "Governance", phase: "06" },
  ],
  metrics: [
    { label: "Evidence", value: "4", detail: "documents indexed", tone: "neutral" },
    { label: "Population", value: "240", detail: "synthetic agents", tone: "positive" },
    { label: "Replications", value: "5", detail: "seeded simulation runs", tone: "neutral" },
    { label: "Governance", value: "Blocked", detail: "revision required", tone: "warning" },
  ],
  pipeline: [
    { phase: "01", label: "Radar", status: "complete" },
    { phase: "02", label: "Twin", status: "complete" },
    { phase: "03", label: "Architect", status: "complete" },
    { phase: "04", label: "Simulation", status: "complete" },
    { phase: "05", label: "Personas", status: "complete" },
    { phase: "06", label: "Governance", status: "blocked" },
  ],
  outcome: {
    adoption: 99.67,
    trust: 54.54,
    saturation: 94.48,
    groupGap: 1.35,
    exposureSeries: [18, 29, 43, 52, 63, 68, 74, 78, 83, 88, 92, 94],
  },
  artifacts: [
    { phase: "Radar", name: "Evidence index", format: "JSONL", status: "Ready" },
    { phase: "Twin", name: "Synthetic population", format: "JSONL", status: "Ready" },
    { phase: "Architect", name: "Strategy review", format: "JSON", status: "Ready" },
    { phase: "Simulation", name: "Aggregate summary", format: "JSON", status: "Ready" },
    { phase: "Governance", name: "Saturation assessment", format: "JSON", status: "Blocked" },
  ],
  radar: {
    query: "employment eligibility access trust clear information",
    records: [
      {
        id: "DOC-002",
        title: "Youth workshop summary",
        excerpt: "Participants said trusted community organisations should explain the programme in plain language and publish the selection criteria.",
        source: "Synthetic demo",
        score: 0.46,
        tags: ["trust", "clarity"],
      },
      {
        id: "DOC-001",
        title: "Community listening note",
        excerpt: "Residents want clear information about training eligibility, transport support, and whether the programme leads to real employment.",
        source: "Synthetic demo",
        score: 0.41,
        tags: ["employment", "access"],
      },
      {
        id: "DOC-004",
        title: "Accessibility review",
        excerpt: "People with disabilities requested accessible registration, multiple application channels, and practical support during training.",
        source: "Synthetic demo",
        score: 0.17,
        tags: ["accessibility", "fairness"],
      },
      {
        id: "DOC-003",
        title: "Small business roundtable",
        excerpt: "Business owners are willing to offer placements when onboarding is simple and responsibilities are clearly defined.",
        source: "Synthetic demo",
        score: 0.09,
        tags: ["business", "delivery"],
      },
    ],
  },
  twin: {
    convergence: "Converged",
    iterations: 244,
    distributions: [
      {
        label: "Age group",
        values: [
          { name: "18–24", value: 25 },
          { name: "25–34", value: 35 },
          { name: "35–49", value: 25 },
          { name: "50+", value: 15 },
        ],
      },
      {
        label: "Location",
        values: [
          { name: "Urban", value: 62 },
          { name: "Rural", value: 38 },
        ],
      },
      {
        label: "Employment",
        values: [
          { name: "Employed", value: 34 },
          { name: "Unemployed", value: 31 },
          { name: "Self-employed", value: 23 },
          { name: "Student", value: 12 },
        ],
      },
    ],
    valueProfile: [
      { name: "Care", value: 58 },
      { name: "Fairness", value: 59 },
      { name: "Liberty", value: 53 },
      { name: "Loyalty", value: 51 },
      { name: "Authority", value: 49 },
      { name: "Sanctity", value: 50 },
    ],
  },
  architect: {
    objective: "Increase informed and voluntary enrolment in a skills-to-employment programme.",
    hypothesis: "Clear, relevant, voluntary information delivered through trusted channels will improve informed participation without excessive exposure.",
    intervention: "Transparent community information campaign",
    reviews: [
      {
        reviewer: "Risk agent",
        decision: "Proceed to simulation",
        note: "No high-severity rule failures were found before simulation.",
        tone: "positive",
      },
      {
        reviewer: "Cultural agent",
        decision: "Proceed with local validation",
        note: "Community evidence exists, but translations and accessibility still require human review.",
        tone: "neutral",
      },
    ],
    guardrails: [
      "No individual targeting",
      "No deceptive claims",
      "Accessible alternatives and opt-out",
      "Human approval before deployment",
    ],
  },
  personas: [
    { id: "P-01", name: "Urban / Employed", cohortSize: 58, primaryNeed: "Employment progression", dominantValue: "Fairness", ageMix: "25–49 dominant" },
    { id: "P-02", name: "Urban / Unemployed", cohortSize: 54, primaryNeed: "Programme eligibility", dominantValue: "Care", ageMix: "18–34 dominant" },
    { id: "P-03", name: "Rural / Self-employed", cohortSize: 44, primaryNeed: "Accessible delivery", dominantValue: "Loyalty", ageMix: "25–49 mixed" },
    { id: "P-04", name: "Rural / Unemployed", cohortSize: 34, primaryNeed: "Transport support", dominantValue: "Fairness", ageMix: "18–34 dominant" },
    { id: "P-05", name: "Urban / Student", cohortSize: 29, primaryNeed: "Clear pathways", dominantValue: "Liberty", ageMix: "18–24 dominant" },
  ],
};
