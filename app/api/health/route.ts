import { NextResponse } from "next/server";

export const dynamic = "force-dynamic";

export function GET() {
  return NextResponse.json({
    status: "healthy",
    mode: "hosted-read-only",
    demo_outputs_ready: true,
    write_operations: false,
    real_deployment_authorised: false,
    version: "0.2.0",
  });
}
