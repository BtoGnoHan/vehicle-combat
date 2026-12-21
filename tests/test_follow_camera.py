import pytest

from vehicle_combat.core.follow_camera import clamp, orbit_offset, smoothing_factor


def test_camera_behind_when_heading_zero() -> None:
    x, y, z = orbit_offset(0.0, 0.0, 10.0)
    assert x == pytest.approx(0.0, abs=1e-9)
    assert y == pytest.approx(-10.0)
    assert z == pytest.approx(0.0, abs=1e-9)


def test_camera_behind_when_facing_left() -> None:
    # Heading 90 faces -X, so "behind" is +X.
    x, y, _ = orbit_offset(90.0, 0.0, 10.0)
    assert x == pytest.approx(10.0)
    assert y == pytest.approx(0.0, abs=1e-9)


def test_pitch_raises_camera() -> None:
    _, y, z = orbit_offset(0.0, 30.0, 10.0)
    assert z == pytest.approx(5.0)
    assert y == pytest.approx(-8.660254, rel=1e-6)


def test_clamp() -> None:
    assert clamp(50.0, 6.0, 40.0) == 40.0
    assert clamp(1.0, 6.0, 40.0) == 6.0
    assert clamp(10.0, 6.0, 40.0) == 10.0


def test_smoothing_factor() -> None:
    assert smoothing_factor(0.0, 6.0) == 0.0
    assert smoothing_factor(10.0, 6.0) == pytest.approx(1.0, abs=1e-6)
    assert smoothing_factor(0.1, 0.0) == 1.0
