#!/bin/sh
# Avvio del container: attende il database, applica le migrazioni, prepara i dati iniziali, avvia il server.
set -e

wait_for_db() {
  tries=0
  until python - <<'PY'
from sqlalchemy import create_engine, text
from app.core.config import get_settings
with create_engine(get_settings().sync_database_url).connect() as conn:
    conn.execute(text("SELECT 1"))
PY
  do
    tries=$((tries + 1))
    if [ "$tries" -ge 30 ]; then
      echo "Database non raggiungibile dopo 60 secondi: controlla DB_HOST, DB_USER e DB_PASSWORD." >&2
      exit 1
    fi
    echo "In attesa del database ($tries/30)..."
    sleep 2
  done
}

case "$1" in
  web)
    wait_for_db
    alembic upgrade head
    python -m app.bootstrap
    exec gunicorn app.main:app \
      --worker-class uvicorn.workers.UvicornWorker \
      --workers "${WEB_CONCURRENCY:-2}" \
      --bind "0.0.0.0:${PORT:-8000}" \
      --forwarded-allow-ips "${FORWARDED_ALLOW_IPS:-*}" \
      --timeout 120 \
      --access-logfile - \
      --error-logfile -
    ;;
  migrate)
    wait_for_db
    alembic upgrade head
    python -m app.bootstrap
    ;;
  import-legacy)
    shift
    exec python -m app.import_legacy "$@"
    ;;
  *)
    exec "$@"
    ;;
esac
