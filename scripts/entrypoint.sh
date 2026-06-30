#!/bin/sh
set -e

# Only the app service runs migrations (RUN_MIGRATIONS=1); worker/beat skip them.
if [ "${RUN_MIGRATIONS:-0}" = "1" ]; then
  echo "Applying database migrations..."
  alembic upgrade head
fi

exec "$@"
