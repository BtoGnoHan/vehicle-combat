"""Phase 0 checks: engine version, add-ons, and Bullet physics work without a window."""

from importlib.metadata import version

from panda3d.bullet import BulletRigidBodyNode, BulletSphereShape, BulletWorld
from panda3d.core import NodePath, PandaSystem, Vec3


def test_panda3d_version() -> None:
    assert PandaSystem.get_version_string() == "1.10.16"


def test_addons_installed() -> None:
    import gltf  # noqa: F401
    import simplepbr  # noqa: F401

    assert version("panda3d-gltf")
    assert version("panda3d-simplepbr")


def test_bullet_ball_falls() -> None:
    world = BulletWorld()
    world.set_gravity(Vec3(0.0, 0.0, -9.81))

    body = BulletRigidBodyNode("ball")
    body.set_mass(1.0)
    body.add_shape(BulletSphereShape(0.5))

    ball = NodePath(body)
    ball.set_z(10.0)
    world.attach(body)

    for _ in range(60):  # simulate 1 second at 60 steps per second
        world.do_physics(1.0 / 60.0)

    assert ball.get_z() < 9.0
