import type { Metadata } from "next";
import { PersonasView } from "../components/views/personas";
import { dashboardData } from "../lib/dashboard";

export const metadata: Metadata = { title: "Persona Forge" };

export default function PersonasPage() {
  return <PersonasView personas={dashboardData.personas} />;
}
