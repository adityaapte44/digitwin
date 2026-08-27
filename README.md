# DigiTwin

An AI-powered digital twin platform: live sensor telemetry from a physical
system flows into a browser-based 3D digital twin, with an AI layer that
explains anomalies, estimates remaining useful life, and answers natural
language questions about the fleet.

This repo implements one real, end-to-end **vertical slice** — a warehouse
AMR (autonomous mobile robot) fleet — rather than the full platform vision
in one pass. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for what's
fully real vs. architecturally stubbed, and why.

## Quickstart

Requires Docker and Docker Compose. Copy the env file, then bring up the
stack:

```bash
cp .env.example .env
make up
```

This builds and starts Postgres (with pgvector), Redis, MinIO, the FastAPI
backend, a Celery worker, the mock sensor simulator, and the Next.js
frontend. On first boot the `api` container runs migrations and seeds a
demo project automatically — no manual setup step is required.

Open **http://localhost:3000** and sign in with:

- **Email:** `demo@digitwin.dev`
- **Password:** `digitwin-demo`

You should see 4 warehouse robots moving around a floor plan in real time.
Roughly every 2-4 minutes the simulator injects a fault (battery sag, motor
current spike, temperature runaway, or LiDAR dropout) into a random robot;
within about 15-60 seconds an alert should appear in the feed with an
AI-generated explanation — grounded in the actual sensor numbers, generated
by the offline mock AI adapter (no API key needed, zero cost).

To use real OpenAI responses instead of the mock adapter, set
`OPENAI_API_KEY` in `.env` and restart just the backend:

```bash
docker compose -f infra/docker-compose.yml up -d --build api worker
```

Nothing else changes — every AI-facing code path goes through the same
adapter interface (see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#the-mockreal-ai-switch)).

If `docker compose up` fails to bind a port (8000, 9000, or 9001 already in
use by something else on your machine), set `API_PORT`, `MINIO_API_PORT`,
and/or `MINIO_CONSOLE_PORT` in `.env` — see the comments in
[.env.example](.env.example). If you change `MINIO_API_PORT`, also update
`S3_PUBLIC_URL` to match, or presigned download URLs (e.g. PDF report
links) will fail with a confusing `InvalidAccessKeyId` rather than an
obvious port error.

## Other commands

```bash
make down     # stop and remove volumes
make logs     # tail all service logs
make seed     # re-run the demo seed (no-op if already seeded)
make test     # run the backend test suite
```

## Project layout

```
apps/web/          Next.js 15 + React + TypeScript + Tailwind + shadcn/ui + React Three Fiber
apps/api/           FastAPI + SQLAlchemy + Alembic + Celery
services/simulator/ Standalone mock warehouse sensor simulator
packages/shared-types/  Generated API types (on demand, see its README)
infra/               docker-compose.yml, Dockerfiles, Postgres init SQL
docs/                Architecture notes
```

## Environment variables

See [.env.example](.env.example) for the full list. The only one you're
likely to change is `OPENAI_API_KEY` — everything else has a working
default for local Docker Compose use.

## Running the backend tests

The test suite is integration-style (real Postgres, since the schema uses
JSONB/UUID/ENUM/pgvector types SQLite can't represent) and runs inside the
`api` container against the dockerized database:

```bash
make up      # in another terminal, once the stack is healthy
make test
```

A handful of tests (`test_health_score.py`, `test_ai_mock_adapter.py`,
`test_connection_manager.py`) have no database dependency and can also run
directly from `apps/api` in a local virtualenv with `pip install -e ".[dev]"`
then `pytest digitwin/tests/test_health_score.py digitwin/tests/test_ai_mock_adapter.py digitwin/tests/test_connection_manager.py`.

## What's real vs. stubbed, and known gaps

This is a scoped build, not a shortcut — see the table in
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#whats-real-vs-stubbed) for the
full breakdown, and the "Verified end-to-end" / dated sections below it for
what's actually been run (not just written) and the real bugs that surfaced
along the way. As of the last verification pass: sensor ingest, live 3D
twin, health/anomaly detection and alerting, the mock/real AI switch, RAG
(document upload/chunk/embed/retrieve), 5 of 8 LangGraph agent nodes, and
PDF report export are all real and confirmed working against a fresh
`docker compose down -v && up` with zero manual steps. Auth is real-shaped
but minimal (no OAuth/password reset). Computer vision stays an explicit
mock — there's no real image data anywhere in this slice for a real model
to run against (see `cv/pipeline.py`). CAD export and Slack/email/voice
alerting are explicit stubs / not implemented. The ROS2 bridge is
documentation-only, untested against real ROS2/Gazebo (no such environment
was available).
