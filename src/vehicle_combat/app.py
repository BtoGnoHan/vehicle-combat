"""Phase 2: Bullet physics test arena with a drivable vehicle."""

from direct.gui.OnscreenText import OnscreenText
from direct.showbase.ShowBase import ShowBase
from direct.task import Task
from panda3d.core import (
    AmbientLight,
    ClockObject,
    DirectionalLight,
    ModifierButtons,
    Point3,
    PythonTask,
    TextNode,
    Vec4,
    load_prc_file_data,
)

from vehicle_combat.arena.test_arena import build_test_arena
from vehicle_combat.core.follow_camera import FollowCamera
from vehicle_combat.core.input_map import InputState
from vehicle_combat.core.physics import PhysicsWorld
from vehicle_combat.vehicles.vehicle import Vehicle

TURRET_SPIN_SPEED = 120.0  # degrees per second
MAX_FRAME_DT = 0.1  # avoid huge jumps if a frame stalls
SPAWN_POSITION = Point3(0.0, 0.0, 1.5)
SPAWN_HEADING = 0.0

HELP_LINES = (
    "W: accelerate   S: brake/reverse   A/D: steer   Space: handbrake",
    "Arrows: orbit/zoom camera   R: reset car   T: spin turret",
    "F2: physics debug   P: print scene graph   F1: help   Esc: quit",
)


def configure_engine() -> None:
    """Engine settings must be set before ShowBase opens the window."""
    load_prc_file_data("", "window-title Vehicle Combat")
    load_prc_file_data("", "win-size 1280 720")
    load_prc_file_data("", "show-frame-rate-meter true")
    load_prc_file_data("", "sync-video true")


class VehicleCombatApp(ShowBase):
    def __init__(self) -> None:
        super().__init__()
        self.disableMouse()
        self.setBackgroundColor(0.45, 0.62, 0.80, 1.0)

        # Without this, holding Shift turns "w" into "shift-w" and the key stops working.
        self.mouseWatcherNode.set_modifier_buttons(ModifierButtons())
        self.buttonThrowers[0].node().set_modifier_buttons(ModifierButtons())

        self.input = InputState()
        self.turret_spinning = False

        self.physics = PhysicsWorld()
        self.physics.enable_debug(self.render)

        self._build_lights()
        self.arena = build_test_arena(self.render, self.physics)

        self.player = Vehicle(self.render, self.physics, "player")
        self.player.reset(SPAWN_POSITION, SPAWN_HEADING)

        self.follow_camera = FollowCamera(self.camera, self.player.chassis_np)
        self._build_hud()
        self._bind_events()

        self.taskMgr.add(self._update, "update")

    # ---------- scene building ----------

    def _build_lights(self) -> None:
        ambient = AmbientLight("ambient")
        ambient.set_color(Vec4(0.35, 0.35, 0.40, 1.0))
        self.render.set_light(self.render.attach_new_node(ambient))

        sun = DirectionalLight("sun")
        sun.set_color(Vec4(0.90, 0.85, 0.75, 1.0))
        sun_np = self.render.attach_new_node(sun)
        sun_np.set_hpr(45.0, -60.0, 0.0)
        self.render.set_light(sun_np)

    def _build_hud(self) -> None:
        self.help_text = OnscreenText(
            text="\n".join(HELP_LINES),
            parent=self.a2dTopLeft,
            pos=(0.05, -0.08),
            scale=0.05,
            align=TextNode.A_left,
            fg=(1.0, 1.0, 1.0, 1.0),
            shadow=(0.0, 0.0, 0.0, 0.8),
            mayChange=True,
        )
        self.info_text = OnscreenText(
            text="",
            parent=self.a2dBottomLeft,
            pos=(0.05, 0.06),
            scale=0.05,
            align=TextNode.A_left,
            fg=(1.0, 1.0, 1.0, 1.0),
            shadow=(0.0, 0.0, 0.0, 0.8),
            mayChange=True,
        )

    # ---------- events ----------

    def _bind_events(self) -> None:
        for key in self.input.keys():
            self.accept(key, self.input.press, [key])
            self.accept(f"{key}-up", self.input.release, [key])

        self.accept("t", self._toggle_turret)
        self.accept("r", self._request_reset)
        self.accept("f2", self.physics.toggle_debug)
        self.accept("p", self._print_scene_graph)
        self.accept("f1", self._toggle_help)
        self.accept("escape", self.userExit)

        self.accept("player-reset-requested", self._reset_player)

    def _toggle_turret(self) -> None:
        self.turret_spinning = not self.turret_spinning

    def _request_reset(self) -> None:
        self.messenger.send("player-reset-requested")

    def _reset_player(self) -> None:
        self.player.reset(SPAWN_POSITION, SPAWN_HEADING)
        self.player.turret.set_h(0.0)
        self.follow_camera.reset_orbit()

    def _print_scene_graph(self) -> None:
        print("\n----- render scene graph -----")
        self.render.ls()

    def _toggle_help(self) -> None:
        if self.help_text.is_hidden():
            self.help_text.show()
        else:
            self.help_text.hide()

    # ---------- per-frame task ----------

    def _update(self, task: PythonTask) -> int:
        dt = min(ClockObject.get_global_clock().get_dt(), MAX_FRAME_DT)

        # 1) input -> forces
        throttle = self.input.axis("forward", "backward")
        steer = self.input.axis("turn_left", "turn_right")
        handbrake = self.input.is_down("handbrake")
        self.player.update(dt, throttle, steer, handbrake)

        # 2) physics
        self.physics.step(dt)

        # 3) visuals that are not physics-driven
        if self.turret_spinning:
            self.player.turret.set_h(self.player.turret.get_h() + TURRET_SPIN_SPEED * dt)

        # 4) camera (after physics, so it follows the new car position)
        orbit = self.input.axis("cam_orbit_left", "cam_orbit_right")
        zoom = self.input.axis("cam_zoom_out", "cam_zoom_in")
        self.follow_camera.update(dt, orbit, zoom)

        pos = self.player.chassis_np.get_pos()
        self.info_text.setText(
            f"speed={self.player.speed_kmh():6.1f} km/h   "
            f"steer={self.player.steering_deg:5.1f}   "
            f"x={pos.x:6.1f}  y={pos.y:6.1f}  z={pos.z:5.2f}"
        )
        return Task.cont


def main() -> None:
    configure_engine()
    app = VehicleCombatApp()
    app.run()
