"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { navigation } from "../lib/dashboard";
import { SNAP_API_BASE } from "../lib/config";

export type EngineStatus = "checking" | "linked" | "offline";

function activeKey(pathname: string) {
  const match = navigation.find((item) => item.href !== "/" && pathname.startsWith(item.href));
  return match ?? navigation[0];
}

export function AppShell({ children, version }: { children: ReactNode; version: string }) {
  const pathname = usePathname() ?? "/";
  const current = activeKey(pathname);
  const [engineStatus, setEngineStatus] = useState<EngineStatus>("checking");
  const [engineMode, setEngineMode] = useState<string>("");

  useEffect(() => {
    const controller = new AbortController();
    fetch(`${SNAP_API_BASE}/api/health`, { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error("Engine health check failed");
        const body = (await response.json()) as { mode?: string };
        setEngineMode(body.mode ?? "");
        setEngineStatus("linked");
      })
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === "AbortError") return;
        setEngineStatus("offline");
      });
    return () => controller.abort();
  }, []);

  const apiLabel =
    engineStatus === "checking"
      ? "Connecting API"
      : engineStatus === "offline"
        ? "API offline"
        : engineMode === "local"
          ? "Local engine linked"
          : "Hosted API linked";

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>
      <aside className="sidebar">
        <div className="brand-block">
          <span className="brand-mark" aria-hidden="true">
            <i />
            <i />
            <i />
            <i />
          </span>
          <div>
            <strong>SNAP</strong>
            <span>Control Room · v{version}</span>
          </div>
        </div>
        <nav aria-label="Primary">
          {navigation.map((item) => {
            const active = item.key === current.key;
            return (
              <Link
                aria-current={active ? "page" : undefined}
                className={active ? "nav-item active" : "nav-item"}
                href={item.href}
                key={item.key}
              >
                <span aria-hidden="true">{item.phase}</span>
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="sidebar-footer">
          <span className="environment-dot" aria-hidden="true" />
          <div>
            <strong>Synthetic demo data</strong>
            <span>No personal data</span>
          </div>
        </div>
      </aside>

      <div className="main-column">
        <header className="topbar">
          <div>
            <span className="breadcrumb" aria-hidden="true">
              SNAP / {current.label}
            </span>
            <strong>{current.label}</strong>
          </div>
          <div className="topbar-actions">
            <span className={`mode-pill engine-${engineStatus}`} role="status">
              {apiLabel}
            </span>
            <Link className="icon-button" href="/governance#audit-trail" aria-label="Open audit trail">
              <span aria-hidden="true">•••</span>
            </Link>
            <span className="avatar" role="img" aria-label="Workspace owner OA">
              <span aria-hidden="true">OA</span>
            </span>
          </div>
        </header>
        <main className="page-content" id="main-content" tabIndex={-1}>
          {children}
        </main>
      </div>
    </div>
  );
}
