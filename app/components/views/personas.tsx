import type { DashboardData } from "../../lib/dashboard";
import { WorkspaceHeader } from "../ui";

function initials(name: string): string {
  return name
    .split("/")
    .map((part) => part.trim()[0] ?? "")
    .join("")
    .slice(0, 2)
    .toUpperCase();
}

export function PersonasView({ personas }: { personas: DashboardData["personas"] }) {
  return (
    <div className="view-stack">
      <WorkspaceHeader
        phase="05"
        title="Persona Forge"
        description={`Explore privacy-preserving audience cohorts built from synthetic agents, grouped by ${personas.cohortFields
          .join(" and ")
          .toLowerCase()}.`}
        status={`${personas.items.length} aggregate personas`}
      />
      <section className="persona-grid">
        {personas.items.map((persona) => (
          <article className="panel persona-card" key={persona.personaId}>
            <div className="persona-topline">
              <span>{persona.id}</span>
              <span>{persona.cohortSize} agents</span>
            </div>
            <div className="persona-avatar" aria-hidden="true">
              {initials(persona.name)}
            </div>
            <h2>{persona.name}</h2>
            <dl>
              <div>
                <dt>Primary information need</dt>
                <dd>{persona.primaryNeed}</dd>
              </div>
              <div>
                <dt>Dominant demo value</dt>
                <dd>{persona.dominantValue}</dd>
              </div>
              <div>
                <dt>Age mix</dt>
                <dd>{persona.ageMix}</dd>
              </div>
            </dl>
            <span className="permitted-chip">Aggregate research only</span>
          </article>
        ))}
        <article className="panel persona-privacy">
          <span className="privacy-lock" aria-hidden="true">
            ◇
          </span>
          <span className="eyebrow">Privacy boundary</span>
          <h2>No individual personas</h2>
          <p>
            Cohorts under {personas.minimumCohort} agents are suppressed ({personas.suppressedAgents} agents in this
            run). Names, contact details, precise addresses, and device identifiers are prohibited.
          </p>
        </article>
      </section>
    </div>
  );
}
