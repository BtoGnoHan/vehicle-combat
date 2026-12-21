"""Third-person chase camera that eases toward a spot behind the target."""

import math

from panda3d.core import NodePath, Point3

Vec3Tuple = tuple[float, float, float]


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def orbit_offset(heading_deg: float, pitch_deg: float, distance: float) -> Vec3Tuple:
    """Camera offset from the target: behind it (relative to heading) and raised by pitch.

    In Panda3D, heading 0 faces +Y, and positive heading turns left (counter-clockwise).
    The forward direction is (-sin h, cos h), so "behind" is (sin h, -cos h).
    """
    heading = math.radians(heading_deg)
    pitch = math.radians(pitch_deg)
    horizontal = distance * math.cos(pitch)
    return (
        math.sin(heading) * horizontal,
        -math.cos(heading) * horizontal,
        distance * math.sin(pitch),
    )


def smoothing_factor(dt: float, stiffness: float) -> float:
    """Fraction (0..1) of the remaining distance to move this frame. FPS-independent."""
    if stiffness <= 0.0:
        return 1.0
    return 1.0 - math.exp(-stiffness * dt)


class FollowCamera:
    MIN_DISTANCE = 6.0
    MAX_DISTANCE = 40.0
    ORBIT_SPEED_DEG = 90.0  # degrees per second
    ZOOM_SPEED = 15.0  # units per second
    LOOK_HEIGHT = 1.0  # look slightly above the target's origin

    def __init__(
        self,
        camera: NodePath,
        target: NodePath,
        distance: float = 14.0,
        pitch_deg: float = 25.0,
        stiffness: float = 6.0,
    ) -> None:
        self.camera = camera
        self.target = target
        self.distance = distance
        self.pitch_deg = pitch_deg
        self.stiffness = stiffness
        self.orbit_deg = 0.0
        self._initialized = False

    def update(self, dt: float, orbit_input: float, zoom_input: float) -> None:
        self.orbit_deg += orbit_input * self.ORBIT_SPEED_DEG * dt
        self.distance = clamp(
            self.distance + zoom_input * self.ZOOM_SPEED * dt,
            self.MIN_DISTANCE,
            self.MAX_DISTANCE,
        )
        heading = self.target.get_h() + self.orbit_deg
        offset_x, offset_y, offset_z = orbit_offset(heading, self.pitch_deg, self.distance)
        target_pos = self.target.get_pos()
        desired = Point3(target_pos.x + offset_x, target_pos.y + offset_y, target_pos.z + offset_z)

        if self._initialized:
            current = self.camera.get_pos()
            factor = smoothing_factor(dt, self.stiffness)
            desired = current + (desired - current) * factor
        self._initialized = True

        self.camera.set_pos(desired)
        self.camera.look_at(Point3(target_pos.x, target_pos.y, target_pos.z + self.LOOK_HEIGHT))

    def reset_orbit(self) -> None:
        """Re-centre behind the target and snap there on the next update."""
        self.orbit_deg = 0.0
        self._initialized = False
