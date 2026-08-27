# DigiTwin

An AI-powered digital twin for a warehouse robot fleet: live sensor telemetry
drives a real-time 3D visualization, an anomaly/health-scoring pipeline
raises alerts, and an AI layer explains them, estimates remaining useful
life, and answers natural-language questions — grounded in the fleet's
actual data.

This repo is one real, end-to-end **vertical slice** (a warehouse AMR fleet),
not the full platform vision built shallowly. The section below is a direct,
honest breakdown of what actually runs vs. what's mocked or stubbed — see
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full technical detail,
data-flow diagram, and a dated log of the real bugs found by actually
running each piece.

## Tech stack

- **Backend:** FastAPI, SQLAlchemy (async), Alembic, Celery + Redis, PostgreSQL + pgvector
- **Frontend:** Next.js 15, React, TypeScript, Tailwind, shadcn/ui, React Three Fiber (3D)
- **AI:** OpenAI Responses API when `OPENAI_API_KEY` is set, otherwise a deterministic offline mock adapter — same code path either way, so the app is fully usable with zero API cost
- **Infra:** Docker Compose, MinIO (S3-compatible object storage), a standalone Python fleet simulator standing in for real robots

## What this does — highlights

- **Live 3D digital twin:** 4 simulated robots physically move around a
  warehouse floor plan in the browser, driven by real sensor readings
  flowing through Postgres → Redis pub/sub → WebSocket, not polling or
  fake animation.
- **Grounded AI, not decorative AI:** every alert explanation, RUL
  estimate, and Q&A answer is built from the twin's actual live sensor
  values and history. With no OpenAI key it runs on a deterministic mock
  adapter that still reads real data (`mode: "mock"` is shown in the UI,
  not hidden); set `OPENAI_API_KEY` and the identical code path calls the
  real OpenAI API instead.
- **RAG over uploaded documents:** upload a text/markdown doc, and
  questions get answered against real chunked, embedded, pgvector-searched
  content — not a keyword grep.

## What actually works vs. what's stubbed

Verified by running the stack fresh (`docker compose down -v && up
--build`), clicking through every page, and exercising every endpoint —
not just by reading the code.

| Feature | Status |
|---|---|
| Sensor ingest, live pose/telemetry, WebSocket fan-out to the 3D view | **Real** |
| Health/risk scoring and anomaly detection (Celery, real thresholds) | **Real** |
| Alerting, incl. AI-generated explanation grounded in the triggering data | **Real** |
| Historical replay (scrub a time range, watch past positions) | **Real** |
| AI explanations / RUL estimates / Q&A (mock adapter or real OpenAI) | **Real**, mode always labeled in the response |
| RAG document upload, chunking, embedding, pgvector retrieval | **Real** — retrieval genuinely finds the right chunk; in mock mode the answer text is a templated hint plus the raw retrieved passage, not true LLM synthesis (upgrades automatically with an API key) |
| PDF report export (real data → real PDF → MinIO → presigned download) | **Real**, incl. a verified downloadable multi-page PDF |
| Auth (JWT session, org/project/role model) | **Real, minimal** — no OAuth, no password reset |
| LangGraph multi-agent graph | **Partial** — 5 of 8 nodes (Vision, Sensor, Maintenance, Prediction, Coordinator) query real data end-to-end via `POST /api/v1/ai/agents/ask`; Planner, Explanation, and Report are pass-through stubs |
| Computer vision (camera feed, object detection) | **Explicit mock** — the UI literally says "camera feed placeholder"; the simulator never produces real image bytes, so there's no real image for a real model to run against |
| CAD export | **Explicit stub** — the endpoint responds `status: "not_implemented"`, no fabricated file |
| ROS2 / Isaac Sim / Gazebo bridge | **Stub** — documented topic mapping only, never run against real ROS2 |
| Slack / email / voice alerting | **Not implemented** — no endpoint exists |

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

## Development

This project was built with [Claude Code](https://claude.com/claude-code)
doing the implementation, with me directing the architecture, scoping which
features would be real vs. explicitly stubbed, and reviewing/verifying the
result — including personally driving the app end to end (not just reading
diffs) before treating any feature as done. `docs/ARCHITECTURE.md` keeps a
dated log of that verification process, including the real bugs it
surfaced and how they were fixed.
