"""Pure logic for detecting a tipped/stuck vehicle and choosing a recovery heading."""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class RecoverySettings:
    tipped_up_z: float = 0.3  # roof direction Z below this = on its side or roof
    stuck_speed_kmh: float = 3.0  # only auto-recover when (almost) not moving
    auto_recover_delay: float = 2.0  # seconds tipped before auto-recovery


def is_tipped(up_z: float, threshold: float) -> bool:
    return up_z < threshold


def heading_from_forward(forward_x: float, forward_y: float, fallback_deg: float) -> float:
    """Heading (degrees) of a forward vector on the ground plane.

    Panda3D: heading 0 faces +Y and forward = (-sin h, cos h), so h = atan2(-x, y).
    If the car points almost straight up or down, use the fallback heading.
    """
    if math.hypot(forward_x, forward_y) < 0.1:
        return fallback_deg
    return math.degrees(math.atan2(-forward_x, forward_y))


class RecoveryTracker:
    def __init__(self, settings: RecoverySettings | None = None) -> None:
        self.settings = settings if settings is not None else RecoverySettings()
        self.tipped_time = 0.0

    def update(self, dt: float, up_z: float, speed_kmh: float) -> bool:
        """Return True once when the vehicle has been tipped and stuck long enough."""
        stuck = abs(speed_kmh) < self.settings.stuck_speed_kmh
        if is_tipped(up_z, self.settings.tipped_up_z) and stuck:
            self.tipped_time += dt
        else:
            self.tipped_time = 0.0

        if self.tipped_time >= self.settings.auto_recover_delay:
            self.tipped_time = 0.0
            return True
        return False

    def reset(self) -> None:
        self.tipped_time = 0.0
