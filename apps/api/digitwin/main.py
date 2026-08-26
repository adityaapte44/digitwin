from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from digitwin.config import get_settings
from digitwin.routers import ai, alerts, auth, cv, exports, ingest, projects, rag, twins, ws
from digitwin.services.connection_manager import manager

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await manager.start_subscriber()
    yield
    await manager.stop()


def create_app() -> FastAPI:
    app = FastAPI(title="DigiTwin API", version="0.1.0", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router)
    app.include_router(projects.router)
    app.include_router(twins.router)
    app.include_router(ingest.router)
    app.include_router(ws.router)
    app.include_router(alerts.router)
    app.include_router(ai.router)
    app.include_router(rag.router)
    app.include_router(cv.router)
    app.include_router(exports.router)

    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok"}

    return app


app = create_app()
