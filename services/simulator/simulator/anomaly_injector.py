"""Periodically injects a bounded-duration fault into a random robot so the
backend's sweep_anomalies Celery task (and the AI insight layer behind it)
has real, non-trivial signal to react to. Every ~2-4 minutes, one robot
without an active anomaly gets one of four fault kinds for ~20-40s, then it
clears on its own — physics.py is what actually turns each kind into a
sensor-value deviation.
"""
import logging
import random

from simulator.world import RobotSim

logger = logging.getLogger(__name__)

ANOMALY_KINDS = ["battery_sag", "motor_spike", "temperature_runaway", "lidar_dropout"]
MIN_INTERVAL_S = 120.0
MAX_INTERVAL_S = 240.0
MIN_DURATION_S = 20.0
MAX_DURATION_S = 40.0


class AnomalyInjector:
    def __init__(self) -> None:
        self._next_injection_in = random.uniform(MIN_INTERVAL_S, MAX_INTERVAL_S)

    def tick(self, robots: list[RobotSim], dt: float) -> None:
        for robot in robots:
            if robot.anomaly is not None:
                robot.anomaly["remaining"] -= dt
                if robot.anomaly["remaining"] <= 0:
                    logger.info("Anomaly '%s' on %s resolved", robot.anomaly["kind"], robot.name)
                    robot.anomaly = None

        self._next_injection_in -= dt
        if self._next_injection_in > 0:
            return

        self._next_injection_in = random.uniform(MIN_INTERVAL_S, MAX_INTERVAL_S)
        candidates = [r for r in robots if r.anomaly is None]
        if not candidates:
            return

        robot = random.choice(candidates)
        kind = random.choice(ANOMALY_KINDS)
        duration = random.uniform(MIN_DURATION_S, MAX_DURATION_S)
        robot.anomaly = {"kind": kind, "remaining": duration}
        logger.info("Injecting anomaly '%s' on %s for %.0fs", kind, robot.name, duration)
