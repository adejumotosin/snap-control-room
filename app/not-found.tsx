import Link from "next/link";

export default function NotFound() {
  return (
    <div className="view-stack">
      <section className="workspace-header panel">
        <div>
          <span className="eyebrow">404</span>
          <h1>Page not found</h1>
          <p>
            That page does not exist. <Link href="/">Return to the overview</Link>.
          </p>
        </div>
      </section>
    </div>
  );
}
