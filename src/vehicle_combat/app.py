"""Phase 3: data-driven vehicles, jumping, flip recovery, vehicle switching."""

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
from vehicle_combat.data.vehicle_spec import list_vehicle_ids, load_vehicle_spec
from vehicle_combat.vehicles.recovery import RecoveryTracker
from vehicle_combat.vehicles.vehicle import Vehicle

TURRET_SPIN_SPEED = 120.0  # degrees per second
MAX_FRAME_DT = 0.1
SPAWN_POSITION = Point3(0.0, 0.0, 1.5)
SPAWN_HEADING = 0.0
STARTING_VEHICLE = "sundown"
OUT_OF_BOUNDS_Z = -20.0
SWITCH_LIFT = 1.0
STATUS_SECONDS = 4.0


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
        self.status_time_left = 0.0
        self.vehicle_ids = list_vehicle_ids()
        self.recovery = RecoveryTracker()

        self.physics = PhysicsWorld()
        self.physics.enable_debug(self.render)

        self._build_lights()
        self.arena = build_test_arena(self.render, self.physics)

        self.player = Vehicle(
            self.render, self.physics, load_vehicle_spec(STARTING_VEHICLE), "player"
        )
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

    def _help_text(self) -> str:
        vehicles = "   ".join(
            f"{number}: {vehicle_id}"
            for number, vehicle_id in enumerate(self.vehicle_ids[:9], start=1)
        )
        lines = (
            "W: accelerate   S: brake/reverse   A/D: steer   Space: handbrake",
            "E: jump   F: flip upright   R: reset to spawn   T: spin turret",
            f"Vehicles -> {vehicles}   F5: reload vehicle JSON",
            "Arrows: camera   F2: physics debug   P: scene graph   F1: help   Esc: quit",
        )
        return "\n".join(lines)

    def _build_hud(self) -> None:
        self.help_text = OnscreenText(
            text=self._help_text(),
            parent=self.a2dTopLeft,
            pos=(0.05, -0.08),
            scale=0.045,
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
        self.status_text = OnscreenText(
            text="",
            parent=self.a2dBottomCenter,
            pos=(0.0, 0.25),
            scale=0.06,
            align=TextNode.A_center,
            fg=(1.0, 0.95, 0.6, 1.0),
            shadow=(0.0, 0.0, 0.0, 0.9),
            wordwrap=40,
            mayChange=True,
        )

    def _show_status(self, message: str) -> None:
        self.status_text.setText(message)
        self.status_time_left = STATUS_SECONDS

    # ---------- events ----------

    def _bind_events(self) -> None:
        for key in self.input.keys():
            self.accept(key, self.input.press, [key])
            self.accept(f"{key}-up", self.input.release, [key])

        for number, vehicle_id in enumerate(self.vehicle_ids[:9], start=1):
            self.accept(str(number), self._switch_vehicle, [vehicle_id])

        self.accept("f5", self._reload_vehicle)
        self.accept("t", self._toggle_turret)
        self.accept("r", self._request_reset)
        self.accept("f2", self.physics.toggle_debug)
        self.accept("p", self._print_scene_graph)
        self.accept("f1", self._toggle_help)
        self.accept("escape", self.userExit)

        self.accept("player-reset-requested", self._reset_player)

    def _switch_vehicle(self, vehicle_id: str) -> None:
        try:
            spec = load_vehicle_spec(vehicle_id)
        except (FileNotFoundError, ValueError) as error:
            self._show_status(f"Could not load vehicle: {error}")
            return

        pos = self.player.chassis_np.get_pos()
        heading = self.player.chassis_np.get_h()
        self.player.destroy()

        self.player = Vehicle(self.render, self.physics, spec, "player")
        self.player.reset(Point3(pos.x, pos.y, pos.z + SWITCH_LIFT), heading)
        self.follow_camera.target = self.player.chassis_np
        self.recovery.reset()
        self.turret_spinning = False
        self._show_status(f"{spec.display_name}: {spec.description}")

    def _reload_vehicle(self) -> None:
        self._switch_vehicle(self.player.spec.id)

    def _toggle_turret(self) -> None:
        self.turret_spinning = not self.turret_spinning

    def _request_reset(self) -> None:
        self.messenger.send("player-reset-requested")

    def _reset_player(self) -> None:
        self.player.reset(SPAWN_POSITION, SPAWN_HEADING)
        self.player.turret.set_h(0.0)
        self.recovery.reset()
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

        # 1) input -> actions and forces
        throttle = self.input.axis("forward", "backward")
        steer = self.input.axis("turn_left", "turn_right")
        handbrake = self.input.is_down("handbrake")
        if self.input.was_pressed("jump"):
            self.player.try_jump()
        self.player.update(dt, throttle, steer, handbrake)

        # 2) physics
        self.physics.step(dt)

        # 3) recovery and safety checks
        auto_recover = self.recovery.update(dt, self.player.up_z(), self.player.speed_kmh())
        if self.input.was_pressed("recover") or auto_recover:
            self.player.recover()
            self.recovery.reset()
            if auto_recover:
                self._show_status("Auto-recovered")
        if self.player.chassis_np.get_z() < OUT_OF_BOUNDS_Z:
            self._reset_player()
            self._show_status("Out of bounds - back to spawn")

        # 4) visuals that are not physics-driven
        if self.turret_spinning:
            self.player.turret.set_h(self.player.turret.get_h() + TURRET_SPIN_SPEED * dt)

        # 5) camera
        orbit = self.input.axis("cam_orbit_left", "cam_orbit_right")
        zoom = self.input.axis("cam_zoom_out", "cam_zoom_in")
        self.follow_camera.update(dt, orbit, zoom)

        # 6) HUD
        self._update_hud(dt)

        self.input.end_frame()
        return Task.cont

    def _update_hud(self, dt: float) -> None:
        player = self.player
        grounded = "ground" if player.is_grounded() else "AIR"
        if player.jump_ready():
            jump = "READY"
        elif player.jump_cooldown_left > 0.0:
            jump = f"{player.jump_cooldown_left:3.1f}s"
        else:
            jump = "--"
        tipped = ""
        if self.recovery.tipped_time > 0.0:
            tipped = f"   TIPPED {self.recovery.tipped_time:3.1f}s (F to flip)"
        self.info_text.setText(
            f"{player.spec.display_name}   speed={player.speed_kmh():6.1f} km/h   "
            f"{grounded}   jump={jump}{tipped}"
        )

        if self.status_time_left > 0.0:
            self.status_time_left -= dt
            if self.status_time_left <= 0.0:
                self.status_text.setText("")


def main() -> None:
    configure_engine()
    app = VehicleCombatApp()
    app.run()
