# DigiTwin Architecture

DigiTwin is built as one real, end-to-end **vertical slice** (warehouse AMR
fleet digital twin) with clearly-labeled architectural stubs for the rest of
the platform vision. See the root [README](../README.md) for what's real vs.
stubbed and why.

## System overview

```mermaid
flowchart LR
    SIM["services/simulator<br/>(mock warehouse fleet)"] -->|"POST /ingest/readings"| API
    ROS2["ros2/bridge.py<br/>(stub: same call, real robots)"] -.->|future| API

    subgraph Backend["apps/api (FastAPI)"]
        API["ingest router"] --> SVC["twin_service"]
        SVC --> DB[(Postgres + pgvector)]
        SVC --> CM["connection_manager"]
        CM <--> REDIS[(Redis pub/sub)]
        CELERY["Celery worker<br/>(health scores, anomaly sweep)"] --> DB
        CELERY --> AI["AIAdapter<br/>(Mock or OpenAI)"]
        CELERY --> CM
        AIROUTER["ai / cv / exports routers"] --> AI
        RAG["rag router<br/>(real: chunk/embed/retrieve)"] --> DB
        RAG --> AI
        AGENTS["agents/graph.py<br/>(LangGraph, 5 of 8 nodes real)"] --> AI
    end

    CM -->|WebSocket| WEB

    subgraph Frontend["apps/web (Next.js + R3F)"]
        WEB["ws-client + twin-store (Zustand)"] --> SCENE["TwinScene (3D)"]
        WEB --> PAGES["Dashboard / Alerts / Replay / Twin detail"]
    end

    OPENAI[("OpenAI Responses API")] -.->|"if OPENAI_API_KEY set"| AI
```

## Data flow: one sensor reading, end to end

1. `services/simulator` computes the next physics tick for each robot
   (`physics.py`) and POSTs a batch to `apps/api`'s `/api/v1/ingest/readings`.
2. `twin_service.ingest_readings` validates each `stream_id` against
   `sensor_streams`, writes `sensor_readings` rows, and — for `encoder`
   readings — updates the parent `twin_objects.pose` cache.
3. It publishes a `pose_update` / `sensor_update` event to a Redis
   `live:{project_id}` channel.
4. `connection_manager`'s background subscriber picks that up and fans it
   out over WebSocket (`/ws/live/{project_id}`) to every connected
   dashboard.
5. The frontend's `ws-client` dispatches the event into the Zustand
   `twin-store`; `RobotModel` lerps toward the new pose every animation
   frame.
6. Separately, the Celery beat schedule runs `recompute_health_scores`
   (~10s) and `sweep_anomalies` (~15s) against the same `sensor_readings`
   table — the latter creates an `Alert` and calls `AIAdapter.explain_alert`
   when a reading crosses a danger threshold, publishing an `alert` event
   through the same WebSocket path.

## The mock/real AI switch

Every AI-facing code path — `sweep_anomalies`, the `/api/v1/ai/*` routes,
and the two real nodes in the stub LangGraph graph — goes through
`services/ai/adapter.get_ai_adapter()`. With no `OPENAI_API_KEY`, that
returns `MockAIAdapter`, which builds deterministic, data-grounded
responses from `services/ai/prompts.py` templates — no network call, zero
cost, fully offline. With a key set, `OpenAIAdapter` sends the same
templates to the OpenAI Responses API and falls back to the mock adapter's
logic if the call fails. Nothing else in the codebase needs to change to
flip this switch.

## What's real vs. stubbed

| Area | Status | Where |
|---|---|---|
| Sensor ingest, live pose/telemetry, WebSocket fan-out | Real | `routers/ingest.py`, `services/twin_service.py`, `services/connection_manager.py` |
| Health/risk scoring, anomaly detection, alerting | Real | `services/health_score.py`, `worker/tasks.py` |
| AI explanations / RUL / summaries / Q&A (mock or OpenAI) | Real | `services/ai/` |
| 3D live twin, replay, alert feed, dashboard UI | Real | `apps/web/src/components/twin-scene/`, `app/(dashboard)/` |
| Auth (JWT session, role table) | Real, minimal | `routers/auth.py`, `deps.py` — no OAuth/password reset |
| LangGraph 8-agent graph | 5/8 nodes real (Vision/Sensor/Maintenance/Prediction/Coordinator query real data), graph runs end-to-end via `POST /api/v1/ai/agents/ask` | `agents/` |
| RAG over documents | Real — upload/chunk/embed/pgvector-retrieve/answer | `routers/rag.py`, `services/rag/` |
| Computer vision (YOLOv11/SAM/depth) | Stub, deliberately — no real image data exists anywhere in this slice to run a real model against (see `cv/pipeline.py`'s docstring) | `cv/pipeline.py` |
| ROS2 / Isaac Sim / Gazebo bridge | Stub — documented topic mapping only | `ros2/bridge.py` |
| PDF report export | Real — real data, real PDF (reportlab), real MinIO upload, real presigned download URL; also runs on the daily Celery schedule | `routers/exports.py`, `services/exports/`, `worker/tasks.py` |
| CAD export | Stub, explicit (`status: "not_implemented"` in the response, no fabricated URL) | `routers/exports.py` |
| Slack / email / voice alerting | Not implemented — no endpoint exists at all, not even a stub | — |

## Verified end-to-end (2026-08-26)

The full stack was brought up with `make up` against a real Docker daemon
(Colima on this machine) and driven end to end: logged in with the demo
credentials, watched 4 robots move live in the 3D view over a real
WebSocket feed, watched a simulator-injected fault produce a real alert
with a data-grounded mock-AI explanation, and ran the full backend test
suite (19/19) against the dockerized Postgres. Six real bugs surfaced by
actually running it (not by inspection) and were fixed:

1. **Alembic migration double-`CREATE TYPE`** — `0001_init.py` explicitly
   pre-created each Postgres enum, then `op.create_table`'s own DDL tried
   to create the same enum again and crashed with `DuplicateObjectError`.
   Fixed with `create_type=False` on the inline column type.
2. **`passlib` + modern `bcrypt` are incompatible** — `passlib`'s bcrypt
   backend probes `bcrypt.__about__.__version__`, which `bcrypt>=4.1`
   removed. `passlib` is unmaintained; switched `security.py` to call
   `bcrypt` directly.
3. **Host port collision + a separate build-time env var bug** — port 8000
   was already owned by an unrelated local service on this machine, so
   `localhost:8000` routed to the wrong process from the host (container
   traffic itself was fine). Made the api's published port configurable
   (`API_PORT`, docker-compose.yml). Separately, `NEXT_PUBLIC_API_URL`/
   `NEXT_PUBLIC_WS_URL` are inlined into the Next.js bundle at *build*
   time, but `web.Dockerfile` never accepted them as build args — setting
   them in `.env` silently had no effect on the built frontend. Fixed by
   wiring them through `docker-compose.yml`'s `build.args`, derived from
   `API_PORT` so there's one knob instead of two that can drift.
4. **Celery tasks crashed on their second run in a given forked worker
   process** — `worker/tasks.py` called `asyncio.run(...)` per task
   invocation, each spinning up a fresh event loop, but reused the
   module-level `engine` (db/session.py) and the `ConnectionManager`
   singleton's redis client — both cache connections bound to whichever
   loop first touched them. Correct for the FastAPI app (one process, one
   loop, forever); wrong for Celery's repeated `asyncio.run()` calls. This
   silently broke `sweep_anomalies` after its first success in each
   worker process — alerts simply never fired. Fixed with a `task_scope()`
   context manager that gives each task invocation its own short-lived
   engine and a reset redis client.
5. **Same root cause in the test suite** — the test `client` fixture
   reused one `AsyncSession` across multiple simulated requests within a
   test (unlike real independent HTTP requests, which each get a fresh
   session from `get_db`), causing a `MissingGreenlet` error on a later
   `GET`. Fixed by giving each simulated request its own session, matching
   production.
6. **Anomaly magnitudes didn't reliably cross their alert thresholds** —
   `physics.py`'s anomaly effects were *additive* offsets on top of
   variable baseline state (current velocity, current motor current), so
   whether an injected fault actually crossed `health_score.py`'s BANDS
   thresholds depended on what the robot happened to be doing at that
   moment. `motor_spike` in particular could never cross 15A regardless of
   state (topped out around 12.5A). Confirmed by running a fresh
   simulator start and getting zero alerts across all 4 injected
   anomalies. Fixed by making each anomaly override the relevant value
   outright (with a safety margin verified against worst-case starting
   conditions) instead of adding to a variable base.

## LangGraph nodes made real (2026-08-26)

Vision, Sensor, Maintenance, and Prediction were upgraded from pass-through
stubs to nodes that query real data — the shared `twin_service.
get_readings_summary`/`get_latest_reading` helpers (also used by
`/api/v1/ai/ask` and `/insights`, so both reasoning paths see identically-
derived context), real `MaintenanceEvent` history, and a real
`AIAdapter.estimate_rul()` call grounded in the twin object's actual
`health_score`. The graph is now reachable through the running app via
`POST /api/v1/ai/agents/ask`, not just a standalone script. Verified with
5 new DB-backed tests (`test_agents_graph.py`) and a live curl against a
real seeded twin object, whose answer correctly wove together mock CV
detections, real sensor readings, real (empty) maintenance history, and a
real health-score-grounded RUL estimate:

> "Estimated remaining useful life: 19.2 days (confidence 54%). Health
> score is 64.8/100 based on recent telemetry (camera frame analyzed:
> forklift (87%), person (61%), ... no maintenance history on file);
> extrapolating current degradation trend yields ~19.2 days to next
> required maintenance."

One real bug surfaced in the process: LangGraph's `StateGraph` calls
`typing.get_type_hints()` on the state schema at graph-build time, which
needs to resolve every field's annotation — including `_db: AsyncSession`,
threaded through state so DB-querying nodes don't need a session bound
into the graph at compile time (the compiled graph is built once and
cached; a caller's session is only valid for that caller's request). A
`TYPE_CHECKING`-guarded import left `AsyncSession` undefined at runtime,
so `get_type_hints` raised `NameError` the moment a real request tried to
build the graph — never seen in static type-checking, only when actually
invoked.

Planner, Explanation, and Report remain pass-through stubs — see their
docstrings in `agents/nodes/` for intended real behavior (conditional
routing, RAG-grounded synthesis, PDF-ready formatting).

## RAG made real, CV deliberately left stubbed (2026-08-26)

**RAG** (`services/rag/`) is now a real pipeline: `POST /api/v1/rag/documents`
chunks an uploaded plain-text/markdown document (paragraph-based, with a
fixed-size fallback for long paragraphs), embeds each chunk, and stores it;
`POST /api/v1/rag/query` embeds the question and does a real pgvector
cosine-similarity search (`document_chunks.embedding.cosine_distance(...)`)
scoped to the project, then feeds the retrieved chunks into the AI adapter
for a cited answer. Embeddings follow the same mock/real split as the AI
adapter: `MockEmbedder` uses deterministic feature hashing (the classic
"hashing trick" — lexical bag-of-words, not semantic, but genuinely
discriminates on shared vocabulary) so retrieval works with zero cost and
no network call; `OpenAIEmbedder` swaps in real `text-embedding-3-small`
embeddings when `OPENAI_API_KEY` is set, same dimensionality (1536), no
caller-side change needed. Verified with 4 DB-backed tests exercising the
real pgvector query — including one that ingests a fixture with an
unrelated "battery maintenance" paragraph next to a "LiDAR calibration"
paragraph and confirms a LiDAR-specific question retrieves the LiDAR
chunk first — and a live curl round-trip.

**Computer vision** was deliberately *not* upgraded to a real model. See
`cv/pipeline.py`'s docstring for the full reasoning: no real image data
exists anywhere in this slice (the simulator's camera reading is a
`frame_available: true` flag, not frame bytes), so a real YOLOv11/SAM
integration would have nothing real to run against — loading an actual
model to run inference on synthetic or absent images would be theater,
not a capability. `mock_detect()` remains the only implementation, and
every response is explicitly labeled `mode="mock"`.

## PDF export made real (2026-08-26)

`POST /api/v1/exports/report` now pulls real twin/health/alert data, renders
a PDF with reportlab (chosen over WeasyPrint specifically to avoid dragging
cairo/pango system packages into the Docker image), uploads it to MinIO,
and returns a real presigned download URL — verified by fetching the
object directly via the internal S3 client in a test (confirming real
`%PDF-` bytes landed in MinIO) and, live, by curling the presigned URL from
the host exactly as a browser would and getting back a real multi-page
PDF (sent to the user as a deliverable). The `generate_daily_report`
Celery task now calls the same pipeline for every project — manually
triggered once to confirm it (its real schedule is once every 24h, too
long to wait out for verification) and confirmed the file landed in MinIO
under `reports/{project_id}/daily-{date}.pdf`. CAD export and Slack/email/
voice alerting were left as explicitly-labeled stubs / not implemented at
all — see the table above.

**A second host-port collision, same shape as API_PORT's**: this machine
also has a pre-existing *native* MinIO process bound to `127.0.0.1:9000`,
unrelated to this project, colliding with the docker-compose MinIO
container's published port. Presigned download URLs were being signed
correctly but 403'd with a confusing `InvalidAccessKeyId` when actually
opened — the request was silently landing on the wrong MinIO instance
entirely, one that had never heard of this project's credentials. Fixed
the same way as API_PORT: `MINIO_API_PORT`/`MINIO_CONSOLE_PORT` are now
configurable in `docker-compose.yml`, and a new `S3_PUBLIC_URL` setting
(distinct from `S3_ENDPOINT_URL`, which is what the api container uses
over the internal docker network) is what presigned URLs are actually
signed against, since it has to be reachable from a host browser, not
from inside the container.

## Why a separate `services/simulator`

It's a standalone process that behaves like an external data source (it
POSTs to the public ingest API), not internal backend code — this mirrors
how a real robot fleet or an MQTT bridge would integrate, and keeps the
boundary between "platform" and "data source" honest. `twin_service.
ingest_readings()` is the function an MQTT subscriber would call directly
later; the simulator's HTTP POST is just today's transport.
