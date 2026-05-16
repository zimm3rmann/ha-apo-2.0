from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime
from typing import Any

from .models import AnovaOvenDevice

HEAT_ELEMENT_MODES = {
    "Rear": (False, False, True),
    "Top": (True, False, False),
    "Bottom": (False, True, False),
    "Top + bottom": (True, True, False),
    "Top + rear": (True, False, True),
    "Bottom + rear": (False, True, True),
}


def deep_merge(target: dict[str, Any], update: dict[str, Any]) -> dict[str, Any]:
    for key, value in update.items():
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            deep_merge(target[key], value)
        else:
            target[key] = value
    return target


def first_path(data: dict[str, Any], paths: Iterable[str]) -> Any:
    for path in paths:
        value = path_value(data, path)
        if value is not None:
            return value
    return None


def path_value(data: dict[str, Any], path: str) -> Any:
    current: Any = data
    for part in path.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
            continue
        return None
    return current


def as_number(value: Any) -> float | int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int | float):
        return value
    if isinstance(value, str):
        try:
            number = float(value)
        except ValueError:
            return None
        return int(number) if number.is_integer() else number
    return None


def as_bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, int | float):
        return bool(value)
    if isinstance(value, str):
        normalized = value.lower()
        if normalized in {"true", "on", "open", "opened", "running", "heating", "active", "yes"}:
            return True
        if normalized in {"false", "off", "closed", "idle", "stopped", "inactive", "no"}:
            return False
    return None


def oven_state(device: AnovaOvenDevice) -> str | None:
    value = first_path(
        device.state,
        (
            "state.state.mode",
            "payload.state.state.mode",
            "state.nodes.timer.mode",
            "payload.state.nodes.timer.mode",
            "status",
            "mode",
            "payload.status",
            "payload.mode",
            "nodes.state",
            "nodes.cook.state",
            "nodes.cooking.state",
            "nodes.timer.mode",
            "timer.mode",
            "state",
        ),
    )
    if value is None or isinstance(value, dict | list):
        return None
    return str(value)


def last_seen(device: AnovaOvenDevice) -> datetime | None:
    return device.last_seen


def dry_bulb_temperature(device: AnovaOvenDevice) -> float | int | None:
    return as_number(
        first_path(
            device.state,
            (
                "state.nodes.temperatureBulbs.dry.current.celsius",
                "payload.state.nodes.temperatureBulbs.dry.current.celsius",
                "nodes.temperatureBulbs.dry.current.celsius",
                "payload.nodes.temperatureBulbs.dry.current.celsius",
                "temperatureBulbs.dry.current.celsius",
                "nodes.temperature_bulbs.dry.current.celsius",
                "payload.temperature",
                "temperature",
            ),
        )
    )


def dry_bulb_setpoint(device: AnovaOvenDevice) -> float | int | None:
    return as_number(
        first_path(
            device.state,
            (
                "state.nodes.temperatureBulbs.dry.setpoint.celsius",
                "payload.state.nodes.temperatureBulbs.dry.setpoint.celsius",
                "nodes.temperatureBulbs.dry.setpoint.celsius",
                "payload.nodes.temperatureBulbs.dry.setpoint.celsius",
                "temperatureBulbs.dry.setpoint.celsius",
                "nodes.temperature_bulbs.dry.setpoint.celsius",
            ),
        )
    )


def target_temperature(device: AnovaOvenDevice) -> float | int | None:
    return dry_bulb_setpoint(device) or wet_bulb_setpoint(device)


def wet_bulb_temperature(device: AnovaOvenDevice) -> float | int | None:
    return as_number(
        first_path(
            device.state,
            (
                "state.nodes.temperatureBulbs.wet.current.celsius",
                "payload.state.nodes.temperatureBulbs.wet.current.celsius",
                "nodes.temperatureBulbs.wet.current.celsius",
                "payload.nodes.temperatureBulbs.wet.current.celsius",
                "temperatureBulbs.wet.current.celsius",
                "nodes.temperature_bulbs.wet.current.celsius",
            ),
        )
    )


def wet_bulb_setpoint(device: AnovaOvenDevice) -> float | int | None:
    return as_number(
        first_path(
            device.state,
            (
                "state.nodes.temperatureBulbs.wet.setpoint.celsius",
                "payload.state.nodes.temperatureBulbs.wet.setpoint.celsius",
                "nodes.temperatureBulbs.wet.setpoint.celsius",
                "payload.nodes.temperatureBulbs.wet.setpoint.celsius",
                "temperatureBulbs.wet.setpoint.celsius",
                "nodes.temperature_bulbs.wet.setpoint.celsius",
            ),
        )
    )


def probe_temperature(device: AnovaOvenDevice) -> float | int | None:
    return as_number(
        first_path(
            device.state,
            (
                "state.nodes.temperatureProbe.current.celsius",
                "payload.state.nodes.temperatureProbe.current.celsius",
                "temperatureProbe.current.celsius",
                "nodes.probe.current.celsius",
                "payload.nodes.probe.current.celsius",
                "probe.current.celsius",
                "nodes.probe.temperature.celsius",
                "probe.temperature.celsius",
            ),
        )
    )


def relative_humidity(device: AnovaOvenDevice) -> float | int | None:
    return as_number(
        first_path(
            device.state,
            (
                "state.nodes.steamGenerators.relativeHumidity.current",
                "payload.state.nodes.steamGenerators.relativeHumidity.current",
                "nodes.steamGenerators.relativeHumidity.current",
                "payload.nodes.steamGenerators.relativeHumidity.current",
                "steamGenerators.relativeHumidity.current",
                "nodes.humidity.current",
                "humidity.current",
            ),
        )
    )


def humidity_setpoint(device: AnovaOvenDevice) -> float | int | None:
    return as_number(
        first_path(
            device.state,
            (
                "state.nodes.steamGenerators.relativeHumidity.setpoint",
                "payload.state.nodes.steamGenerators.relativeHumidity.setpoint",
                "state.nodes.steamGenerators.steamPercentage.setpoint",
                "payload.state.nodes.steamGenerators.steamPercentage.setpoint",
                "nodes.steamGenerators.relativeHumidity.setpoint",
                "payload.nodes.steamGenerators.relativeHumidity.setpoint",
                "steamGenerators.relativeHumidity.setpoint",
                "nodes.steamGenerators.steamPercentage.setpoint",
                "payload.nodes.steamGenerators.steamPercentage.setpoint",
                "steamGenerators.steamPercentage.setpoint",
            ),
        )
    )


def steam_percentage(device: AnovaOvenDevice) -> float | int | None:
    return as_number(
        first_path(
            device.state,
            (
                "state.nodes.steamGenerators.steamPercentage.current",
                "payload.state.nodes.steamGenerators.steamPercentage.current",
                "state.nodes.steamGenerators.steamPercentage.setpoint",
                "payload.state.nodes.steamGenerators.steamPercentage.setpoint",
                "nodes.steamGenerators.steamPercentage.current",
                "payload.nodes.steamGenerators.steamPercentage.current",
                "steamGenerators.steamPercentage.current",
                "nodes.steamGenerators.steamPercentage.setpoint",
                "steamGenerators.steamPercentage.setpoint",
            ),
        )
    )


def fan_speed(device: AnovaOvenDevice) -> Any:
    return first_path(
        device.state,
        (
            "state.nodes.fan.speed",
            "payload.state.nodes.fan.speed",
            "nodes.fan.speed",
            "payload.nodes.fan.speed",
            "fan.speed",
        ),
    )


def timer_remaining(device: AnovaOvenDevice) -> float | int | None:
    return as_number(
        first_path(
            device.state,
            (
                "state.nodes.timer.remaining",
                "payload.state.nodes.timer.remaining",
                "state.nodes.timer.remainingSeconds",
                "payload.state.nodes.timer.remainingSeconds",
                "nodes.timer.remaining",
                "payload.nodes.timer.remaining",
                "timer.remaining",
                "nodes.timer.remainingSeconds",
                "timer.remainingSeconds",
            ),
        )
    )


def door_open(device: AnovaOvenDevice) -> bool | None:
    closed = as_bool(
        first_path(
            device.state,
            (
                "state.nodes.door.closed",
                "payload.state.nodes.door.closed",
                "nodes.door.closed",
                "payload.nodes.door.closed",
                "door.closed",
            ),
        )
    )
    if closed is not None:
        return not closed
    return as_bool(
        first_path(
            device.state,
            (
                "nodes.door.open",
                "payload.nodes.door.open",
                "door.open",
                "nodes.door.state",
                "door.state",
            ),
        )
    )


def heating(device: AnovaOvenDevice) -> bool | None:
    values = [
        as_bool(path_value(device.state, "state.nodes.heatingElements.top.on")),
        as_bool(path_value(device.state, "state.nodes.heatingElements.bottom.on")),
        as_bool(path_value(device.state, "state.nodes.heatingElements.rear.on")),
        as_bool(path_value(device.state, "payload.state.nodes.heatingElements.top.on")),
        as_bool(path_value(device.state, "payload.state.nodes.heatingElements.bottom.on")),
        as_bool(path_value(device.state, "payload.state.nodes.heatingElements.rear.on")),
        as_bool(path_value(device.state, "nodes.heatingElements.top.on")),
        as_bool(path_value(device.state, "nodes.heatingElements.bottom.on")),
        as_bool(path_value(device.state, "nodes.heatingElements.rear.on")),
        as_bool(path_value(device.state, "payload.nodes.heatingElements.top.on")),
        as_bool(path_value(device.state, "payload.nodes.heatingElements.bottom.on")),
        as_bool(path_value(device.state, "payload.nodes.heatingElements.rear.on")),
        as_bool(path_value(device.state, "heatingElements.top.on")),
        as_bool(path_value(device.state, "heatingElements.bottom.on")),
        as_bool(path_value(device.state, "heatingElements.rear.on")),
    ]
    known = [value for value in values if value is not None]
    if not known:
        return None
    return any(known)


def heat_element_mode(device: AnovaOvenDevice) -> str | None:
    top = as_bool(
        first_path(
            device.state,
            (
                "state.nodes.heatingElements.top.on",
                "payload.state.nodes.heatingElements.top.on",
                "nodes.heatingElements.top.on",
                "payload.nodes.heatingElements.top.on",
                "heatingElements.top.on",
            ),
        )
    )
    bottom = as_bool(
        first_path(
            device.state,
            (
                "state.nodes.heatingElements.bottom.on",
                "payload.state.nodes.heatingElements.bottom.on",
                "nodes.heatingElements.bottom.on",
                "payload.nodes.heatingElements.bottom.on",
                "heatingElements.bottom.on",
            ),
        )
    )
    rear = as_bool(
        first_path(
            device.state,
            (
                "state.nodes.heatingElements.rear.on",
                "payload.state.nodes.heatingElements.rear.on",
                "nodes.heatingElements.rear.on",
                "payload.nodes.heatingElements.rear.on",
                "heatingElements.rear.on",
            ),
        )
    )
    if None in {top, bottom, rear}:
        return None
    for mode, elements in HEAT_ELEMENT_MODES.items():
        if elements == (top, bottom, rear):
            return mode
    return None


def steam_active(device: AnovaOvenDevice) -> bool | None:
    boiler = as_bool(
        first_path(
            device.state,
            (
                "state.nodes.steamGenerators.boiler.on",
                "payload.state.nodes.steamGenerators.boiler.on",
                "nodes.steamGenerators.boiler.on",
                "payload.nodes.steamGenerators.boiler.on",
                "steamGenerators.boiler.on",
            ),
        )
    )
    if boiler is not None:
        return boiler
    watts = [
        as_number(path_value(device.state, "state.nodes.steamGenerators.boiler.watts")),
        as_number(path_value(device.state, "state.nodes.steamGenerators.evaporator.watts")),
        as_number(path_value(device.state, "payload.state.nodes.steamGenerators.boiler.watts")),
        as_number(path_value(device.state, "payload.state.nodes.steamGenerators.evaporator.watts")),
    ]
    known_watts = [value for value in watts if value is not None]
    if known_watts:
        return any(value > 0 for value in known_watts)
    percentage = steam_percentage(device)
    humidity = relative_humidity(device)
    if percentage is not None:
        return percentage > 0
    if humidity is not None:
        return humidity > 0
    return None


def running(device: AnovaOvenDevice) -> bool | None:
    state = oven_state(device)
    if state is None:
        return None
    normalized = state.lower()
    if normalized in {"idle", "off", "ready", "stopped", "complete", "completed", "standby"}:
        return False
    return True
