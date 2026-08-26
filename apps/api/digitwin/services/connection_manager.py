import asyncio
import json
import logging
from collections import defaultdict

import redis.asyncio as aioredis
from fastapi import WebSocket

from digitwin.config import get_settings

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Fans out live twin events to WebSocket clients.

    Broadcasts go through a Redis pub/sub channel (`live:{project_id}`)
    rather than direct in-process delivery so this stays correct if the API
    is ever scaled to multiple replicas — today, with a single replica,
    publish() and the subscriber loop round-trip through Redis but land on
    the same process.
    """

    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)
        self._redis: aioredis.Redis | None = None
        self._pubsub_task: asyncio.Task | None = None

    async def connect(self, project_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[project_id].add(websocket)

    def disconnect(self, project_id: str, websocket: WebSocket) -> None:
        self._connections[project_id].discard(websocket)

    async def broadcast_local(self, project_id: str, message: dict) -> None:
        dead = []
        for ws in self._connections.get(project_id, set()):
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._connections[project_id].discard(ws)

    async def publish(self, project_id: str, message: dict) -> None:
        redis = await self._get_redis()
        await redis.publish(f"live:{project_id}", json.dumps(message, default=str))

    async def _get_redis(self) -> aioredis.Redis:
        if self._redis is None:
            settings = get_settings()
            self._redis = aioredis.from_url(settings.redis_url)
        return self._redis

    async def start_subscriber(self) -> None:
        redis = await self._get_redis()
        pubsub = redis.pubsub()
        await pubsub.psubscribe("live:*")
        self._pubsub_task = asyncio.create_task(self._listen(pubsub))

    async def _listen(self, pubsub) -> None:
        async for message in pubsub.listen():
            if message["type"] != "pmessage":
                continue
            channel = message["channel"]
            channel = channel.decode() if isinstance(channel, bytes) else channel
            project_id = channel.split(":", 1)[1]
            try:
                data = json.loads(message["data"])
            except Exception:
                logger.warning("Dropping malformed pubsub message on %s", channel)
                continue
            await self.broadcast_local(project_id, data)

    async def stop(self) -> None:
        if self._pubsub_task:
            self._pubsub_task.cancel()
        if self._redis:
            await self._redis.close()


manager = ConnectionManager()
