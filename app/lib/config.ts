// Empty means same-origin (the hosted, read-only Next.js API).
// Set NEXT_PUBLIC_SNAP_API_URL to use the local FastAPI engine instead.
export const SNAP_API_BASE = process.env.NEXT_PUBLIC_SNAP_API_URL?.replace(/\/$/, "") ?? "";
