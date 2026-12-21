import pytest
from panda3d.bullet import BulletBoxShape, BulletPlaneShape, BulletRigidBodyNode
from panda3d.core import NodePath, Point3, Vec3

from vehicle_combat.core.physics import PhysicsWorld
from vehicle_combat.data.vehicle_spec import load_vehicle_spec
from vehicle_combat.vehicles.vehicle import Vehicle

STEP = 1.0 / 60.0


def _world_with_ground() -> tuple[PhysicsWorld, NodePath]:
    # def _world_with_ground() -> WorldAndRoot:
    physics = PhysicsWorld()
    root = NodePath("root")
    ground = BulletRigidBodyNode("ground")
    ground.add_shape(BulletPlaneShape(Vec3(0.0, 0.0, 1.0), 0.0))
    root.attach_new_node(ground)
    physics.world.attach(ground)
    return physics, root


def _run(physics: PhysicsWorld, car: Vehicle, frames: int, throttle: float) -> None:
    for _ in range(frames):
        car.update(STEP, throttle, 0.0, False)
        physics.step(STEP)


def test_crate_lands_on_ground() -> None:
    physics, root = _world_with_ground()
    crate = BulletRigidBodyNode("crate")
    crate.add_shape(BulletBoxShape(Vec3(0.5, 0.5, 0.5)))
    crate.set_mass(10.0)
    crate_np = root.attach_new_node(crate)
    crate_np.set_z(3.0)
    physics.world.attach(crate)

    for _ in range(180):
        physics.step(STEP)

    assert crate_np.get_z() == pytest.approx(0.5, abs=0.05)


def test_vehicle_settles_and_drives_forward() -> None:
    physics, root = _world_with_ground()
    car = Vehicle(root, physics, load_vehicle_spec("sundown"), "test_car")
    car.reset(Point3(0.0, 0.0, 1.5), 0.0)

    _run(physics, car, 120, 0.0)
    assert 0.0 < car.chassis_np.get_z() < 1.2
    assert car.is_grounded()

    _run(physics, car, 120, 1.0)
    assert car.chassis_np.get_y() > 1.0
    assert car.speed_kmh() > 1.0
    car.destroy()


def test_jump_lifts_vehicle_and_has_cooldown() -> None:
    physics, root = _world_with_ground()
    car = Vehicle(root, physics, load_vehicle_spec("sundown"), "jumper")
    car.reset(Point3(0.0, 0.0, 1.5), 0.0)
    _run(physics, car, 120, 0.0)

    start_z = car.chassis_np.get_z()
    assert car.try_jump()
    assert not car.try_jump()  # cooldown blocks a second jump

    peak = start_z
    for _ in range(30):
        _run(physics, car, 1, 0.0)
        peak = max(peak, car.chassis_np.get_z())
    assert peak > start_z + 0.5
    car.destroy()
