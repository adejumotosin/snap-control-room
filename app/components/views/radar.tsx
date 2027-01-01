"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import type { DashboardData } from "../../lib/dashboard";
import { ContextNote, WorkspaceHeader } from "../ui";

export function RadarView({ radar }: { radar: DashboardData["radar"] }) {
  const [query, setQuery] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        inputRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const records = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    if (!normalized) return radar.records;
    return radar.records.filter((record) =>
      [record.title, record.excerpt, record.tags.join(" ")].join(" ").toLowerCase().includes(normalized),
    );
  }, [radar.records, query]);

  const duplicates = radar.documentsReceived - radar.documentsUnique;

  return (
    <div className="view-stack">
      <WorkspaceHeader
        phase="01"
        title="Evidence Radar"
        description="Search the indexed evidence that grounds every downstream strategy and simulation."
        status={`${radar.chunksStored} chunks indexed`}
      />
      <section className="radar-layout">
        <article className="panel evidence-panel">
          <div className="search-box">
            <span aria-hidden="true">⌕</span>
            <label className="sr-only" htmlFor="evidence-search">
              Filter indexed evidence
            </label>
            <input
              aria-keyshortcuts="Control+K Meta+K"
              id="evidence-search"
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Filter themes, concerns, or source text"
              ref={inputRef}
              type="search"
              value={query}
            />
            <kbd aria-hidden="true">Ctrl K</kbd>
          </div>
          <div className="evidence-meta">
            <span role="status">
              {records.length} of {radar.records.length} chunks
            </span>
            <span>
              {radar.embeddingBackend === "hashing" ? "Hashing embedder" : radar.embeddingBackend} ·{" "}
              {radar.embeddingDimension} dimensions
            </span>
          </div>
          <ol className="evidence-list">
            {records.map((record) => (
              <li className="evidence-row" key={record.chunkId}>
                <div className="evidence-score">
                  <strong>{record.score.toFixed(2)}</strong>
                  <span>match</span>
                </div>
                <div className="evidence-copy">
                  <div>
                    <span>{record.id}</span>
                    <strong>{record.title}</strong>
                    {record.usedInStrategy ? <span className="used-chip">Used in strategy</span> : null}
                  </div>
                  <p>{record.excerpt}</p>
                  <div className="tag-row" aria-label="Tags">
                    {record.tags.map((tag) => (
                      <span key={tag}>{tag}</span>
                    ))}
                  </div>
                </div>
              </li>
            ))}
          </ol>
          {records.length === 0 ? <div className="empty-state">No evidence matches “{query}”.</div> : null}
        </article>
        <aside className="panel radar-context" aria-labelledby="radar-context-heading">
          <span className="eyebrow">Active retrieval</span>
          <h2 id="radar-context-heading">Strategy context</h2>
          <p>{radar.query}</p>
          <dl>
            <div>
              <dt>Documents received</dt>
              <dd>{radar.documentsReceived}</dd>
            </div>
            <div>
              <dt>Duplicate records</dt>
              <dd>{duplicates}</dd>
            </div>
            <div>
              <dt>Sent to Architect</dt>
              <dd>Top {radar.topK}</dd>
            </div>
            <div>
              <dt>Vector store</dt>
              <dd>{radar.storageBackend === "local" ? "Local JSONL" : radar.storageBackend}</dd>
            </div>
            <div>
              <dt>Graph sync</dt>
              <dd>{radar.graphChunksStored > 0 ? `${radar.graphChunksStored} chunks` : "Off"}</dd>
            </div>
          </dl>
          <ContextNote>
            Scores are cosine similarity to the strategy query above. Evidence informs the strategy review; it does
            not authorise a decision.
          </ContextNote>
        </aside>
      </section>
    </div>
  );
}
