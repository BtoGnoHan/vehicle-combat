import json

import pytest

from vehicle_combat.data.vehicle_spec import (
    VEHICLE_DATA_DIR,
    list_vehicle_ids,
    load_vehicle_spec,
    vehicle_spec_from_dict,
)


def _raw_sundown() -> dict:
    return json.loads((VEHICLE_DATA_DIR / "sundown.json").read_text(encoding="utf-8"))


def test_bundled_vehicles_exist() -> None:
    assert list_vehicle_ids() == ["jackrabbit", "mesa_hauler", "sundown"]


def test_all_bundled_specs_load() -> None:
    for vehicle_id in list_vehicle_ids():
        spec = load_vehicle_spec(vehicle_id)
        assert spec.id == vehicle_id
        assert spec.chassis.mass > 0.0
        assert spec.wheels.front_y > spec.wheels.rear_y


def test_unknown_field_rejected() -> None:
    raw = _raw_sundown()
    raw["chassis"]["wings"] = 2.0
    with pytest.raises(ValueError, match="unknown"):
        vehicle_spec_from_dict(raw)


def test_missing_field_rejected() -> None:
    raw = _raw_sundown()
    del raw["wheels"]["radius"]
    with pytest.raises(ValueError, match="missing"):
        vehicle_spec_from_dict(raw)


def test_non_number_rejected() -> None:
    raw = _raw_sundown()
    raw["chassis"]["mass"] = "heavy"
    with pytest.raises(ValueError, match="must be a number"):
        vehicle_spec_from_dict(raw)


def test_negative_mass_rejected() -> None:
    raw = _raw_sundown()
    raw["chassis"]["mass"] = -5.0
    with pytest.raises(ValueError, match="greater than 0"):
        vehicle_spec_from_dict(raw)


def test_bad_color_rejected() -> None:
    raw = _raw_sundown()
    raw["color"] = [1.0, 0.0, 0.0]
    with pytest.raises(ValueError, match="color"):
        vehicle_spec_from_dict(raw)


def test_unknown_vehicle_id() -> None:
    with pytest.raises(FileNotFoundError):
        load_vehicle_spec("does_not_exist")
