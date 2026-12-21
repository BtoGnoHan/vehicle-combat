"""Vehicle specifications loaded from JSON data files, with clear validation errors."""

import json
from dataclasses import dataclass, fields
from pathlib import Path
from typing import TypeVar

from vehicle_combat.vehicles.drive import DriveSettings

VEHICLE_DATA_DIR = Path(__file__).parent / "vehicles"

IdList = list[str]
ColorTuple = tuple[float, float, float, float]
T = TypeVar("T")

TOP_LEVEL_KEYS = {
    "id",
    "display_name",
    "description",
    "color",
    "chassis",
    "wheels",
    "drive",
    "abilities",
}


@dataclass(frozen=True)
class ChassisSpec:
    half_x: float
    half_y: float
    half_z: float
    offset_z: float
    mass: float
    linear_damping: float
    angular_damping: float


@dataclass(frozen=True)
class WheelSpec:
    radius: float
    width: float
    front_y: float
    rear_y: float
    half_track: float
    connection_z: float
    suspension_stiffness: float
    suspension_travel_cm: float
    damping_relaxation: float
    damping_compression: float
    friction_slip: float
    roll_influence: float


@dataclass(frozen=True)
class AbilitySpec:
    jump_speed: float
    jump_cooldown: float
    air_turn_rate_deg: float


@dataclass(frozen=True)
class VehicleSpec:
    id: str
    display_name: str
    description: str
    color: ColorTuple
    chassis: ChassisSpec
    wheels: WheelSpec
    drive: DriveSettings
    abilities: AbilitySpec


def _section(cls: type[T], data: object, section: str) -> T:  # noqa: UP047
    """Build a dataclass of numbers from a JSON object, rejecting unknown/missing/bad fields."""
    if not isinstance(data, dict):
        raise ValueError(f"'{section}' must be a JSON object")
    allowed = {field.name for field in fields(cls)}
    unknown = sorted(set(data) - allowed)
    if unknown:
        raise ValueError(f"'{section}' has unknown field(s): {', '.join(unknown)}")

    values: dict[str, float] = {}
    for key, value in data.items():
        if isinstance(value, bool) or not isinstance(value, int | float):
            raise ValueError(f"'{section}.{key}' must be a number, got {value!r}")
        values[key] = float(value)

    try:
        return cls(**values)
    except TypeError as error:
        raise ValueError(f"'{section}' is missing field(s): {error}") from error


def _require_positive(section: str, obj: object, names: tuple[str, ...]) -> None:
    for name in names:
        if getattr(obj, name) <= 0.0:
            raise ValueError(f"'{section}.{name}' must be greater than 0")


def _text(data: dict, key: str) -> str:
    value = data[key]
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"'{key}' must be a non-empty string")
    return value


def _color(value: object) -> ColorTuple:
    if not isinstance(value, list) or len(value) != 4:
        raise ValueError("'color' must be a list of 4 numbers [r, g, b, a]")
    for channel in value:
        if isinstance(channel, bool) or not isinstance(channel, int | float):
            raise ValueError("'color' values must be numbers")
        if not 0.0 <= channel <= 1.0:
            raise ValueError("'color' values must be between 0 and 1")
    return (float(value[0]), float(value[1]), float(value[2]), float(value[3]))


def vehicle_spec_from_dict(data: object) -> VehicleSpec:
    if not isinstance(data, dict):
        raise ValueError("vehicle file must contain a JSON object")
    missing = sorted(TOP_LEVEL_KEYS - set(data))
    if missing:
        raise ValueError(f"missing top-level field(s): {', '.join(missing)}")
    unknown = sorted(set(data) - TOP_LEVEL_KEYS)
    if unknown:
        raise ValueError(f"unknown top-level field(s): {', '.join(unknown)}")

    chassis = _section(ChassisSpec, data["chassis"], "chassis")
    wheels = _section(WheelSpec, data["wheels"], "wheels")
    drive = _section(DriveSettings, data["drive"], "drive")
    abilities = _section(AbilitySpec, data["abilities"], "abilities")

    _require_positive("chassis", chassis, ("half_x", "half_y", "half_z", "mass"))
    _require_positive(
        "wheels",
        wheels,
        (
            "radius",
            "width",
            "half_track",
            "suspension_stiffness",
            "suspension_travel_cm",
            "friction_slip",
        ),
    )
    _require_positive("drive", drive, ("engine_force", "max_steer_deg", "steer_speed_deg"))
    if wheels.front_y <= wheels.rear_y:
        raise ValueError("'wheels.front_y' must be greater than 'wheels.rear_y'")
    if abilities.jump_speed < 0.0 or abilities.jump_cooldown < 0.0:
        raise ValueError("'abilities' values cannot be negative")

    return VehicleSpec(
        id=_text(data, "id"),
        display_name=_text(data, "display_name"),
        description=_text(data, "description"),
        color=_color(data["color"]),
        chassis=chassis,
        wheels=wheels,
        drive=drive,
        abilities=abilities,
    )


def list_vehicle_ids() -> IdList:
    return sorted(path.stem for path in VEHICLE_DATA_DIR.glob("*.json"))


def load_vehicle_spec(vehicle_id: str) -> VehicleSpec:
    """Read and validate one vehicle file. Raises FileNotFoundError or ValueError."""
    path = VEHICLE_DATA_DIR / f"{vehicle_id}.json"
    if not path.is_file():
        available = ", ".join(list_vehicle_ids())
        raise FileNotFoundError(f"no vehicle '{vehicle_id}' (available: {available})")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path.name}: invalid JSON at line {error.lineno}") from error
    try:
        spec = vehicle_spec_from_dict(data)
    except ValueError as error:
        raise ValueError(f"{path.name}: {error}") from error
    if spec.id != vehicle_id:
        raise ValueError(f"{path.name}: 'id' is '{spec.id}' but should be '{vehicle_id}'")
    return spec
