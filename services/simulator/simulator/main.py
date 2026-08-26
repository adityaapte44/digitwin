import asyncio
import logging

from simulator import physics
from simulator.anomaly_injector import AnomalyInjector
from simulator.client import build_readings, post_batch
from simulator.config import TICK_INTERVAL
from simulator.world import wait_for_world

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


async def run() -> None:
    client, world = await wait_for_world()
    injector = AnomalyInjector()
    logger.info("Simulator started for project %s (%d robots) at %.1f Hz", world.project_id, len(world.robots), 1 / TICK_INTERVAL)

    try:
        while True:
            for robot in world.robots:
                physics.step(robot, TICK_INTERVAL)
            injector.tick(world.robots, TICK_INTERVAL)

            for robot in world.robots:
                readings = build_readings(robot)
                await post_batch(client, world.project_id, readings)

            await asyncio.sleep(TICK_INTERVAL)
    finally:
        await client.aclose()


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
