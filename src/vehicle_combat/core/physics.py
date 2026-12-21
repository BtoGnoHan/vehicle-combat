"""Thin wrapper around BulletWorld with a fixed physics timestep and a debug view."""

from panda3d.bullet import BulletDebugNode, BulletWorld
from panda3d.core import NodePath, Vec3

GRAVITY = -9.81
FIXED_STEP = 1.0 / 60.0
MAX_SUBSTEPS = 5


class PhysicsWorld:
    def __init__(self) -> None:
        self.world = BulletWorld()
        self.world.set_gravity(Vec3(0.0, 0.0, GRAVITY))
        self.debug_np: NodePath | None = None

    def step(self, dt: float) -> None:
        """Advance physics. Bullet runs fixed 1/60 s substeps internally."""
        self.world.do_physics(dt, MAX_SUBSTEPS, FIXED_STEP)

    def enable_debug(self, parent: NodePath) -> None:
        """Create a wireframe view of all collision shapes (hidden by default)."""
        debug_node = BulletDebugNode("physics_debug")
        debug_node.show_wireframe(True)
        debug_node.show_constraints(True)
        debug_node.show_bounding_boxes(False)
        debug_node.show_normals(False)
        self.debug_np = parent.attach_new_node(debug_node)
        self.debug_np.set_light_off()
        self.debug_np.hide()
        self.world.set_debug_node(debug_node)

    def toggle_debug(self) -> None:
        if self.debug_np is None:
            return
        if self.debug_np.is_hidden():
            self.debug_np.show()
        else:
            self.debug_np.hide()
