import type { Metadata } from "next";
import { TwinView } from "../components/views/twin";
import { dashboardData } from "../lib/dashboard";

export const metadata: Metadata = { title: "Population Twin" };

export default function TwinPage() {
  return <TwinView twin={dashboardData.twin} />;
}
