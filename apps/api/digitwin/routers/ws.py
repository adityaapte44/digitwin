from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from digitwin.services.connection_manager import manager

router = APIRouter(tags=["ws"])


@router.websocket("/ws/live/{project_id}")
async def live_feed(websocket: WebSocket, project_id: str) -> None:
    await manager.connect(project_id, websocket)
    try:
        while True:
            # Client doesn't send anything meaningful today; keep the
            # connection open and drain any pings/keepalives it sends.
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(project_id, websocket)
