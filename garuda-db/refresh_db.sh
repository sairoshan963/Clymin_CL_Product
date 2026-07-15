#!/usr/bin/env bash
# One-command master-DB refresh: rebuild CSVs from the current JSON + veda, reload Postgres,
# run the over-merge guard. Run this after a NEW CATEGORY, new raw, or a vocab/segment change.
#   bash garuda-db/refresh_db.sh
set -euo pipefail
cd "$(dirname "$0")/.."

echo "▶ Postgres up?"; ( cd garuda-db && docker compose up -d >/dev/null 2>&1 ) || true
echo "▶ build (JSON + veda → CSV, mint LST, reconstruct segments)"; .venv/bin/python garuda-db/build_master_db.py
echo "▶ load (schema + COPY + views)";                              .venv/bin/python garuda-db/load_postgres.py
echo "▶ guard (no over-merge)";                                     .venv/bin/python garuda-db/check_no_overmerge.py
echo "✅ master DB refreshed → postgresql://garuda:garuda@localhost:5435/garuda"
