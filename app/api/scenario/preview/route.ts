import { NextResponse } from "next/server";
import { scenarioGrid } from "../../../lib/grid";
import { isScenarioInputs, previewFromGrid } from "../../../lib/scenario";

export async function POST(request: Request) {
  let payload: unknown;
  try {
    payload = await request.json();
  } catch {
    return NextResponse.json({ detail: "Request body must be valid JSON." }, { status: 400 });
  }

  if (!isScenarioInputs(payload)) {
    return NextResponse.json(
      { detail: "reach, clarity, and dosage must each be a number from 0 to 1." },
      { status: 422 },
    );
  }

  const { reach, clarity, dosage } = payload;
  return NextResponse.json(previewFromGrid(scenarioGrid, { reach, clarity, dosage }), {
    headers: { "Cache-Control": "no-store" },
  });
}
