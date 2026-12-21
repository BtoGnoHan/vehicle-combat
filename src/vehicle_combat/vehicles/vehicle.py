"""A drivable Bullet raycast vehicle built from a VehicleSpec (JSON data)."""

import math

from panda3d.bullet import BulletBoxShape, BulletRigidBodyNode, BulletVehicle, ZUp
from panda3d.core import NodePath, Point3, TransformState, Vec3, Vec4

from vehicle_combat.core.geometry import make_box
from vehicle_combat.core.physics import PhysicsWorld
from vehicle_combat.data.vehicle_spec import VehicleSpec
from vehicle_combat.vehicles.drive import approach, compute_drive, update_steering
from vehicle_combat.vehicles.recovery import heading_from_forward

NodePathList = list[NodePath]

GRAVITY_ABS = 9.81
RECOVER_LIFT = 1.5  # metres to lift the car when flipping it upright
FRONT_WHEELS = (0, 1)
REAR_WHEELS = (2, 3)


class Vehicle:
    def __init__(
        self,
        render: NodePath,
        physics: PhysicsWorld,
        spec: VehicleSpec,
        name: str = "player",
    ) -> None:
        self.physics = physics
        self.spec = spec
        self.steering_deg = 0.0
        self.jump_cooldown_left = 0.0

        chassis = spec.chassis
        half = Vec3(chassis.half_x, chassis.half_y, chassis.half_z)

        # --- chassis rigid body ---
        self.body = BulletRigidBodyNode(name)
        self.body.add_shape(
            BulletBoxShape(half), TransformState.make_pos(Point3(0.0, 0.0, chassis.offset_z))
        )
        self.body.set_mass(chassis.mass)
        self.body.set_linear_damping(chassis.linear_damping)
        self.body.set_angular_damping(chassis.angular_damping)
        self.body.set_deactivation_enabled(False)
        self.chassis_np = render.attach_new_node(self.body)
        physics.world.attach(self.body)

        # --- visuals ---
        body_visual = make_box(
            f"{name}_body", half.x * 2.0, half.y * 2.0, half.z * 2.0, Vec4(*spec.color)
        )
        body_visual.reparent_to(self.chassis_np)
        body_visual.set_z(chassis.offset_z)

        self.turret = make_box(f"{name}_turret", 1.2, 1.2, 0.5, Vec4(0.35, 0.35, 0.38, 1.0))
        self.turret.reparent_to(self.chassis_np)
        self.turret.set_z(chassis.offset_z + half.z + 0.25)

        barrel = make_box(f"{name}_barrel", 0.2, 1.6, 0.2, Vec4(0.15, 0.15, 0.15, 1.0))
        barrel.reparent_to(self.turret)
        barrel.set_y(0.9)

        # --- raycast vehicle + wheels ---
        self.vehicle = BulletVehicle(physics.world, self.body)
        self.vehicle.set_coordinate_system(ZUp)
        physics.world.attach(self.vehicle)

        w = spec.wheels
        layout = (
            (-w.half_track, w.front_y, True),
            (w.half_track, w.front_y, True),
            (-w.half_track, w.rear_y, False),
            (w.half_track, w.rear_y, False),
        )
        max_suspension_force = chassis.mass * GRAVITY_ABS * 4.0

        self.wheel_nps: NodePathList = []
        for index, (x, y, is_front) in enumerate(layout):
            wheel_np = make_box(
                f"{name}_wheel_{index}",
                w.width,
                w.radius * 2.0,
                w.radius * 2.0,
                Vec4(0.10, 0.10, 0.10, 1.0),
            )
            wheel_np.reparent_to(render)  # Bullet sets its world transform every frame
            self.wheel_nps.append(wheel_np)

            wheel = self.vehicle.create_wheel()
            wheel.set_node(wheel_np.node())
            wheel.set_chassis_connection_point_cs(Point3(x, y, w.connection_z))
            wheel.set_front_wheel(is_front)
            wheel.set_wheel_direction_cs(Vec3(0.0, 0.0, -1.0))
            wheel.set_wheel_axle_cs(Vec3(1.0, 0.0, 0.0))
            wheel.set_wheel_radius(w.radius)
            wheel.set_max_suspension_travel_cm(w.suspension_travel_cm)
            wheel.set_max_suspension_force(max_suspension_force)
            wheel.set_suspension_stiffness(w.suspension_stiffness)
            wheel.set_wheels_damping_relaxation(w.damping_relaxation)
            wheel.set_wheels_damping_compression(w.damping_compression)
            wheel.set_friction_slip(w.friction_slip)
            wheel.set_roll_influence(w.roll_influence)

    # ---------- state queries ----------

    def speed_kmh(self) -> float:
        """Forward speed in km/h (negative when reversing)."""
        return self.vehicle.get_current_speed_km_hour()

    def is_grounded(self) -> bool:
        """True if at least one wheel touches something."""
        for index in range(self.vehicle.get_num_wheels()):
            if self.vehicle.get_wheel(index).get_raycast_info().is_in_contact():
                return True
        return False

    def up_z(self) -> float:
        """Z part of the car's roof direction: 1 = upright, 0 = on its side, -1 = on its roof."""
        return self.chassis_np.get_quat().get_up().z

    def jump_ready(self) -> bool:
        return self.jump_cooldown_left <= 0.0 and self.is_grounded()

    # ---------- actions ----------

    def try_jump(self) -> bool:
        if not self.jump_ready():
            return False
        impulse = self.spec.chassis.mass * self.spec.abilities.jump_speed
        self.body.apply_central_impulse(Vec3(0.0, 0.0, impulse))
        self.jump_cooldown_left = self.spec.abilities.jump_cooldown
        return True

    def update(self, dt: float, throttle: float, steer: float, handbrake: bool) -> None:
        """Apply driver input. Call this BEFORE stepping physics."""
        if self.jump_cooldown_left > 0.0:
            self.jump_cooldown_left = max(0.0, self.jump_cooldown_left - dt)

        self.steering_deg = update_steering(self.steering_deg, steer, dt, self.spec.drive)
        for index in FRONT_WHEELS:
            self.vehicle.set_steering_value(self.steering_deg, index)

        command = compute_drive(throttle, handbrake, self.speed_kmh(), self.spec.drive)
        for index in REAR_WHEELS:
            self.vehicle.apply_engine_force(command.engine_force, index)
        for index in range(self.vehicle.get_num_wheels()):
            extra = command.handbrake_force if index in REAR_WHEELS else 0.0
            self.vehicle.set_brake(command.brake_force + extra, index)

        if not self.is_grounded():
            self._air_control(dt, steer)

    def _air_control(self, dt: float, steer: float) -> None:
        """While airborne, A/D gently spin the car left/right (yaw)."""
        rate = math.radians(self.spec.abilities.air_turn_rate_deg)
        angular = self.body.get_angular_velocity()
        angular.z = approach(angular.z, steer * rate, rate * 4.0 * dt)
        self.body.set_angular_velocity(angular)

    def reset(self, position: Point3, heading_deg: float) -> None:
        """Teleport the car upright and stop all motion."""
        self.chassis_np.set_pos_hpr(position, Vec3(heading_deg, 0.0, 0.0))
        self.body.set_linear_velocity(Vec3(0.0, 0.0, 0.0))
        self.body.set_angular_velocity(Vec3(0.0, 0.0, 0.0))
        self.vehicle.reset_suspension()
        self.steering_deg = 0.0

    def recover(self) -> None:
        """Flip upright where the car is now, keeping the direction it was facing."""
        pos = self.chassis_np.get_pos()
        forward = self.chassis_np.get_quat().get_forward()
        heading = heading_from_forward(forward.x, forward.y, self.chassis_np.get_h())
        self.reset(Point3(pos.x, pos.y, pos.z + RECOVER_LIFT), heading)

    def destroy(self) -> None:
        """Remove everything from the physics world and the scene graph."""
        self.physics.world.remove(self.vehicle)
        self.physics.world.remove(self.body)
        for wheel_np in self.wheel_nps:
            wheel_np.remove_node()
        self.wheel_nps.clear()
        self.chassis_np.remove_node()
