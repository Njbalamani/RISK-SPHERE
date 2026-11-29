# Security

## Authentication

- Token authentication is enabled through DRF authtoken.
- Passwords are validated with Django password validators.
- Password change rotates the API token.
- Public registration is disabled unless `ALLOW_PUBLIC_REGISTRATION=true`.

## Tenant isolation

Every tenant-owned model inherits `TenantModel`. Every tenant viewset filters by the organization resolved from the request. A user who is not a member of the selected organization receives `403`. Referencing an object from another tenant returns `404`. Passing a foreign key from another tenant returns `400`.

## Roles

- Administrator: full administrative control
- Auditor: read and audit/compliance workflow access
- Risk manager: risk and program management access
- Department manager: department-scoped management access

Server-side permissions remain authoritative even when UI controls are hidden.

## Documents

- Files are stored outside the public media URL space.
- Uploads are restricted by extension and maximum size.
- Each document records original name, content type, byte size, and SHA-256 checksum.
- Downloads require authentication, tenant membership, and authorization.
- Every download writes an audit log entry.

## Audit logging

Creates, updates, deletes, downloads, and selected workflow transitions are written to `AuditLog` with user, action, entity type, entity identifier, changes, IP address, user agent, and timestamp.

## HTTP security

Custom middleware adds:

- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Permissions-Policy`
- HSTS for secure requests

Production settings enable secure cookies and optional SSL redirect.

## Compliance claim disclaimer

RiskSphere supports compliance monitoring and does not certify compliance. The seeded organization settings include this disclaimer, and it is displayed in the application shell and login page.
