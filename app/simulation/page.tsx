import type { Metadata } from "next";
import { SimulationView } from "../components/views/simulation";
import { dashboardData } from "../lib/dashboard";
import { scenarioGrid } from "../lib/grid";

export const metadata: Metadata = { title: "Simulation Lab" };

export default function SimulationPage() {
  return (
    <SimulationView governance={dashboardData.governance} grid={scenarioGrid} simulation={dashboardData.simulation} />
  );
}
