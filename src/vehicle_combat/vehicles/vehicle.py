"""A drivable Bullet raycast vehicle with placeholder box visuals."""

from panda3d.bullet import BulletBoxShape, BulletRigidBodyNode, BulletVehicle, ZUp
from panda3d.core import NodePath, Point3, TransformState, Vec3, Vec4

from vehicle_combat.core.geometry import make_box
from vehicle_combat.core.physics import PhysicsWorld
from vehicle_combat.vehicles.drive import DriveSettings, compute_drive, update_steering

NodePathList = list[NodePath]

CHASSIS_HALF = Vec3(1.0, 2.0, 0.4)  # half width, half length, half height
CHASSIS_OFFSET_Z = 0.6  # collision box sits above the body origin
CHASSIS_MASS = 800.0
WHEEL_RADIUS = 0.45
WHEEL_WIDTH = 0.4

# (x, y, z, is_front) relative to the chassis origin. +Y is the front of the car.
WHEEL_LAYOUT = (
    (-1.1, 1.4, 0.4, True),
    (1.1, 1.4, 0.4, True),
    (-1.1, -1.4, 0.4, False),
    (1.1, -1.4, 0.4, False),
)
FRONT_WHEELS = (0, 1)
REAR_WHEELS = (2, 3)


class Vehicle:
    def __init__(
        self,
        render: NodePath,
        physics: PhysicsWorld,
        name: str = "player",
        settings: DriveSettings | None = None,
    ) -> None:
        self.physics = physics
        self.settings = settings if settings is not None else DriveSettings()
        self.steering_deg = 0.0

        # --- chassis rigid body ---
        self.body = BulletRigidBodyNode(name)
        self.body.add_shape(
            BulletBoxShape(CHASSIS_HALF),
            TransformState.make_pos(Point3(0.0, 0.0, CHASSIS_OFFSET_Z)),
        )
        self.body.set_mass(CHASSIS_MASS)
        self.body.set_deactivation_enabled(False)  # never "sleep" the player car
        self.chassis_np = render.attach_new_node(self.body)
        physics.world.attach(self.body)

        # --- visuals (children of the chassis, so they move with it) ---
        body_visual = make_box(
            f"{name}_body",
            CHASSIS_HALF.x * 2.0,
            CHASSIS_HALF.y * 2.0,
            CHASSIS_HALF.z * 2.0,
            Vec4(0.80, 0.45, 0.15, 1.0),
        )
        body_visual.reparent_to(self.chassis_np)
        body_visual.set_z(CHASSIS_OFFSET_Z)

        self.turret = make_box(f"{name}_turret", 1.2, 1.2, 0.5, Vec4(0.35, 0.35, 0.38, 1.0))
        self.turret.reparent_to(self.chassis_np)
        self.turret.set_z(CHASSIS_OFFSET_Z + CHASSIS_HALF.z + 0.25)

        barrel = make_box(f"{name}_barrel", 0.2, 1.6, 0.2, Vec4(0.15, 0.15, 0.15, 1.0))
        barrel.reparent_to(self.turret)
        barrel.set_y(0.9)

        # --- raycast vehicle + wheels ---
        self.vehicle = BulletVehicle(physics.world, self.body)
        self.vehicle.set_coordinate_system(ZUp)
        physics.world.attach(self.vehicle)

        self.wheel_nps: NodePathList = []
        for index, (x, y, z, is_front) in enumerate(WHEEL_LAYOUT):
            wheel_np = make_box(
                f"{name}_wheel_{index}",
                WHEEL_WIDTH,
                WHEEL_RADIUS * 2.0,
                WHEEL_RADIUS * 2.0,
                Vec4(0.10, 0.10, 0.10, 1.0),
            )
            # Wheels are parented to render: Bullet sets their world position every frame.
            wheel_np.reparent_to(render)
            self.wheel_nps.append(wheel_np)

            wheel = self.vehicle.create_wheel()
            wheel.set_node(wheel_np.node())
            wheel.set_chassis_connection_point_cs(Point3(x, y, z))
            wheel.set_front_wheel(is_front)
            wheel.set_wheel_direction_cs(Vec3(0.0, 0.0, -1.0))  # suspension points down
            wheel.set_wheel_axle_cs(Vec3(1.0, 0.0, 0.0))  # wheels spin around X
            wheel.set_wheel_radius(WHEEL_RADIUS)
            wheel.set_max_suspension_travel_cm(40.0)
            wheel.set_suspension_stiffness(40.0)
            wheel.set_wheels_damping_relaxation(2.3)
            wheel.set_wheels_damping_compression(4.4)
            wheel.set_friction_slip(10.0)  # grip: higher = less sliding
            wheel.set_roll_influence(0.1)  # lower = harder to roll over

    def speed_kmh(self) -> float:
        """Forward speed in km/h (negative when reversing)."""
        return self.vehicle.get_current_speed_km_hour()

    def update(self, dt: float, throttle: float, steer: float, handbrake: bool) -> None:
        """Apply driver input. Call this BEFORE stepping physics."""
        self.steering_deg = update_steering(self.steering_deg, steer, dt, self.settings)
        for index in FRONT_WHEELS:
            self.vehicle.set_steering_value(self.steering_deg, index)

        command = compute_drive(throttle, handbrake, self.speed_kmh(), self.settings)
        for index in REAR_WHEELS:
            self.vehicle.apply_engine_force(command.engine_force, index)
        for index in range(len(WHEEL_LAYOUT)):
            extra = command.handbrake_force if index in REAR_WHEELS else 0.0
            self.vehicle.set_brake(command.brake_force + extra, index)

    def reset(self, position: Point3, heading_deg: float) -> None:
        """Teleport the car upright and stop all motion."""
        self.chassis_np.set_pos_hpr(position, Vec3(heading_deg, 0.0, 0.0))
        self.body.set_linear_velocity(Vec3(0.0, 0.0, 0.0))
        self.body.set_angular_velocity(Vec3(0.0, 0.0, 0.0))
        self.vehicle.reset_suspension()
        self.steering_deg = 0.0

    def destroy(self) -> None:
        """Remove everything from the physics world and the scene graph."""
        self.physics.world.remove(self.vehicle)
        self.physics.world.remove(self.body)
        for wheel_np in self.wheel_nps:
            wheel_np.remove_node()
        self.wheel_nps.clear()
        self.chassis_np.remove_node()
