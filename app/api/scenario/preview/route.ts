import { NextResponse } from "next/server";
import { calculateScenario, isScenarioInputs } from "../../../scenario";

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

  return NextResponse.json(calculateScenario(payload), {
    headers: { "Cache-Control": "no-store" },
  });
}
