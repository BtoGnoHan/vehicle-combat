import pytest

from vehicle_combat.vehicles.recovery import (
    RecoverySettings,
    RecoveryTracker,
    heading_from_forward,
    is_tipped,
)


def test_is_tipped() -> None:
    assert is_tipped(-1.0, 0.3)
    assert is_tipped(0.0, 0.3)
    assert not is_tipped(1.0, 0.3)


def test_auto_recover_after_delay() -> None:
    tracker = RecoveryTracker(RecoverySettings(auto_recover_delay=2.0))
    for _ in range(7):  # 7 x 0.25 s = 1.75 s
        assert not tracker.update(0.25, -1.0, 0.0)
    assert tracker.update(0.25, -1.0, 0.0)  # 2.0 s reached
    assert tracker.tipped_time == 0.0


def test_upright_resets_timer() -> None:
    tracker = RecoveryTracker(RecoverySettings(auto_recover_delay=2.0))
    assert not tracker.update(1.5, -1.0, 0.0)
    assert not tracker.update(0.25, 1.0, 0.0)  # back upright
    assert not tracker.update(1.5, -1.0, 0.0)  # timer started again from 0


def test_moving_car_is_not_auto_recovered() -> None:
    tracker = RecoveryTracker(RecoverySettings(auto_recover_delay=2.0))
    assert not tracker.update(5.0, -1.0, 50.0)


def test_heading_from_forward() -> None:
    assert heading_from_forward(0.0, 1.0, 0.0) == pytest.approx(0.0)
    assert heading_from_forward(-1.0, 0.0, 0.0) == pytest.approx(90.0)
    assert heading_from_forward(1.0, 0.0, 0.0) == pytest.approx(-90.0)
    assert heading_from_forward(0.0, 0.0, 45.0) == 45.0
