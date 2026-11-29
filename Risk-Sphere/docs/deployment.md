# Deployment

## Docker deployment

1. Copy the environment template:

```powershell
cd Risk-Sphere
copy .env.example .env
```

2. Change the database password, Django secret key, admin password, allowed hosts, and CORS origins.

3. Build and start:

```powershell
docker compose up --build -d
```

4. Verify:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\validate-deployment.ps1
docker compose ps
docker compose logs -f backend
curl http://127.0.0.1:8000/healthz
```

5. Open `http://127.0.0.1:8080`.

## Services

- `db`: PostgreSQL 16
- `redis`: Redis 7
- `backend`: Django REST API served by Gunicorn
- `celery-worker`: processes background tasks
- `celery-beat`: schedules overdue processing and management digests
- `frontend`: Nginx serving the production React build and proxying `/api/`

## Volumes

- `postgres_data`: database files
- `backend_media`: public media root
- `backend_private_media`: private document storage
- `backend_static`: collected static files

## Production hardening checklist

- Set a long random `DJANGO_SECRET_KEY`.
- Replace `BOOTSTRAP_ADMIN_PASSWORD` immediately after first login.
- Set `DJANGO_ALLOWED_HOSTS` to your real domain.
- Set `CORS_ALLOWED_ORIGINS` to the real frontend origin.
- Enable TLS and set `SECURE_SSL_REDIRECT=true` behind a trusted proxy.
- Restrict database and Redis network access.
- Backup PostgreSQL and `backend_private_media` together.
- Rotate tokens and credentials on a defined schedule.

## Database configuration

The backend defaults to SQLite for local development. Docker Compose configures PostgreSQL through:

```text
DB_ENGINE=django.db.backends.postgresql
DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT
```

## Celery schedule

- `process_overdue_items`: hourly
- `send_management_digest`: daily

## Logs

Use `docker compose logs -f <service>` for application logs. Django logs use a verbose formatter with timestamp, level, logger name, and message.
