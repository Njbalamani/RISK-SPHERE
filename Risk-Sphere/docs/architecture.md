# Architecture

RiskSphere is split into a DRF backend, a React SPA, and supporting services.

## Backend

- `config/settings/base.py`: shared settings
- `config/settings/dev.py`: local development settings
- `config/settings/prod.py`: production security settings
- `config/settings/test.py`: isolated in-memory test settings
- `config/urls.py`: health check and `/api/` route tree
- `config/celery.py`: Celery application
- `apps/core/exports.py`: shared CSV export helpers and mixin

Django applications:

- `apps.core`: tenant model base, permissions, middleware, audit log, tasks, tests, management commands
- `apps.tenancy`: organizations, departments, memberships, roles
- `apps.users`: authentication, profile, user directory
- `apps.documents`: private storage, upload validation, secure downloads
- `apps.risks`: risk register, categories, treatments
- `apps.compliance`: frameworks, requirements, controls, mappings, assessments, responses, evidence, monitoring
- `apps.audits`: audits, assignments, checklists, findings, reports
- `apps.policies`: policies, versions, acknowledgments, reviews
- `apps.vendors`: vendors, templates, assessments, questionnaires, reviews
- `apps.incidents`: incidents, control failures, escalations
- `apps.actions`: corrective actions
- `apps.workflows`: approval workflows, approvals, notifications, tasks, escalation rules
- `apps.analytics`: dashboard, trends, policy, vendor, control, and workload endpoints

## Tenant isolation

`TenantModel` adds `organization`, ownership timestamps, and creator/updater fields. `TenantViewSetMixin` filters every queryset by the organization resolved from `X-Organization-Slug` or `?organization=`. Cross-tenant object IDs return `404`. Unauthorized organization headers return `403`. Cross-tenant foreign keys are rejected with `400`.

## Frontend

- `src/api/client.ts`: token, organization header, JSON/FormData requests, downloads
- `src/contexts/AuthContext.tsx`: login, profile, organization switching, role checks
- `src/components/Layout.tsx`: premium application shell and navigation
- `src/components/ResourceManager.tsx`: generic CRUD, filters, sorting, pagination, CSV export, actions, modals
- `src/components/Ui.tsx`: shared page headers, panels, badges, states, and feedback primitives
- `src/format.ts`: formatting and status tone helpers
- `src/config/resources.ts`: endpoint and field definitions for every module
- `src/pages/Dashboard.tsx`: executive overview with workload and document KPIs
- `src/pages/Analytics.tsx`: trends, heatmaps, framework scores, audit completion, department comparison, vendor and control insights
- `src/pages/MyWork.tsx`: approvals, tasks, notifications, team workload, and quick actions
- `src/pages/Login.tsx`: secure sign-in
- `src/pages/Profile.tsx`: profile and password management
- `src/styles/global.css`: premium corporate design system

## Services

- PostgreSQL: primary relational store in deployment
- Redis: Celery broker and result backend
- Celery worker: background job execution
- Celery beat: scheduled overdue processing and management digest
- Nginx: serves the SPA and proxies `/api/`

## Storage

Uploaded documents are written to `PRIVATE_MEDIA_ROOT`, defaulting to `backend/private_media`. Files are never exposed through Django static media serving. Downloads are authorized through `/api/documents/{id}/download/` and logged in the audit trail.
