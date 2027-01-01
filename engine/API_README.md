# SNAP local API

From the `engine` directory on Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[api]"
.\.venv\Scripts\python.exe snap.py demo --clean
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

Open `http://127.0.0.1:8000/docs` for the generated API explorer.

`POST /api/scenario/preview` runs the real simulation (all configured
replications) for the supplied reach, clarity and dosage and returns
`"method": "engine_run"`. At the committed scenario's inputs it returns exactly
the committed demo figures.

The server binds to localhost by default. CORS is limited to common local
frontend development origins. Set `SNAP_ALLOWED_ORIGINS` to a comma-separated
list when using another local port. Do not expose the demonstration run endpoint
to the public internet without authentication, job isolation, rate limits, and
an explicit deployment approval model.
