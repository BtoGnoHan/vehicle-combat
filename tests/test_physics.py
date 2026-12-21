import pytest
from panda3d.bullet import BulletBoxShape, BulletPlaneShape, BulletRigidBodyNode
from panda3d.core import NodePath, Point3, Vec3

from vehicle_combat.core.physics import PhysicsWorld
from vehicle_combat.vehicles.vehicle import Vehicle

STEP = 1.0 / 60.0


def _add_ground(physics: PhysicsWorld, root: NodePath) -> None:
    ground = BulletRigidBodyNode("ground")
    ground.add_shape(BulletPlaneShape(Vec3(0.0, 0.0, 1.0), 0.0))
    root.attach_new_node(ground)
    physics.world.attach(ground)


def test_crate_lands_on_ground() -> None:
    physics = PhysicsWorld()
    root = NodePath("root")
    _add_ground(physics, root)

    crate = BulletRigidBodyNode("crate")
    crate.add_shape(BulletBoxShape(Vec3(0.5, 0.5, 0.5)))
    crate.set_mass(10.0)
    crate_np = root.attach_new_node(crate)
    crate_np.set_z(3.0)
    physics.world.attach(crate)

    for _ in range(180):  # 3 seconds
        physics.step(STEP)

    assert crate_np.get_z() == pytest.approx(0.5, abs=0.05)


def test_vehicle_settles_and_drives_forward() -> None:
    physics = PhysicsWorld()
    root = NodePath("root")
    _add_ground(physics, root)

    car = Vehicle(root, physics, "test_car")
    car.reset(Point3(0.0, 0.0, 1.5), 0.0)

    for _ in range(120):  # settle for 2 seconds
        car.update(STEP, 0.0, 0.0, False)
        physics.step(STEP)
    settled_z = car.chassis_np.get_z()
    assert 0.0 < settled_z < 1.2

    for _ in range(120):  # full throttle for 2 seconds
        car.update(STEP, 1.0, 0.0, False)
        physics.step(STEP)

    assert car.chassis_np.get_y() > 1.0
    assert car.speed_kmh() > 1.0
    car.destroy()
