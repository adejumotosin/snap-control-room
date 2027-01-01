import type { ReactNode } from "react";

export function WorkspaceHeader({
  phase,
  title,
  description,
  status,
  tone = "positive",
}: {
  phase: string;
  title: string;
  description: string;
  status: string;
  tone?: "positive" | "danger";
}) {
  return (
    <header className="workspace-header panel">
      <div>
        <span className="eyebrow">Phase {phase}</span>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      <span className={tone === "danger" ? "workspace-status danger-status" : "workspace-status"}>{status}</span>
    </header>
  );
}

/** Decorative bar. The number it represents must be shown as text next to it. */
export function BarTrack({ value, max = 100, className }: { value: number; max?: number; className?: string }) {
  const width = Math.max(0, Math.min(100, (value / max) * 100));
  return (
    <div className={className ? `bar-track ${className}` : "bar-track"} aria-hidden="true">
      <i style={{ width: `${width}%` }} />
    </div>
  );
}

export type Series = { name: string; values: number[]; className?: string };

/**
 * Small line chart with a data-driven accessible name and a visually hidden
 * table, so screen-reader users get the same numbers as sighted users.
 */
export function LineChart({
  series,
  labels,
  caption,
  max = 100,
}: {
  series: Series[];
  labels: string[];
  caption: string;
  max?: number;
}) {
  const summary = series
    .map((item) => {
      const first = item.values[0];
      const last = item.values[item.values.length - 1];
      return `${item.name} went from ${first} to ${last}`;
    })
    .join("; ");
  return (
    <figure className="line-chart">
      <div className="chart-wrap">
        <div className="chart-labels" aria-hidden="true">
          <span>{max}</span>
          <span>{max / 2}</span>
          <span>0</span>
        </div>
        <div className="chart-canvas">
          <div className="chart-grid" aria-hidden="true" />
          <svg
            className="mini-line"
            viewBox="0 0 100 100"
            preserveAspectRatio="none"
            role="img"
            aria-label={`${caption}: ${summary} across ${labels.length} steps.`}
          >
            {series.map((item) => (
              <polyline
                className={item.className}
                key={item.name}
                points={item.values
                  .map((value, index) => {
                    const x = item.values.length === 1 ? 50 : (index / (item.values.length - 1)) * 100;
                    return `${x},${100 - (value / max) * 100}`;
                  })
                  .join(" ")}
                fill="none"
                vectorEffect="non-scaling-stroke"
              />
            ))}
          </svg>
        </div>
      </div>
      <figcaption className="chart-footer">
        <span aria-hidden="true">{labels[0]}</span>
        <span className="chart-legend">
          {series.map((item) => (
            <span className={`legend-item ${item.className ?? ""}`} key={item.name}>
              {item.name}
            </span>
          ))}
        </span>
        <span aria-hidden="true">{labels[labels.length - 1]}</span>
      </figcaption>
      <table className="sr-only">
        <caption>{caption}</caption>
        <thead>
          <tr>
            <th scope="col">Step</th>
            {series.map((item) => (
              <th scope="col" key={item.name}>
                {item.name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {labels.map((label, index) => (
            <tr key={label}>
              <th scope="row">{label}</th>
              {series.map((item) => (
                <td key={item.name}>{item.values[index]}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  );
}

export function ContextNote({ icon = "i", children }: { icon?: string; children: ReactNode }) {
  return (
    <div className="context-note">
      <span aria-hidden="true">{icon}</span>
      <p>{children}</p>
    </div>
  );
}
