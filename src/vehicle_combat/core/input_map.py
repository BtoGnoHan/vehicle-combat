"""Maps keyboard keys to game actions and tracks held and just-pressed actions."""

ActionMap = dict[str, str]  # key name -> action name
ActionSet = set[str]
KeyList = list[str]

DEFAULT_KEY_MAP: ActionMap = {
    "w": "forward",
    "s": "backward",
    "a": "turn_left",
    "d": "turn_right",
    "space": "handbrake",
    "e": "jump",
    "f": "recover",
    "arrow_left": "cam_orbit_left",
    "arrow_right": "cam_orbit_right",
    "arrow_up": "cam_zoom_in",
    "arrow_down": "cam_zoom_out",
}


class InputState:
    """Holds which actions are held down, and which were pressed this frame."""

    def __init__(self, key_map: ActionMap | None = None) -> None:
        self._key_map: ActionMap = dict(key_map if key_map is not None else DEFAULT_KEY_MAP)
        self._held: ActionSet = set()
        self._pressed: ActionSet = set()

    def keys(self) -> KeyList:
        """All keys that need press/release events bound."""
        return list(self._key_map.keys())

    def press(self, key: str) -> None:
        action = self._key_map.get(key)
        if action is None:
            return
        if action not in self._held:
            self._pressed.add(action)
        self._held.add(action)

    def release(self, key: str) -> None:
        action = self._key_map.get(key)
        if action is not None:
            self._held.discard(action)

    def is_down(self, action: str) -> bool:
        return action in self._held

    def was_pressed(self, action: str) -> bool:
        """True only in the frame the action went from up to down."""
        return action in self._pressed

    def is_idle(self) -> bool:
        return not self._held

    def axis(self, positive: str, negative: str) -> float:
        """Return +1.0, -1.0, or 0.0 (both or neither held)."""
        return float(self.is_down(positive)) - float(self.is_down(negative))

    def end_frame(self) -> None:
        """Call once at the end of every frame."""
        self._pressed.clear()

    def clear(self) -> None:
        self._held.clear()
        self._pressed.clear()
