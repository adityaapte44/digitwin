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
        AIROUTER["ai / rag / cv / exports routers"] --> AI
        AIROUTER -.stub.-> RAGDOC[("RAG docs<br/>not built")]
        AGENTS["agents/graph.py<br/>(LangGraph, 2 of 8 nodes real)"] --> AI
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
| LangGraph 8-agent graph | 2/8 nodes real, graph runs end-to-end | `agents/` |
| RAG over documents | Stub — real contract, mocked response | `routers/rag.py` |
| Computer vision (YOLOv11/SAM/depth) | Stub — mocked bounding boxes | `cv/pipeline.py` |
| ROS2 / Isaac Sim / Gazebo bridge | Stub — documented topic mapping only | `ros2/bridge.py` |
| PDF reports / CAD export / Slack / email / voice | Stub — endpoints return placeholder job ids | `routers/exports.py` |

## Why a separate `services/simulator`

It's a standalone process that behaves like an external data source (it
POSTs to the public ingest API), not internal backend code — this mirrors
how a real robot fleet or an MQTT bridge would integrate, and keeps the
boundary between "platform" and "data source" honest. `twin_service.
ingest_readings()` is the function an MQTT subscriber would call directly
later; the simulator's HTTP POST is just today's transport.
