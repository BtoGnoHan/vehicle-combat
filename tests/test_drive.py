import pytest

from vehicle_combat.vehicles.drive import (
    DriveSettings,
    approach,
    compute_drive,
    update_steering,
)

SETTINGS = DriveSettings()


def test_approach_does_not_overshoot() -> None:
    assert approach(0.0, 10.0, 3.0) == 3.0
    assert approach(9.0, 10.0, 3.0) == 10.0
    assert approach(5.0, -10.0, 3.0) == 2.0


def test_steering_turns_and_clamps() -> None:
    steer = 0.0
    for _ in range(100):
        steer = update_steering(steer, 1.0, 0.1, SETTINGS)
    assert steer == pytest.approx(SETTINGS.max_steer_deg)


def test_steering_returns_to_center() -> None:
    steer = update_steering(20.0, 0.0, 1.0, SETTINGS)
    assert steer == 0.0


def test_forward_throttle_gives_engine_force() -> None:
    command = compute_drive(1.0, False, 10.0, SETTINGS)
    assert command.engine_force == SETTINGS.engine_force
    assert command.brake_force == 0.0


def test_back_while_moving_forward_brakes() -> None:
    command = compute_drive(-1.0, False, 30.0, SETTINGS)
    assert command.engine_force == 0.0
    assert command.brake_force == SETTINGS.brake_force


def test_back_when_stopped_reverses() -> None:
    command = compute_drive(-1.0, False, 0.0, SETTINGS)
    assert command.engine_force == -SETTINGS.reverse_force


def test_handbrake() -> None:
    command = compute_drive(1.0, True, 30.0, SETTINGS)
    assert command.engine_force == 0.0
    assert command.handbrake_force == SETTINGS.handbrake_force


def test_coasting_uses_light_brake() -> None:
    command = compute_drive(0.0, False, 30.0, SETTINGS)
    assert command.engine_force == 0.0
    assert command.brake_force == SETTINGS.coast_brake_force
