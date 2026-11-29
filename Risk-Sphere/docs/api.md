# API Reference

Base URL: `/api/`

Authentication: `Authorization: Token <token>`

Tenant selection: `X-Organization-Slug: <slug>` or `?organization=<slug>`

Lists are paginated with `count`, `next`, `previous`, and `results`. They support `search`, `ordering`, filters, and CSV export where configured. Custom analytics actions return raw JSON.

## CSV export

The following list routes support `?export=csv` plus supported filter parameters:

- `/api/risks/`
- `/api/audits/findings/`
- `/api/actions/corrective-actions/`
- `/api/vendors/`
- `/api/audit-logs/`
- `/api/compliance/frameworks/`

Document downloads are authenticated at `/api/documents/{id}/download/` and recorded in the audit log.

## Authentication

- `POST /api/auth/login/`
- `POST /api/auth/logout/`
- `POST /api/auth/register/` disabled by default
- `GET/PATCH /api/auth/me/`
- `POST /api/auth/password/change/`
- `GET /api/auth/users/`
- `GET /api/auth/users/{id}/`
- `GET /api/auth/users/me/`
- `GET /api/auth/users/choices/`

## Core and tenancy

- `GET /api/audit-logs/`
- `GET /api/organizations/current/`
- CRUD `/api/organizations/`
- CRUD `/api/departments/`
- CRUD `/api/memberships/`

## Documents

- CRUD `/api/documents/`
- `GET /api/documents/stats/`
- `GET /api/documents/{id}/download/`

## Risks

- CRUD `/api/risks/`
- CRUD `/api/risks/categories/`
- CRUD `/api/risks/treatments/`

## Compliance

- CRUD `/api/compliance/frameworks/`
- `POST /api/compliance/frameworks/{id}/apply-config/`
- `GET /api/compliance/frameworks/compliance_status/`
- CRUD `/api/compliance/requirements/`
- CRUD `/api/compliance/controls/`
- CRUD `/api/compliance/control-mappings/`
- CRUD `/api/compliance/assessments/`
- CRUD `/api/compliance/responses/`
- CRUD `/api/compliance/evidence/`
- CRUD `/api/compliance/monitoring/`

## Audits

- CRUD `/api/audits/`
- CRUD `/api/audits/assignments/`
- CRUD `/api/audits/checklists/`
- CRUD `/api/audits/findings/`
- `POST /api/audits/findings/{id}/resolve/`
- CRUD `/api/audits/reports/`
- `POST /api/audits/reports/{id}/approve/`

## Policies

- CRUD `/api/policies/`
- CRUD `/api/policies/versions/`
- `POST /api/policies/versions/{id}/approve/`
- CRUD `/api/policies/acknowledgments/`
- `POST /api/policies/acknowledgments/{id}/acknowledge/`
- CRUD `/api/policies/reviews/`
- `POST /api/policies/reviews/{id}/complete/`

## Vendors

- CRUD `/api/vendors/`
- `GET /api/vendors/{id}/profile/`
- CRUD `/api/vendors/templates/`
- CRUD `/api/vendors/assessments/`
- `POST /api/vendors/assessments/{id}/sync_scores/`
- CRUD `/api/vendors/questionnaires/`
- CRUD `/api/vendors/reviews/`

## Incidents

- CRUD `/api/incidents/`
- `POST /api/incidents/{id}/resolve/`
- CRUD `/api/incidents/control-failures/`
- `POST /api/incidents/control-failures/{id}/remediate/`
- CRUD `/api/incidents/escalations/`
- `POST /api/incidents/escalations/{id}/acknowledge/`

## Corrective actions

- CRUD `/api/actions/corrective-actions/`
- `POST /api/actions/corrective-actions/{id}/complete/`
- `POST /api/actions/corrective-actions/{id}/escalate/`

## Workflows

- CRUD `/api/workflows/workflows/`
- CRUD `/api/workflows/approvals/`
- `POST /api/workflows/approvals/{id}/decide/` with `decision` and optional `comment`
- `POST /api/workflows/approvals/{id}/cancel/`
- CRUD `/api/workflows/notifications/`
- `POST /api/workflows/notifications/{id}/mark_read/`
- `POST /api/workflows/notifications/mark_all_read/`
- CRUD `/api/workflows/tasks/`
- `POST /api/workflows/tasks/{id}/complete/`
- CRUD `/api/workflows/escalation-rules/`

## Analytics

- `GET /api/analytics/`
- `GET /api/analytics/risk-heatmap/`
- `GET /api/analytics/compliance-scores/`
- `GET /api/analytics/audit-completion/`
- `GET /api/analytics/overdue-actions/`
- `GET /api/analytics/department-comparison/`
- `GET /api/analytics/trends/`
- `GET /api/analytics/policy-compliance/`
- `GET /api/analytics/vendor-risk/`
- `GET /api/analytics/control-effectiveness/`
- `GET /api/analytics/workload/`

## Health

- `GET /healthz`
