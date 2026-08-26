from digitwin.db.models.sensor import SensorType
from digitwin.services.health_score import compute_health_and_risk


def test_nominal_readings_score_full_health():
    health, risk = compute_health_and_risk(
        {
            SensorType.battery: [80.0, 79.0, 78.0],
            SensorType.motor_current: [3.0, 3.1, 3.0],
            SensorType.temperature: [40.0, 41.0, 40.0],
        }
    )
    assert health == 100.0
    assert risk < 5.0  # tiny sensor noise still contributes a small volatility penalty


def test_low_battery_degrades_health():
    health, _ = compute_health_and_risk({SensorType.battery: [10.0]})
    assert 0.0 <= health < 50.0


def test_battery_at_or_below_danger_scores_zero():
    health, _ = compute_health_and_risk({SensorType.battery: [5.0]})
    assert health == 0.0


def test_high_temperature_degrades_health():
    health, _ = compute_health_and_risk({SensorType.temperature: [90.0]})
    assert health == 0.0


def test_no_readings_defaults_to_full_health_no_risk():
    health, risk = compute_health_and_risk({})
    assert health == 100.0
    assert risk == 0.0


def test_volatile_readings_increase_risk_relative_to_stable():
    stable_health, stable_risk = compute_health_and_risk({SensorType.motor_current: [8.0, 8.0, 8.0, 8.0]})
    volatile_health, volatile_risk = compute_health_and_risk({SensorType.motor_current: [3.0, 9.0, 4.0, 10.0]})
    assert volatile_risk > stable_risk
