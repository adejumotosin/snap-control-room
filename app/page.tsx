import { OverviewView } from "./components/views/overview";
import { dashboardData } from "./lib/dashboard";

export default function OverviewPage() {
  return <OverviewView data={dashboardData} />;
}
