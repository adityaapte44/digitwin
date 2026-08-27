"""Per-tick state update for one robot. Every sensor value is derived from
a coherent underlying state (position, velocity, whether docked, active
anomaly) rather than pure random() calls, so telemetry looks physically
plausible: battery drains while moving and recharges while docked, motor
current tracks velocity, temperature tracks motor current with thermal lag.
"""
import math
import random

from simulator.world import DOCK_POINT, RobotSim

BASE_SPEED = 1.6  # m/s
WAYPOINT_TOLERANCE = 0.6
DOCK_PAUSE_S = 8.0

BASE_MOTOR_CURRENT = 1.4  # amps at idle
MOTOR_CURRENT_PER_MS = 3.2  # amps per m/s of velocity

AMBIENT_TEMP = 28.0
THERMAL_GAIN = 3.0  # deg C per amp above baseline, at equilibrium
THERMAL_TIME_CONSTANT = 0.06  # fraction of the gap closed per tick

# Anomaly magnitudes. Each must reliably clear the corresponding danger
# threshold in digitwin/services/health_score.py's BANDS (battery<=8%,
# motor_current>=15A, temperature>=85C) within even the shortest anomaly
# duration (~20s, see anomaly_injector.MIN_DURATION_S), regardless of
# whatever the robot happens to be doing (idle/moving/docked) when the
# anomaly starts — see physics.step()'s comments for why these are
# overrides rather than additive offsets.
ANOMALY_MOTOR_CURRENT = 19.0  # amps; clears the 15A danger band with margin
ANOMALY_TEMPERATURE_EQUILIBRIUM = 96.0  # celsius; ~92% converged (~90C) by 20s clears the 85C band
ANOMALY_BATTERY_DRAIN = 6.0  # percent/tick; crosses the 8% band from 100% in ~8s


def _distance(ax: float, ay: float, bx: float, by: float) -> float:
    return math.hypot(bx - ax, by - ay)


def step(robot: RobotSim, dt: float) -> None:
    anomaly_kind = robot.anomaly["kind"] if robot.anomaly else None

    target_x, target_y = robot.waypoints()[robot.waypoint_idx % len(robot.waypoints())]
    at_dock = robot.behavior == "dock_cycle" and (target_x, target_y) == DOCK_POINT

    if robot.docked:
        robot.idle_timer -= dt
        robot.velocity = 0.0
        if robot.idle_timer <= 0:
            robot.docked = False
            robot.waypoint_idx += 1
    else:
        dist = _distance(robot.x, robot.y, target_x, target_y)
        if dist < WAYPOINT_TOLERANCE:
            if at_dock:
                robot.docked = True
                robot.idle_timer = DOCK_PAUSE_S
            else:
                robot.waypoint_idx += 1
            robot.velocity = 0.0
        else:
            speed = BASE_SPEED * (0.4 if anomaly_kind == "motor_spike" else 1.0)
            step_dist = min(dist, speed * dt)
            robot.yaw = math.atan2(target_y - robot.y, target_x - robot.x)
            robot.x += math.cos(robot.yaw) * step_dist
            robot.y += math.sin(robot.yaw) * step_dist
            robot.velocity = speed

    # --- motor current: tracks velocity, spikes under a motor_spike anomaly ---
    # ANOMALY_MOTOR_CURRENT is an override, not an addition on top of the
    # velocity-based value: this must reliably clear health_score.py's
    # BANDS danger threshold (15A) regardless of whether the robot happens
    # to be moving or idle when the anomaly fires — an earlier version
    # added a flat +9A to the base ~1.4-6.5A, which topped out at ~12.5A
    # and *never* crossed 15A, silently making this anomaly kind
    # undetectable no matter how long it ran (caught by actually running
    # the demo end-to-end, not by inspecting the formula).
    if anomaly_kind == "motor_spike":
        robot.motor_current = ANOMALY_MOTOR_CURRENT + random.uniform(-0.5, 0.5)
    else:
        robot.motor_current = max(
            0.0, BASE_MOTOR_CURRENT + MOTOR_CURRENT_PER_MS * robot.velocity + random.uniform(-0.15, 0.15)
        )

    # --- temperature: thermally lags motor current, spikes under temperature_runaway ---
    # Same reasoning as motor_current above: override the equilibrium
    # outright rather than adding a fixed offset to a variable base, so
    # the danger threshold (85C) is reached regardless of concurrent
    # motor_current.
    if anomaly_kind == "temperature_runaway":
        equilibrium = ANOMALY_TEMPERATURE_EQUILIBRIUM
    else:
        equilibrium = AMBIENT_TEMP + THERMAL_GAIN * robot.motor_current
    robot.temperature += (equilibrium - robot.temperature) * THERMAL_TIME_CONSTANT + random.uniform(-0.2, 0.2)

    # --- battery: drains while moving/idle, recharges fast while docked ---
    if anomaly_kind == "battery_sag":
        # Override, not additive, and applies even while nominally docked —
        # a discharge fault doesn't pause for a charging cycle. Large
        # enough to clear the danger threshold (8%) from a full charge
        # well within even the shortest anomaly duration (~20s).
        robot.battery_pct = max(0.0, robot.battery_pct - ANOMALY_BATTERY_DRAIN)
    elif robot.docked:
        robot.battery_pct = min(100.0, robot.battery_pct + 1.2)
    else:
        drain = 0.03 + 0.02 * robot.velocity
        robot.battery_pct = max(0.0, robot.battery_pct - drain)
