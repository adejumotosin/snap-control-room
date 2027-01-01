# SNAP Control Room

SNAP Control Room is a governed synthetic-population intelligence and scenario
simulation workspace. The repository contains the production dashboard, a
safe read-only hosted API, the complete six-phase Python engine, synthetic demo
inputs, generated outputs, infrastructure examples, and automated tests.

## Live architecture

- **Dashboard:** Next.js App Router application deployed on Vercel.
- **Hosted API:** same-origin health and scenario-preview routes under `/api`.
- **Python engine:** complete local research engine under `engine/`.
- **One source of truth:** every figure on the dashboard is read from
  `app/generated/dashboard.json`, which `engine/snap.py export-dashboard`
  writes from real engine outputs. CI fails if the two drift apart.
- **Settings:** `engine/tools/config.yaml` controls seeds, thresholds,
  replication counts, cohort limits and the embedding backend.
- **Safety boundary:** the hosted preview cannot write data or authorise a real
  deployment. Full pipeline runs remain local and require human review.

## Run the hosted-style application in VS Code on Windows

From the repository root:

```powershell
npm install
npm run dev
```

Open `http://localhost:3000`. The dashboard will connect to the built-in
same-origin API automatically. Each phase has its own page (`/radar`,
`/twin`, `/architect`, `/simulation`, `/personas`, `/governance`).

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

Then restart `npm run dev`. The Simulation Lab will then run the real engine
for every preview. Without it, the hosted preview interpolates a grid of 1,331
precomputed engine runs and says so on screen.

## Refresh the dashboard data after changing the engine

Any change to the engine, its inputs or `config.yaml` changes the outputs. Regenerate
and commit both the outputs and the dashboard files:

```powershell
cd engine
.venv\Scripts\python.exe snap.py demo --clean
.venv\Scripts\python.exe snap.py export-dashboard
```

`snap.py export-dashboard --check` verifies without writing (about a minute,
because it re-runs the whole scenario grid). `snap.py verify-audit` checks the
hash-chained audit log.

## Verification

Dashboard:

```powershell
npm test            # lint, types, unit tests (Vitest), production build
npm run test:e2e    # Playwright: every route, axe accessibility checks, preview, API
```

The first browser-test run needs `npx playwright install chromium`, or set
`PLAYWRIGHT_CHROME_PATH` to an installed Chrome.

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
