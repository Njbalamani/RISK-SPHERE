# Development

## Project root

```text
Risk-Sphere
```

Do not place generated dependencies or caches outside this folder.

## Backend commands

```powershell
cd Risk-Sphere
.venv\Scripts\python.exe backend\manage.py check
.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.venv\Scripts\python.exe backend\manage.py migrate --settings=config.settings.dev
.venv\Scripts\python.exe backend\manage.py test apps.core.tests --settings=config.settings.test --verbosity=1
.venv\Scripts\python.exe backend\manage.py smoke_api
.venv\Scripts\python.exe backend\manage.py runserver 0.0.0.0:8000 --settings=config.settings.dev
```

`smoke_api` authenticates with the demo credentials and calls every list endpoint. Pass `--username`, `--password`, and `--slug` when using different credentials or organization.

## Frontend commands

```powershell
cd Risk-Sphere/frontend
npm.cmd install
npm.cmd run dev
npm.cmd run typecheck
npm.cmd run build:vite
```

The Vite dev server proxies `/api/` to `http://127.0.0.1:8000`.

## Environment variables

Use `Risk-Sphere/.env` for Docker Compose and `Risk-Sphere/frontend/.env` for frontend build-time settings. Templates are provided as `.env.example`.

## Code conventions

- Backend code is organized by Django application.
- Viewsets inherit tenant mixins and role permissions.
- Serializers expose embedded `*_choices` arrays for select options.
- Frontend module definitions live in `frontend/src/config/resources.ts`.
- Frontend CRUD behavior is centralized in `frontend/src/components/ResourceManager.tsx`.
- Shared UI primitives live in `frontend/src/components/Ui.tsx`.
- Formatting helpers live in `frontend/src/format.ts`.
- Charts register once in `frontend/src/components/Charts.ts`.
- No source comments are used in application code.

## Tests

Backend tests cover authentication, tenant isolation, role permissions, risk scoring, framework imports, assessment scoring, secure documents, approval workflows, analytics scoping, CSV exports, and corrective action lifecycle.

Frontend verification uses TypeScript typecheck and Vite production build.
