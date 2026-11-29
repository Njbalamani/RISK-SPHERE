#!/bin/sh
set -e

python manage.py migrate --noinput
python manage.py collectstatic --noinput

if [ "$BOOTSTRAP_ON_START" = "true" ]; then
  python manage.py bootstrap \
    --organization "$BOOTSTRAP_ORGANIZATION" \
    --slug "$BOOTSTRAP_ORGANIZATION_SLUG" \
    --email "$BOOTSTRAP_ADMIN_EMAIL" \
    --password "$BOOTSTRAP_ADMIN_PASSWORD"
fi

exec "$@"
