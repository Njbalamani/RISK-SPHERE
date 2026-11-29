# RiskSphere — Enterprise GRC

RiskSphere is a production-oriented Governance, Risk, and Compliance platform. It combines a Django REST Framework backend, a React + TypeScript single-page application, PostgreSQL, Redis, Celery, Nginx, private document storage, tenant isolation, audit logging, role-based access control, and executive analytics.

## Table of contents

- [Capabilities](#capabilities)
- [Architecture](#architecture)
- [Workflow diagrams](#workflow-diagrams)
- [Data model](#data-model)
- [Technology stack](#technology-stack)
- [Repository structure](#repository-structure)
- [Prerequisites](#prerequisites)
- [Install requirements and run](#install-requirements-and-run)
- [Verification](#verification)
- [API surface](#api-surface)
- [Configuration](#configuration)
- [Security](#security)
- [Operations](#operations)
- [Documentation](#documentation)
- [License](#license)

## Capabilities

| Domain | Included capabilities |
| --- | --- |
| Tenancy | Organizations, departments, memberships, roles, organization-scoped queries |
| Identity | Token authentication, profile, password change, user directory |
| Risk | Risk register, categories, treatments, likelihood/impact scoring, heatmap |
| Compliance | Frameworks, requirements, controls, mappings, assessments, responses, evidence, monitoring |
| Audits | Audit plans, assignments, checklists, findings, finding resolution, reports |
| Policies | Policies, versions, approvals, acknowledgments, reviews |
| Vendors | Vendor register, templates, assessments, questionnaires, reviews, risk scoring |
| Incidents | Incidents, control failures, escalations, resolution workflows |
| Actions | Corrective actions, lifecycle status, completion, and escalation |
| Workflow | Approval workflows, approvals, notifications, tasks, escalation rules |
| Documents | Validated uploads, private storage, authorized downloads, audit trail |
| Analytics | Dashboard KPIs, trends, compliance scores, vendor risk, control effectiveness, workload |
| Exports | CSV export and authenticated downloads across major registers |
| My Work | Personal approvals, tasks, notifications, team workload, quick actions |

## Architecture

```mermaid
flowchart LR
    User["Browser / RiskSphere user"] --> Nginx["Nginx :8080"]
    Nginx --> SPA["React + TypeScript SPA"]
    Nginx --> API["Django REST API :8000"]
    API --> DB[("PostgreSQL 16")]
    API --> Redis[("Redis 7")]
    Redis --> Worker["Celery worker"]
    Redis --> Beat["Celery beat"]
    API --> Private[("Private document storage")]
    Worker --> DB
    Beat --> DB
    API --> Audit["Audit log"]
```

### Tenant isolation and audit flow

```mermaid
sequenceDiagram
    participant Client
    participant Auth as DRF authentication
    participant Tenant as Tenant middleware
    participant View as Tenant-scoped viewset
    participant DB as PostgreSQL
    participant Audit as AuditLog

    Client->>Auth: Token + X-Organization-Slug
    Auth->>Tenant: Resolve organization
    Tenant->>View: Attach organization scope
    View->>DB: Query filtered by organization
    DB-->>View: Organization-owned records
    View->>Audit: Record create/update/decide/download action
    View-->>Client: Paginated JSON or CSV
```

## Workflow diagrams

### GRC operating workflow

```mermaid
flowchart TD
    Risk["Risk identified"] --> Control["Control mapped to framework"]
    Control --> Assess["Assessment / monitoring"]
    Assess --> Audit["Audit test"]
    Audit --> Finding["Finding or incident"]
    Finding --> Action["Corrective action"]
    Action --> Approval["Approval decision"]
    Approval --> Task["Assigned task"]
    Task --> Complete["Completion evidence"]
    Complete --> Analytics["Analytics and KPI refresh"]
```

### Deployment workflow

```mermaid
flowchart LR
    Dev["Developer"] --> Repo["GitHub repository"]
    Repo --> Clone["git clone"]
    Clone --> Env["copy .env.example .env"]
    Env --> Compose["docker compose up --build -d"]
    Compose --> Stack["db, redis, backend, workers, frontend"]
    Stack --> User["RiskSphere UI :8080"]
```

## Data model

```mermaid
erDiagram
    ORGANIZATION ||--o{ DEPARTMENT : has
    ORGANIZATION ||--o{ MEMBERSHIP : has
    USER ||--o{ MEMBERSHIP : joins
    ORGANIZATION ||--o{ RISK : owns
    ORGANIZATION ||--o{ FRAMEWORK : owns
    FRAMEWORK ||--o{ REQUIREMENT : contains
    REQUIREMENT ||--o{ CONTROL : requires
    CONTROL ||--o{ ASSESSMENT : evaluated_by
    ORGANIZATION ||--o{ AUDIT : owns
    AUDIT ||--o{ FINDING : produces
    ORGANIZATION ||--o{ POLICY : owns
    ORGANIZATION ||--o{ VENDOR : owns
    ORGANIZATION ||--o{ INCIDENT : owns
    FINDING ||--o{ CORRECTIVE_ACTION : drives
    INCIDENT ||--o{ CORRECTIVE_ACTION : drives
    CORRECTIVE_ACTION ||--o{ APPROVAL : requires
    APPROVAL ||--o{ TASK : creates
    USER ||--o{ NOTIFICATION : receives
    ORGANIZATION ||--o{ DOCUMENT : stores
    ORGANIZATION ||--o{ AUDIT_LOG : records
```

## Technology stack

| Layer | Technology |
| --- | --- |
| Backend | Python 3.12+, Django 6.1, Django REST Framework 3.18.3 |
| Database | PostgreSQL 16 in Docker, SQLite for local development |
| Async | Celery 5.7.0, Redis 6.4.0 / Redis 7 |
| Web server | Gunicorn 23.0.0 |
| Frontend | React, TypeScript, Vite |
| Edge | Nginx serving SPA and proxying `/api/` |
| Storage | Private document storage with authorized download endpoints |
| Verification | Django tests, API smoke tests, TypeScript typecheck, Vite build, deployment validation |

## Repository structure

```text
Risk-Sphere/
├── backend/
│   ├── apps/
│   │   ├── actions/
│   │   ├── analytics/
│   │   ├── audits/
│   │   ├── compliance/
│   │   ├── core/
│   │   ├── documents/
│   │   ├── incidents/
│   │   ├── policies/
│   │   ├── risks/
│   │   ├── tenancy/
│   │   ├── users/
│   │   ├── vendors/
│   │   └── workflows/
│   ├── config/
│   ├── Dockerfile
│   ├── entrypoint.sh
│   ├── manage.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── config/
│   │   ├── contexts/
│   │   ├── pages/
│   │   └── styles/
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── docs/
├── .env.example
├── .gitignore
├── docker-compose.yml
├── ENVIRONMENT.md
├── validate-deployment.ps1
├── verify.ps1
└── README.md
```

## Prerequisites

| Requirement | Version | Notes |
| --- | --- | --- |
| Python | 3.12+ | Backend development only |
| Node.js | 20+ | Frontend development only |
| npm | 10+ | Use `npm.cmd` on Windows if `npm.ps1` is blocked |
| Docker Desktop | Current | Required for the recommended Compose deployment |
| Git | Current | Required to clone this repository |

## Install requirements and run

### Recommended: Docker Compose

```powershell
git clone https://github.com/Njbalamani/RISK-SPHERE.git
cd RISK-SPHERE/Risk-Sphere
copy .env.example .env
docker compose up --build -d
```

Open `http://127.0.0.1:8080`.

Health check:

```powershell
curl http://127.0.0.1:8000/healthz
```

Useful commands:

```powershell
docker compose ps
docker compose logs -f backend
docker compose down
```

### Windows local development

Create and activate the virtual environment:

```powershell
cd RISK-SPHERE/Risk-Sphere
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

Set up the backend:

```powershell
.venv\Scripts\python.exe backend\manage.py migrate --settings=config.settings.dev
.venv\Scripts\python.exe backend\manage.py bootstrap --organization "RiskSphere Demo" --slug risksphere-demo --email "admin@risksphere.local" --password "ChangeMe123!"
.venv\Scripts\python.exe backend\manage.py seed_demo --slug risksphere-demo --admin-email "admin@risksphere.local"
.venv\Scripts\python.exe backend\manage.py runserver 0.0.0.0:8000 --settings=config.settings.dev
```

The Django settings directory is `backend/config`; the commands above assume they are run from the `Risk-Sphere` root with `PYTHONPATH=backend`, or from `backend` using `..\ .venv\Scripts\python.exe`. If running from `backend`, use:

```powershell
cd RISK-SPHERE/Risk-Sphere/backend
..\ .venv\Scripts\python.exe manage.py migrate --settings=config.settings.dev
..\ .venv\Scripts\python.exe manage.py bootstrap --organization "RiskSphere Demo" --slug risksphere-demo --email "admin@risksphere.local" --password "ChangeMe123!"
..\ .venv\Scripts\python.exe manage.py seed_demo --slug risksphere-demo --admin-email "admin@risksphere.local"
..\ .venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000 --settings=config.settings.dev
```

Set up the frontend in a second terminal:

```powershell
cd RISK-SPHERE/Risk-Sphere/frontend
npm.cmd install
npm.cmd run dev
```

Open `http://127.0.0.1:5173`.

If the Windows temporary drive is constrained, keep npm caches inside the project:

```powershell
$root = "RISK-SPHERE/Risk-Sphere"
$env:TEMP = "$root/frontend/.tmp"
$env:TMP = "$root/frontend/.tmp"
$env:npm_config_cache = "$root/frontend/.npm-cache"
```

### macOS and Linux local development

```bash
cd RISK-SPHERE/Risk-Sphere
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt
python backend/manage.py migrate --settings=config.settings.dev
python backend/manage.py bootstrap --organization "RiskSphere Demo" --slug risksphere-demo --email "admin@risksphere.local" --password "ChangeMe123!"
python backend/manage.py seed_demo --slug risksphere-demo --admin-email "admin@risksphere.local"
python backend/manage.py runserver 0.0.0.0:8000 --settings=config.settings.dev
```

In a second terminal:

```bash
cd RISK-SPHERE/Risk-Sphere/frontend
npm install
npm run dev
```

## Verification

Run all checks from the `Risk-Sphere` directory after installing the Python and Node dependencies:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\verify.ps1
```

Individual checks:

```powershell
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe backend\manage.py check
.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.venv\Scripts\python.exe backend\manage.py test apps.core.tests --settings=config.settings.test --verbosity=1
.venv\Scripts\python.exe backend\manage.py smoke_api
cd frontend
npm.cmd run typecheck
npm.cmd run build:vite
```

## API surface

Base URL: `/api/`

Authentication: `Authorization: Token <token>`

Tenant selection: `X-Organization-Slug: <slug>` or `?organization=<slug>`

| Area | Endpoints |
| --- | --- |
| Auth | `/api/auth/login/`, `/api/auth/logout/`, `/api/auth/me/`, `/api/auth/password/change/`, `/api/auth/users/` |
| Tenancy | `/api/organizations/`, `/api/organizations/current/`, `/api/departments/`, `/api/memberships/` |
| Documents | `/api/documents/`, `/api/documents/stats/`, `/api/documents/{id}/download/` |
| Risks | `/api/risks/`, `/api/risks/categories/`, `/api/risks/treatments/` |
| Compliance | `/api/compliance/frameworks/`, `/api/compliance/requirements/`, `/api/compliance/controls/`, `/api/compliance/assessments/`, `/api/compliance/responses/`, `/api/compliance/evidence/`, `/api/compliance/monitoring/` |
| Audits | `/api/audits/`, `/api/audits/assignments/`, `/api/audits/checklists/`, `/api/audits/findings/`, `/api/audits/reports/` |
| Policies | `/api/policies/`, `/api/policies/versions/`, `/api/policies/acknowledgments/`, `/api/policies/reviews/` |
| Vendors | `/api/vendors/`, `/api/vendors/templates/`, `/api/vendors/assessments/`, `/api/vendors/questionnaires/`, `/api/vendors/reviews/` |
| Incidents | `/api/incidents/`, `/api/incidents/control-failures/`, `/api/incidents/escalations/` |
| Actions | `/api/actions/corrective-actions/` |
| Workflow | `/api/workflows/workflows/`, `/api/workflows/approvals/`, `/api/workflows/notifications/`, `/api/workflows/tasks/`, `/api/workflows/escalation-rules/` |
| Analytics | `/api/analytics/`, `/api/analytics/risk-heatmap/`, `/api/analytics/compliance-scores/`, `/api/analytics/audit-completion/`, `/api/analytics/overdue-actions/`, `/api/analytics/department-comparison/`, `/api/analytics/trends/`, `/api/analytics/policy-compliance/`, `/api/analytics/vendor-risk/`, `/api/analytics/control-effectiveness/`, `/api/analytics/workload/` |
| Health | `/healthz` |

List endpoints support pagination, search, ordering, filters, and CSV export where configured.

## Configuration

Copy `.env.example` to `.env` and update before any non-local deployment.

| Variable | Purpose |
| --- | --- |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | PostgreSQL credentials |
| `DJANGO_SECRET_KEY` | Django cryptographic secret |
| `DJANGO_DEBUG` | Debug mode; keep false in deployment |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated allowed hosts |
| `CORS_ALLOWED_ORIGINS` | Comma-separated frontend origins |
| `SECURE_SSL_REDIRECT` | TLS redirect behavior behind trusted proxy |
| `BOOTSTRAP_ON_START` | Enables first-run bootstrap |
| `BOOTSTRAP_ORGANIZATION`, `BOOTSTRAP_ORGANIZATION_SLUG` | Initial organization |
| `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_PASSWORD` | Initial administrator |
| `MAX_DOCUMENT_SIZE` | Maximum upload size in bytes |
| `ALLOWED_DOCUMENT_EXTENSIONS` | Allowed upload extensions |
| `AUDIT_RETENTION_DAYS` | Audit retention window |
| `LOG_LEVEL` | Application log level |

## Security

- Organization context is resolved from the token and `X-Organization-Slug`.
- Tenant viewsets filter every queryset by organization.
- Cross-tenant object identifiers return `404`.
- Cross-tenant foreign keys are rejected with `400`.
- Role permissions protect create, update, delete, approve, and download actions.
- Documents are stored outside public static media and downloaded through authorized endpoints.
- Sensitive actions are written to the audit log.
- Never commit `.env`; only `.env.example` is versioned.

## Operations

- Celery beat runs `process_overdue_items` hourly.
- Celery beat runs `send_management_digest` daily.
- Back up PostgreSQL and `backend_private_media` together.
- Rotate `DJANGO_SECRET_KEY`, database passwords, and admin credentials on a defined schedule.
- Use `docker compose logs -f <service>` for service logs.
- Run `verify.ps1` after dependency, migration, or configuration changes.

## Documentation

- [Architecture](docs/architecture.md)
- [API reference](docs/api.md)
- [Deployment](docs/deployment.md)
- [Development](docs/development.md)
- [Security](docs/security.md)
- [User guide](docs/user-guide.md)
- [Environment setup](ENVIRONMENT.md)

## License

MIT License. Copyright (c) 2026 n j bala manikantan. See [`LICENSE`](../LICENSE).
