# SNAP

SNAP is a runnable, safety-conscious toolkit for evidence retrieval, synthetic
population generation, strategy review, agent-based scenario simulation,
aggregate persona creation, and governance monitoring.

It is designed for research and planning with synthetic, public, licensed, or
properly consented data. It does not authorise individual psychographic
targeting, deceptive persuasion, or automated high-stakes decisions.

## What is implemented

| Phase | Capability | Default output |
| --- | --- | --- |
| 1. Radar | Multi-format ingestion, cleaning, PII masking, chunking, deterministic embeddings | `outputs/radar/` |
| 2. Twin | IPF/raking, reproducible synthetic population sampling, explicitly synthetic profiles | `outputs/twin/` |
| 3. Architect | Strategy, risk, and cultural-context reviews with traceable rules | `outputs/architect/` |
| 4. Simulation | Seeded multi-replication agent simulation and subgroup summaries | `outputs/simulation/` |
| 5. Deploy | Privacy-preserving aggregate personas and deployment gates | `outputs/deploy/` |
| 6. Governance | Saturation monitoring, subgroup gap metrics, file hashes, and audit logs | `outputs/governance/` |

The dependency-free simulation core is located under `mesa_simulation` and uses
Mesa-compatible model concepts. Mesa remains an optional extension rather than
a requirement for the demo.

## Five-minute start

Requirements: Python 3.11 or newer.

```bash
python -m venv .venv
```

Linux or macOS:

```bash
. .venv/bin/activate
python -m pip install -e .
python snap.py demo --clean
python -m unittest discover -s tests -v
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
python -m pip install -e .
python snap.py demo --clean
python -m unittest discover -s tests -v
```

The demo uses only synthetic repository data and local JSONL storage. No model
downloads, API keys, Docker services, or network connections are required.

## Infrastructure

Milvus and Neo4j are optional adapters. To start them:

```bash
cp .env.example .env
# Replace NEO4J_PASSWORD with a long random value.
docker compose up -d
```

Milvus is available on `localhost:19530`. Neo4j Browser is available on
`http://localhost:7474`. The volumes are persistent. Never expose database ports
directly to the public internet.

Install adapters when needed:

```bash
python -m pip install -e '.[databases]'
```

For semantic embeddings:

```bash
python -m pip install -e '.[ml]'
python -m phase1_radar.ingestion.ingest data/raw/demo_documents.jsonl \
  --embedding-backend sentence-transformers
```

The ML command downloads a model unless it is already cached. Approve the model
license, record a checksum, and evaluate it on representative local language
before production use.

## Run phases independently

### Phase 1: Radar

```bash
python -m phase1_radar.ingestion.ingest \
  data/raw/demo_documents.jsonl \
  --output outputs/radar

python -m phase1_radar.ingestion.search \
  --index outputs/radar/evidence_index.jsonl \
  --query "employment eligibility access trust" \
  --top-k 3
```

Accepted inputs are JSONL, JSON, CSV, TXT, and Markdown. The local hashing
embedder is a transparent baseline, not a replacement for an evaluated semantic
model.

### Phase 2: Twin

```bash
python -m phase2_twin.ipf.ipf_generator \
  --seed data/seed/population_seed.csv \
  --marginals data/seed/marginals.yaml \
  --output outputs/twin/agents_raw.jsonl

python -m phase2_twin.psychographic.moral_profiler \
  --input outputs/twin/agents_raw.jsonl \
  --output outputs/twin/agents.jsonl
```

The generated traits are labelled as synthetic demo attributes. Do not present
them as inferred facts about people. The R reference implementation is documented
in `phase2_twin/ipf/ipf_readme.md`.

### Phase 3: Architect

```bash
python -m phase3_architect.orchestrator \
  --scenario data/scenarios/employment_program.yaml \
  --output outputs/architect/strategy.json
```

### Phase 4: Simulation

```bash
python -m phase4_simulation.mesa_simulation.run_sim \
  --agents outputs/twin/agents.jsonl \
  --scenario data/scenarios/employment_program.yaml \
  --output outputs/simulation \
  --steps 12 \
  --replications 5
```

Results are stochastic but reproducible for the same input and seed. Simulated
outcomes are comparative estimates, not forecasts of individual behaviour.

### Phase 5: Aggregate personas

```bash
python -m phase5_deploy.persona_forge.persona_builder \
  --agents outputs/twin/agents.jsonl \
  --output outputs/deploy/personas.json \
  --minimum-cohort-size 10
```

Small cohorts are suppressed. The builder never creates individual personas.

### Phase 6: Governance

```bash
python -m phase6_governance.monitoring.saturation_index \
  --states outputs/simulation/replication_001/agent_states.jsonl \
  --output outputs/governance/saturation.json
```

## Data contracts

`phase2_twin/agents_schema.yaml` defines the agent contract and prohibited
fields. `phase6_governance/audit/audit_schema.yaml` defines the audit event.
Dashboard metrics and thresholds live under
`phase6_governance/monitoring/dashboard_definitions/metrics.yaml`.

## Validation before real use

At minimum:

1. Establish lawful data provenance, purpose limitation, retention, and deletion.
2. Measure ingestion precision and retrieval relevance on labelled examples.
3. Compare IPF outputs with held-out joint distributions, not only supplied margins.
4. Replace synthetic profiles with consented survey measures where applicable.
5. Calibrate behavioural rules against observed aggregate outcomes.
6. Report uncertainty across seeds, assumptions, and model specifications.
7. Audit subgroup coverage and error. Never interpret a suppressed group as zero.
8. Obtain affected-community review and named human approval before a pilot.

See `phase5_deploy/deployment_playbook.md` for the operational gates.

## Repository map

```text
snap-project/
├── data/                       Synthetic demo inputs
├── infra/                      Pinned Milvus and Neo4j images
├── phase1_radar/               Evidence ingestion and retrieval
├── phase2_twin/                IPF population and profile generation
├── phase3_architect/           Strategy, risk, and cultural reviews
├── phase4_simulation/          Agent model and analysis
├── phase5_deploy/              Aggregate personas and playbook
├── phase6_governance/          Monitoring and audit
├── tests/                      Unit and integration tests
├── tools/                      Shared configuration and utilities
├── docker-compose.yml
└── snap.py                     Unified command-line entrypoint
```

## Current boundaries

This release is an MVP. It does not include a web dashboard, authentication,
distributed job execution, a production Kubernetes deployment, live platform
delivery, causal inference, or evidence that simulations predict real outcomes.
Those components should be added only after the core contracts and governance
gates are validated.


## Message variants

A scenario can rotate several framings of one campaign. Reach, clarity and
dosage stay campaign-level; each variant may override `value_weights` and
`concern_weights` (missing ones are inherited from the intervention).

```yaml
intervention:
  reach: 0.62
  clarity: 0.85
  dosage: 0.45
  value_weights: {fairness: 0.35, care: 0.30}
  concern_weights: {employment: 0.55, access: 0.25}
  message_rotation: round_robin   # or: weighted (uses share)
  messages:
    - id: eligibility
      name: Who can apply and how
      concern_weights: {access: 0.5, employment: 0.35}
    - id: outcomes
      name: Where the programme leads
      concern_weights: {employment: 0.75}
```

Saturation's message-concentration component (25% of the score) measures how
often each repeatedly exposed agent saw the same variant: 0 for an even
rotation, 1 when every exposure was the same message.

## Governance gate

A run can be sent for human approval only if every check passes
(`phase6_governance/gate.py`): saturation below
`governance.maximum_saturation_score`, mean exposures per agent at most
`simulation.maximum_recommended_exposures`, group outcome gap at most
`governance.maximum_group_outcome_gap`, and every persona cohort at least
`privacy.minimum_persona_cohort`. Real deployment is never authorised by code.
