"""Pure driving logic (no Panda3D), so it can be unit-tested without a window."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DriveSettings:
    engine_force: float = 2500.0  # forward push on each rear wheel
    reverse_force: float = 1200.0  # backward push on each rear wheel
    brake_force: float = 60.0  # normal brake on all wheels
    handbrake_force: float = 120.0  # extra brake on rear wheels only
    coast_brake_force: float = 6.0  # light drag when no pedal is pressed
    max_steer_deg: float = 32.0
    steer_speed_deg: float = 120.0  # how fast the wheels turn (degrees per second)
    steer_return_speed_deg: float = 180.0  # how fast they straighten again
    reverse_threshold_kmh: float = 2.0  # below this speed, "back" means reverse


@dataclass(frozen=True)
class DriveCommand:
    engine_force: float
    brake_force: float
    handbrake_force: float


def approach(current: float, target: float, max_delta: float) -> float:
    """Move current toward target by at most max_delta, without overshooting."""
    if current < target:
        return min(current + max_delta, target)
    return max(current - max_delta, target)


def update_steering(
    current_deg: float, steer_input: float, dt: float, settings: DriveSettings
) -> float:
    """steer_input: +1 = left, -1 = right, 0 = straighten."""
    if steer_input != 0.0:
        target = steer_input * settings.max_steer_deg
        rate = settings.steer_speed_deg
    else:
        target = 0.0
        rate = settings.steer_return_speed_deg
    return approach(current_deg, target, rate * dt)


def compute_drive(
    throttle: float, handbrake: bool, speed_kmh: float, settings: DriveSettings
) -> DriveCommand:
    """throttle: +1 = forward, -1 = back/brake, 0 = coast. Speed is negative when reversing."""
    if handbrake:
        return DriveCommand(0.0, 0.0, settings.handbrake_force)

    if throttle > 0.0:
        if speed_kmh < -settings.reverse_threshold_kmh:
            return DriveCommand(0.0, settings.brake_force, 0.0)  # rolling backward: brake first
        return DriveCommand(throttle * settings.engine_force, 0.0, 0.0)

    if throttle < 0.0:
        if speed_kmh > settings.reverse_threshold_kmh:
            return DriveCommand(0.0, settings.brake_force, 0.0)  # rolling forward: brake first
        return DriveCommand(throttle * settings.reverse_force, 0.0, 0.0)

    return DriveCommand(0.0, settings.coast_brake_force, 0.0)
