"""Phase 2 test arena: ground, walls, ramps, pillars, and pushable crates."""

from panda3d.bullet import BulletBoxShape, BulletPlaneShape, BulletRigidBodyNode
from panda3d.core import NodePath, Point3, Vec3, Vec4

from vehicle_combat.core.geometry import make_axes, make_box, make_grid
from vehicle_combat.core.physics import PhysicsWorld

ARENA_HALF = 60.0
WALL_COLOR = Vec4(0.45, 0.42, 0.38, 1.0)
RAMP_COLOR = Vec4(0.70, 0.60, 0.30, 1.0)
CRATE_COLOR = Vec4(0.60, 0.40, 0.20, 1.0)
PILLAR_COLORS = (
    Vec4(0.85, 0.30, 0.25, 1.0),
    Vec4(0.25, 0.65, 0.35, 1.0),
    Vec4(0.25, 0.45, 0.85, 1.0),
    Vec4(0.90, 0.75, 0.20, 1.0),
)


def add_box_body(
    parent: NodePath,
    physics: PhysicsWorld,
    name: str,
    half: Vec3,
    position: Point3,
    hpr: Vec3,
    mass: float,
    color: Vec4,
) -> NodePath:
    """Create a box with matching collision shape and visual. mass 0 = static."""
    body = BulletRigidBodyNode(name)
    body.add_shape(BulletBoxShape(half))
    body.set_mass(mass)
    body_np = parent.attach_new_node(body)
    body_np.set_pos_hpr(position, hpr)
    physics.world.attach(body)

    visual = make_box(f"{name}_visual", half.x * 2.0, half.y * 2.0, half.z * 2.0, color)
    visual.reparent_to(body_np)
    return body_np


def build_test_arena(render: NodePath, physics: PhysicsWorld) -> NodePath:
    root = render.attach_new_node("test_arena")
    flat = Vec3(0.0, 0.0, 0.0)

    # Ground: an infinite collision plane + a visible box.
    ground = BulletRigidBodyNode("ground")
    ground.add_shape(BulletPlaneShape(Vec3(0.0, 0.0, 1.0), 0.0))
    ground_np = root.attach_new_node(ground)
    physics.world.attach(ground)

    size = ARENA_HALF * 2.0 + 4.0
    ground_visual = make_box("ground_visual", size, size, 0.2, Vec4(0.55, 0.50, 0.40, 1.0))
    ground_visual.reparent_to(ground_np)
    ground_visual.set_z(-0.1)

    grid = make_grid("grid", 30, 2.0, Vec4(0.30, 0.27, 0.22, 1.0))
    grid.reparent_to(root)
    grid.set_z(0.01)
    make_axes("axes", 4.0).reparent_to(root)

    # Walls around the edge.
    edge = ARENA_HALF + 1.0
    walls = (
        ("wall_north", Vec3(ARENA_HALF, 1.0, 2.0), Point3(0.0, edge, 2.0)),
        ("wall_south", Vec3(ARENA_HALF, 1.0, 2.0), Point3(0.0, -edge, 2.0)),
        ("wall_east", Vec3(1.0, ARENA_HALF, 2.0), Point3(edge, 0.0, 2.0)),
        ("wall_west", Vec3(1.0, ARENA_HALF, 2.0), Point3(-edge, 0.0, 2.0)),
    )
    for name, half, position in walls:
        add_box_body(root, physics, name, half, position, flat, 0.0, WALL_COLOR)

    # Ramps (static boxes tilted with pitch).
    add_box_body(
        root,
        physics,
        "ramp_north",
        Vec3(3.0, 5.0, 0.5),
        Point3(0.0, 25.0, 0.8),
        Vec3(0.0, 15.0, 0.0),
        0.0,
        RAMP_COLOR,
    )
    add_box_body(
        root,
        physics,
        "ramp_west",
        Vec3(3.0, 5.0, 0.5),
        Point3(-25.0, 0.0, 0.8),
        Vec3(90.0, 12.0, 0.0),
        0.0,
        RAMP_COLOR,
    )

    # Pillars at the corners.
    pillar_positions = ((15.0, 15.0), (-15.0, 15.0), (-15.0, -15.0), (15.0, -15.0))
    for index, (x, y) in enumerate(pillar_positions):
        add_box_body(
            root,
            physics,
            f"pillar_{index}",
            Vec3(1.0, 1.0, 3.0),
            Point3(x, y, 3.0),
            flat,
            0.0,
            PILLAR_COLORS[index],
        )

    # Pushable crates (dynamic: mass > 0), stacked in a small pyramid.
    crate_positions = (
        (8.0, 10.0, 0.75),
        (9.6, 10.0, 0.75),
        (11.2, 10.0, 0.75),
        (8.8, 10.0, 2.25),
        (10.4, 10.0, 2.25),
        (9.6, 10.0, 3.75),
    )
    for index, (x, y, z) in enumerate(crate_positions):
        add_box_body(
            root,
            physics,
            f"crate_{index}",
            Vec3(0.75, 0.75, 0.75),
            Point3(x, y, z),
            flat,
            40.0,
            CRATE_COLOR,
        )

    return root
