# Changelog

## 0.3.0

Dashboard credibility
- The dashboard no longer contains hand-typed figures. `snap.py export-dashboard`
  writes `app/generated/dashboard.json` from engine outputs; a unit test and a
  CI job fail when the committed file drifts from a fresh run.
- Several v0.2 figures were wrong (evidence ranking, persona sizes and needs,
  value profile, smallest cohort). They now show what the engine produced.
- Population Twin shows target and generated shares side by side.

Scenario preview
- The invented preview formula is gone. The local FastAPI preview runs the
  real engine; the hosted preview interpolates 1,331 precomputed engine runs
  and is labelled as such. Both apply the Architect's risk rules.

Engine
- `tools/config.yaml` is now loaded and used by every phase (it was ignored).
- Search embeds queries with the backend recorded in the ingestion manifest.
- Clarity no longer acts as an on/off switch at 0.65: each agent has its own
  comprehension threshold, so the informed share rises smoothly with clarity.
- Saturation is calculated for every replication and aggregated (mean by
  default, configurable) instead of using replication 1 only. The demo remains
  blocked: all five runs score 93.6–95.1 against a limit of 70.
- Per-step timelines are recorded for each replication.
- The audit log is hash-chained; `snap.py verify-audit` detects edits,
  deletions and reordering.
- Output files use relative paths and no longer leak the generating machine.

Dashboard app
- Next.js 16.5.3 / React 19.3.1; `npm audit` reports 0 vulnerabilities.
- One route per phase, with real links, `aria-current`, a skip link and a
  custom 404 page.
- Accessibility: larger minimum text sizes, higher-contrast muted text, visible
  focus, labelled sliders, charts with text alternatives, real tables, working
  Ctrl/⌘+K shortcut and audit-trail button.
- Tests: Vitest unit tests and Playwright route, accessibility (axe) and API
  tests on desktop and mobile. Dependabot enabled.

## 0.2.0

- Added the responsive SNAP Control Room dashboard.
- Added Evidence Radar search and retrieval views.
- Added Population Twin distributions and IPF diagnostics.
- Added Strategy Architect reviews and guardrails.
- Added an interactive Simulation Lab with governance previews.
- Added aggregate Persona Forge cohort cards.
- Added Governance Centre thresholds and audit history.
- Added a local FastAPI bridge and OpenAPI documentation.
- Added Windows-specific VS Code run commands.
- Preserved the complete tested SNAP 0.1 engine under `engine/`.
