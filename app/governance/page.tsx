import type { Metadata } from "next";
import { GovernanceView } from "../components/views/governance";
import { dashboardData } from "../lib/dashboard";

export const metadata: Metadata = { title: "Governance Centre" };

export default function GovernancePage() {
  return <GovernanceView governance={dashboardData.governance} run={dashboardData.run} />;
}
