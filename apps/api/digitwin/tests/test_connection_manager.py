import pytest

from digitwin.services.connection_manager import ConnectionManager


class FakeWebSocket:
    def __init__(self):
        self.accepted = False
        self.sent: list[dict] = []
        self.fail = False

    async def accept(self):
        self.accepted = True

    async def send_json(self, message: dict):
        if self.fail:
            raise RuntimeError("connection closed")
        self.sent.append(message)


@pytest.mark.asyncio
async def test_connect_registers_and_accepts_websocket():
    mgr = ConnectionManager()
    ws = FakeWebSocket()

    await mgr.connect("project-1", ws)

    assert ws.accepted
    assert ws in mgr._connections["project-1"]


@pytest.mark.asyncio
async def test_broadcast_local_delivers_to_all_connections_for_project():
    mgr = ConnectionManager()
    ws1, ws2, other_project_ws = FakeWebSocket(), FakeWebSocket(), FakeWebSocket()
    await mgr.connect("project-1", ws1)
    await mgr.connect("project-1", ws2)
    await mgr.connect("project-2", other_project_ws)

    message = {"type": "pose_update", "twin_object_id": "abc"}
    await mgr.broadcast_local("project-1", message)

    assert ws1.sent == [message]
    assert ws2.sent == [message]
    assert other_project_ws.sent == []


@pytest.mark.asyncio
async def test_broadcast_local_drops_dead_connections():
    mgr = ConnectionManager()
    good, dead = FakeWebSocket(), FakeWebSocket()
    dead.fail = True
    await mgr.connect("project-1", good)
    await mgr.connect("project-1", dead)

    await mgr.broadcast_local("project-1", {"type": "ping"})

    assert good.sent == [{"type": "ping"}]
    assert dead not in mgr._connections["project-1"]


@pytest.mark.asyncio
async def test_disconnect_removes_websocket():
    mgr = ConnectionManager()
    ws = FakeWebSocket()
    await mgr.connect("project-1", ws)

    mgr.disconnect("project-1", ws)

    assert ws not in mgr._connections["project-1"]
