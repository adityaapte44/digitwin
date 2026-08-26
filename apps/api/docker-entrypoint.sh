#!/bin/sh
set -e

echo "Waiting for database..."
python - <<'PYEOF'
import sys
import time

from sqlalchemy import create_engine, text

from digitwin.config import get_settings

settings = get_settings()
engine = create_engine(settings.sync_database_url)

for _ in range(30):
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        break
    except Exception:
        time.sleep(2)
else:
    sys.exit("Database never became available")
PYEOF

echo "Running migrations..."
alembic upgrade head

# Only the api service (CMD starts with uvicorn) seeds demo data — the
# worker container shares this entrypoint but overrides CMD with celery,
# so it skips this and avoids a seed race against the api container.
if [ "$1" = "uvicorn" ]; then
  echo "Seeding demo data..."
  python scripts/seed.py
fi

exec "$@"
