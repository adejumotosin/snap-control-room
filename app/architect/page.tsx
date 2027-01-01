import type { Metadata } from "next";
import { ArchitectView } from "../components/views/architect";
import { dashboardData } from "../lib/dashboard";

export const metadata: Metadata = { title: "Strategy Architect" };

export default function ArchitectPage() {
  return <ArchitectView architect={dashboardData.architect} />;
}
