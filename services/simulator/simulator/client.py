import asyncio
import logging
import random

import httpx

from simulator.config import API_URL
from simulator.world import RobotSim

logger = logging.getLogger(__name__)


def build_readings(robot: RobotSim) -> list[dict]:
    readings = []

    if "encoder" in robot.streams:
        readings.append(
            {
                "stream_id": robot.streams["encoder"],
                "value": robot.velocity,
                "value_json": {"x": round(robot.x, 3), "y": round(robot.y, 3), "z": 0, "yaw": round(robot.yaw, 3)},
            }
        )
    if "battery" in robot.streams:
        readings.append({"stream_id": robot.streams["battery"], "value": round(robot.battery_pct, 2)})
    if "motor_current" in robot.streams:
        readings.append({"stream_id": robot.streams["motor_current"], "value": round(robot.motor_current, 2)})
    if "temperature" in robot.streams:
        readings.append({"stream_id": robot.streams["temperature"], "value": round(robot.temperature, 2)})

    if "lidar" in robot.streams:
        dropout = robot.anomaly is not None and robot.anomaly["kind"] == "lidar_dropout"
        if not dropout:
            nearest_obstacle_m = round(random.uniform(0.8, 6.0), 2)
            readings.append(
                {
                    "stream_id": robot.streams["lidar"],
                    "value": nearest_obstacle_m,
                    "value_json": {"nearest_obstacle_m": nearest_obstacle_m, "point_count": random.randint(180, 360)},
                }
            )
    if "camera" in robot.streams:
        readings.append({"stream_id": robot.streams["camera"], "value": 1.0, "value_json": {"frame_available": True}})

    return readings


async def post_batch(client: httpx.AsyncClient, project_id: str, readings: list[dict], max_retries: int = 3) -> bool:
    if not readings:
        return True

    payload = {"project_id": project_id, "readings": readings}
    for attempt in range(max_retries):
        try:
            resp = await client.post(f"{API_URL}/api/v1/ingest/readings", json=payload, timeout=5.0)
            resp.raise_for_status()
            return True
        except httpx.HTTPError as exc:
            logger.warning("Ingest POST failed (attempt %d/%d): %s", attempt + 1, max_retries, exc)
            await asyncio.sleep(0.5 * (attempt + 1))
    return False
