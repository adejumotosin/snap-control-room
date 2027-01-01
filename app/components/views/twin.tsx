import type { DashboardData } from "../../lib/dashboard";
import { BarTrack, ContextNote, WorkspaceHeader } from "../ui";

function formatError(value: number): string {
  const [mantissa, exponent] = value.toExponential(2).split("e");
  return `${mantissa}e${exponent.replace("-", "−")}`;
}

export function TwinView({ twin }: { twin: DashboardData["twin"] }) {
  return (
    <div className="view-stack">
      <WorkspaceHeader
        phase="02"
        title="Population Twin"
        description="Inspect the synthetic population produced by iterative proportional fitting and seeded sampling."
        status={`${twin.populationSize} synthetic agents`}
      />
      <section className="twin-summary-grid" aria-label="Fit diagnostics">
        <article className="panel compact-stat">
          <span>Fit status</span>
          <strong className={twin.converged ? "positive-text" : "danger-text"}>
            {twin.converged ? "Converged" : "Not converged"}
          </strong>
          <small>Maximum error {formatError(twin.maximumMarginalError)}</small>
        </article>
        <article className="panel compact-stat">
          <span>Iterations</span>
          <strong>{twin.iterations}</strong>
          <small>Tolerance {formatError(twin.tolerance)}</small>
        </article>
        <article className="panel compact-stat">
          <span>Seed cells</span>
          <strong>{twin.seedCells}</strong>
          <small>{twin.marginalFields} supplied margins</small>
        </article>
        <article className="panel compact-stat">
          <span>Profile origin</span>
          <strong className="small-value">Synthetic</strong>
          <small>Not individual inference</small>
        </article>
      </section>
      <section className="twin-layout">
        <article className="panel distribution-panel" aria-labelledby="distribution-heading">
          <div className="section-heading compact">
            <div>
              <span className="eyebrow">Population structure</span>
              <h2 id="distribution-heading">Target vs generated</h2>
            </div>
          </div>
          <p className="panel-note">
            IPF matches the targets almost exactly; the {twin.populationSize} sampled agents drift from them by
            sampling noise. Bars show the generated share; the target is in brackets.
          </p>
          <div className="distribution-grid">
            {twin.distributions.map((distribution) => (
              <div className="distribution-group" key={distribution.field}>
                <h3>{distribution.label}</h3>
                {distribution.values.map((item) => (
                  <div className="bar-row" key={item.name}>
                    <div>
                      <span>{item.name}</span>
                      <strong>
                        {item.actual}% <small>(target {item.target}%)</small>
                      </strong>
                    </div>
                    <BarTrack value={item.actual} />
                  </div>
                ))}
              </div>
            ))}
          </div>
        </article>
        <aside className="panel value-panel" aria-labelledby="value-heading">
          <div className="section-heading compact">
            <div>
              <span className="eyebrow">Demo attributes</span>
              <h2 id="value-heading">Average value profile</h2>
            </div>
          </div>
          <div className="value-radar">
            {twin.valueProfile.map((item) => (
              <div className="value-row" key={item.name}>
                <span>{item.name}</span>
                <BarTrack value={item.value} />
                <strong>{item.value}</strong>
              </div>
            ))}
          </div>
          <ContextNote icon="!">These values are synthetic demo traits. They are not claims about real people.</ContextNote>
        </aside>
      </section>
    </div>
  );
}
