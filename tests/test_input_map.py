from vehicle_combat.core.input_map import InputState


def test_press_and_release() -> None:
    state = InputState()
    state.press("w")
    assert state.is_down("forward")
    state.release("w")
    assert not state.is_down("forward")


def test_unknown_key_is_ignored() -> None:
    state = InputState()
    state.press("f12")
    assert state.is_idle()


def test_axis_values() -> None:
    state = InputState()
    state.press("w")
    assert state.axis("forward", "backward") == 1.0
    state.press("s")
    assert state.axis("forward", "backward") == 0.0
    state.release("w")
    assert state.axis("forward", "backward") == -1.0


def test_custom_key_map() -> None:
    state = InputState({"k": "jump"})
    state.press("k")
    assert state.is_down("jump")
    assert state.keys() == ["k"]


def test_clear() -> None:
    state = InputState()
    state.press("w")
    state.press("a")
    state.clear()
    assert state.is_idle()


def test_was_pressed_only_on_first_frame() -> None:
    state = InputState()
    state.press("e")
    assert state.was_pressed("jump")
    state.end_frame()
    assert not state.was_pressed("jump")
    assert state.is_down("jump")
    state.press("e")  # still held: not a new press
    assert not state.was_pressed("jump")
