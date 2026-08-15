# SNAP Control Room

SNAP Control Room is a governed synthetic-population intelligence and scenario
simulation workspace. The repository contains the production dashboard, a
safe read-only hosted API, the complete six-phase Python engine, synthetic demo
inputs, generated outputs, infrastructure examples, and automated tests.

## Live architecture

- **Dashboard:** Next.js App Router application deployed on Vercel.
- **Hosted API:** same-origin health and scenario-preview routes under `/api`.
- **Python engine:** complete local research engine under `engine/`.
- **Safety boundary:** the hosted preview cannot write data or authorise a real
  deployment. Full pipeline runs remain local and require human review.

## Run the hosted-style application in VS Code on Windows

From the repository root:

```powershell
npm install
npm run dev
```

Open `http://localhost:3000`. The dashboard will connect to the built-in
same-origin API automatically.

## Run the complete Python engine locally

PowerShell script activation is not required. From the repository root:

```powershell
python -m venv engine\.venv
engine\.venv\Scripts\python.exe -m pip install --upgrade pip
engine\.venv\Scripts\python.exe -m pip install -e "engine[api]"
engine\.venv\Scripts\python.exe engine\snap.py demo --clean
engine\.venv\Scripts\python.exe -m uvicorn api.main:app --app-dir engine --host 127.0.0.1 --port 8000 --reload
```

The local engine documentation will be at `http://127.0.0.1:8000/docs`.

To point the dashboard at that local engine, create `.env.local` in the root:

```text
NEXT_PUBLIC_SNAP_API_URL=http://127.0.0.1:8000
```

Then restart `npm run dev`.

## Verification

Dashboard:

```powershell
npm test
```

Python engine:

```powershell
engine\.venv\Scripts\python.exe -m unittest discover -s engine\tests -v
```

## Deploy to Vercel

The repository is configured for zero-config Next.js deployment. Import the
GitHub repository in Vercel or run:

```powershell
npx vercel --prod
```

No production environment variable is required unless the frontend should use
a separately hosted API.

## Production boundaries

This is a research and demonstration system. It does not authorise individual
psychographic targeting, deceptive persuasion, automated high-stakes
decisions, or real-world deployment. Any expansion beyond the read-only hosted
preview requires authentication, rate limits, isolated jobs, auditable human
approval, and a dedicated persistent data layer.
