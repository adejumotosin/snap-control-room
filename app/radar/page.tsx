import type { Metadata } from "next";
import { RadarView } from "../components/views/radar";
import { dashboardData } from "../lib/dashboard";

export const metadata: Metadata = { title: "Evidence Radar" };

export default function RadarPage() {
  return <RadarView radar={dashboardData.radar} />;
}
