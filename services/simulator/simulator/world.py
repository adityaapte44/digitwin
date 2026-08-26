"""Discovers the seeded demo world from the API rather than hardcoding IDs
— scripts/seed.py generates fresh UUIDs each time the DB is reset, so the
simulator looks up the project, its robot twin objects, and each robot's
sensor streams by name/type at startup.
"""
import asyncio
import logging
from dataclasses import dataclass, field

import httpx

from simulator.config import API_URL

logger = logging.getLogger(__name__)

# Waypoint patrol loops within the seeded warehouse's floor plan bounds
# (see apps/api/scripts/seed.py FLOOR_PLAN — roughly -18..18 x, -11..11 y).
PATROL_LOOP_A = [(-16, -9), (-16, 9), (12, 9), (12, -9)]
PATROL_LOOP_B = [(16, -9), (16, 9), (-12, 9), (-12, -9)]
DOCK_POINT = (0, 10)
IDLE_POINT = (-4, -2)

BEHAVIORS = ["patrol_a", "patrol_b", "dock_cycle", "idle_then_move"]


@dataclass
class RobotSim:
    twin_object_id: str
    name: str
    streams: dict[str, str]  # sensor_type -> stream_id
    behavior: str
    x: float = 0.0
    y: float = 0.0
    yaw: float = 0.0
    velocity: float = 0.0
    waypoint_idx: int = 0
    battery_pct: float = 95.0
    motor_current: float = 2.0
    temperature: float = 35.0
    docked: bool = False
    idle_timer: float = 0.0
    anomaly: dict | None = None  # {"kind": str, "remaining": float}

    def waypoints(self) -> list[tuple[float, float]]:
        if self.behavior == "patrol_a":
            return PATROL_LOOP_A
        if self.behavior == "patrol_b":
            return PATROL_LOOP_B
        if self.behavior == "dock_cycle":
            return [DOCK_POINT, (-6, 4), DOCK_POINT]
        return [IDLE_POINT, (2, -6), IDLE_POINT]


@dataclass
class World:
    project_id: str
    robots: list[RobotSim] = field(default_factory=list)


async def discover_world(client: httpx.AsyncClient) -> World:
    projects = (await client.get(f"{API_URL}/api/v1/projects")).json()
    if not projects:
        raise RuntimeError("No projects found — has scripts/seed.py been run?")
    project = projects[0]

    twins = (await client.get(f"{API_URL}/api/v1/projects/{project['id']}/twins")).json()
    robot_twins = sorted((t for t in twins if t["type"] == "robot"), key=lambda t: t["name"])

    robots = []
    for i, twin in enumerate(robot_twins):
        streams_resp = (await client.get(f"{API_URL}/api/v1/twins/{twin['id']}/streams")).json()
        streams = {s["sensor_type"]: s["id"] for s in streams_resp}
        robots.append(
            RobotSim(
                twin_object_id=twin["id"],
                name=twin["name"],
                streams=streams,
                behavior=BEHAVIORS[i % len(BEHAVIORS)],
            )
        )

    logger.info("Discovered project %s with %d robots", project["name"], len(robots))
    return World(project_id=project["id"], robots=robots)


async def wait_for_world(max_attempts: int = 60, delay_s: float = 2.0) -> tuple[httpx.AsyncClient, World]:
    client = httpx.AsyncClient(timeout=10.0)
    for attempt in range(max_attempts):
        try:
            health = await client.get(f"{API_URL}/health")
            if health.status_code == 200:
                world = await discover_world(client)
                if world.robots:
                    return client, world
                logger.info("API up but no robots seeded yet, retrying...")
        except httpx.HTTPError:
            logger.info("Waiting for API at %s (attempt %d/%d)...", API_URL, attempt + 1, max_attempts)
        await asyncio.sleep(delay_s)
    raise RuntimeError(f"API at {API_URL} never became ready with seeded robots")
