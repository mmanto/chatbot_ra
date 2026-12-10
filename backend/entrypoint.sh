#!/usr/bin/env bash
set -e

alembic upgrade head
python -m app.db.seed
python -m app.db.seed_respuesta_activa

exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
