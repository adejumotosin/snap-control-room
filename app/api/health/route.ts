import { NextResponse } from "next/server";
import { dashboardData } from "../../lib/dashboard";
import { scenarioGrid } from "../../lib/grid";

export const dynamic = "force-dynamic";

export function GET() {
  return NextResponse.json({
    status: "healthy",
    mode: "hosted-read-only",
    version: dashboardData.version,
    demo_outputs_ready: true,
    generated_at: dashboardData.run.generatedAt,
    preview_method: "interpolated_engine_grid",
    grid_runs: scenarioGrid.engine.runs,
    write_operations: false,
    real_deployment_authorised: false,
  });
}
