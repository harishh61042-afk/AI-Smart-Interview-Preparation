#!/bin/sh
set -eu
umask 077
export LIBREOFFICE_TIMEOUT_SECONDS="${LIBREOFFICE_TIMEOUT_SECONDS:-75}"
cd /app/backend
python -m render_app
exec gunicorn --bind "0.0.0.0:${PORT:-10000}" --workers 1 --threads 2 \
  --timeout 210 --graceful-timeout 30 --max-requests 120 --max-requests-jitter 20 \
  --worker-tmp-dir /dev/shm --error-logfile - render_app:application
