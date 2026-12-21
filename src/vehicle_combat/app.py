"""Phase 1 playground: scene graph, tasks, events, and a follow camera."""

from direct.gui.OnscreenText import OnscreenText
from direct.showbase.ShowBase import ShowBase
from direct.task import Task
from panda3d.core import (
    AmbientLight,
    ClockObject,
    DirectionalLight,
    ModifierButtons,
    NodePath,
    PythonTask,
    TextNode,
    Vec4,
    load_prc_file_data,
)

from vehicle_combat.core.follow_camera import FollowCamera
from vehicle_combat.core.geometry import make_axes, make_box, make_grid
from vehicle_combat.core.input_map import InputState

MOVE_SPEED = 8.0  # units per second
TURN_SPEED = 90.0  # degrees per second
TURRET_SPIN_SPEED = 120.0  # degrees per second
MAX_FRAME_DT = 0.1  # avoid huge jumps if a frame stalls

HELP_LINES = (
    "W/S: drive   A/D: turn   Arrows: orbit/zoom camera",
    "Space: toggle turret spin   R: reset   P: print scene graph",
    "F1: hide/show help   Esc: quit",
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
        self.disableMouse()  # turn off Panda3D's default mouse camera control
        self.setBackgroundColor(0.45, 0.62, 0.80, 1.0)

        # Without this, holding Shift turns "w" into "shift-w" and the key stops working.
        self.mouseWatcherNode.set_modifier_buttons(ModifierButtons())
        self.buttonThrowers[0].node().set_modifier_buttons(ModifierButtons())

        self.input = InputState()
        self.turret_spinning = False

        self._build_lights()
        self._build_world()
        self.player, self.turret = self._build_player()
        self.follow_camera = FollowCamera(self.camera, self.player)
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

    def _build_world(self) -> None:
        ground = make_box("ground", 120.0, 120.0, 0.2, Vec4(0.55, 0.50, 0.40, 1.0))
        ground.reparent_to(self.render)
        ground.set_z(-0.1)  # top surface sits exactly at z = 0

        grid = make_grid("grid", 30, 2.0, Vec4(0.30, 0.27, 0.22, 1.0))
        grid.reparent_to(self.render)
        grid.set_z(0.01)  # slightly above the ground to avoid flickering

        make_axes("axes", 4.0).reparent_to(self.render)

        pillar_colors = (
            Vec4(0.85, 0.30, 0.25, 1.0),
            Vec4(0.25, 0.65, 0.35, 1.0),
            Vec4(0.25, 0.45, 0.85, 1.0),
            Vec4(0.90, 0.75, 0.20, 1.0),
        )
        positions = ((15.0, 15.0), (-15.0, 15.0), (-15.0, -15.0), (15.0, -15.0))
        for index, ((x, y), color) in enumerate(zip(positions, pillar_colors, strict=True)):
            pillar = make_box(f"pillar_{index}", 2.0, 2.0, 6.0, color)
            pillar.reparent_to(self.render)
            pillar.set_pos(x, y, 3.0)

    #def _build_player(self) -> tuple[NodePath, NodePath]:
    def _build_player(self) -> PlayerParts:
        # Empty parent node: moving it moves everything attached below it.
        player = self.render.attach_new_node("player")

        body = make_box("body", 2.0, 4.0, 1.0, Vec4(0.80, 0.45, 0.15, 1.0))
        body.reparent_to(player)
        body.set_z(0.5)

        turret = make_box("turret", 1.2, 1.2, 0.5, Vec4(0.35, 0.35, 0.38, 1.0))
        turret.reparent_to(player)  # child of player: follows the vehicle
        turret.set_z(1.25)

        barrel = make_box("barrel", 0.2, 1.6, 0.2, Vec4(0.15, 0.15, 0.15, 1.0))
        barrel.reparent_to(turret)  # child of turret: rotates with the turret
        barrel.set_y(0.9)

        return player, turret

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

        self.accept("space", self._toggle_turret)
        self.accept("r", self._request_reset)
        self.accept("p", self._print_scene_graph)
        self.accept("f1", self._toggle_help)
        self.accept("escape", self.userExit)

        # Custom event: any system can send it, and anyone can listen to it.
        self.accept("player-reset-requested", self._reset_player)

    def _toggle_turret(self) -> None:
        self.turret_spinning = not self.turret_spinning

    def _request_reset(self) -> None:
        self.messenger.send("player-reset-requested")

    def _reset_player(self) -> None:
        self.player.set_pos(0.0, 0.0, 0.0)
        self.player.set_h(0.0)
        self.turret.set_h(0.0)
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

        turn = self.input.axis("turn_left", "turn_right")
        move = self.input.axis("forward", "backward")
        self.player.set_h(self.player.get_h() + turn * TURN_SPEED * dt)
        # Move along the player's OWN forward axis (relative to itself).
        self.player.set_y(self.player, move * MOVE_SPEED * dt)

        if self.turret_spinning:
            self.turret.set_h(self.turret.get_h() + TURRET_SPIN_SPEED * dt)

        orbit = self.input.axis("cam_orbit_left", "cam_orbit_right")
        zoom = self.input.axis("cam_zoom_out", "cam_zoom_in")
        self.follow_camera.update(dt, orbit, zoom)

        pos = self.player.get_pos()
        heading = self.player.get_h() % 360.0
        self.info_text.setText(f"x={pos.x:6.1f}   y={pos.y:6.1f}   heading={heading:5.0f}")
        return Task.cont


def main() -> None:
    configure_engine()
    app = VehicleCombatApp()
    app.run()