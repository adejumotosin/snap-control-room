import { DashboardShell } from "./dashboard-shell";
import { dashboardData } from "./data";

export default function Home() {
  return <DashboardShell data={dashboardData} />;
}
