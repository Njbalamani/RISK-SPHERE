# Environment Setup

Application root: `Risk-Sphere/`

All application code, tests, documentation, deployment files, and local development dependencies belong inside this directory.

## Local Windows setup

Python virtual environment:

```powershell
cd Risk-Sphere
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

Backend:

```powershell
.venv\Scripts\python.exe backend\manage.py migrate --settings=config.settings.dev
.venv\Scripts\python.exe backend\manage.py bootstrap --organization "RiskSphere Demo" --slug risksphere-demo --email "admin@risksphere.local" --password "ChangeMe123!"
.venv\Scripts\python.exe backend\manage.py seed_demo --slug risksphere-demo --admin-email "admin@risksphere.local"
.venv\Scripts\python.exe backend\manage.py runserver 0.0.0.0:8000 --settings=config.settings.dev
```

Frontend:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open `http://127.0.0.1:5173`.

## Docker setup

```powershell
cd Risk-Sphere
copy .env.example .env
docker compose up --build
```

Open `http://127.0.0.1:8080`.

## Notes

- The PowerShell `npm.ps1` execution policy may block `npm`; use `npm.cmd` if needed.
- If the system temporary drive is constrained, set `TEMP`, `TMP`, and `npm_config_cache` to folders inside `Risk-Sphere/frontend`.
- Docker Desktop must be running for `docker compose`.
- Change all default passwords before deployment.
