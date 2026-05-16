from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import AnovaOvenEntity
from .models import AnovaOvenDevice
from .state import (
    dry_bulb_setpoint,
    dry_bulb_temperature,
    fan_speed,
    last_seen,
    oven_state,
    probe_temperature,
    relative_humidity,
    steam_percentage,
    timer_remaining,
    wet_bulb_setpoint,
    wet_bulb_temperature,
)


@dataclass(frozen=True, kw_only=True)
class AnovaSensorDescription(SensorEntityDescription):
    value_fn: Callable[[AnovaOvenDevice], Any]


SENSORS: tuple[AnovaSensorDescription, ...] = (
    AnovaSensorDescription(
        key="state",
        translation_key="state",
        icon="mdi:stove",
        value_fn=oven_state,
    ),
    AnovaSensorDescription(
        key="dry_bulb_temperature",
        translation_key="dry_bulb_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=dry_bulb_temperature,
    ),
    AnovaSensorDescription(
        key="dry_bulb_setpoint",
        translation_key="dry_bulb_setpoint",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=dry_bulb_setpoint,
    ),
    AnovaSensorDescription(
        key="wet_bulb_temperature",
        translation_key="wet_bulb_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=wet_bulb_temperature,
    ),
    AnovaSensorDescription(
        key="wet_bulb_setpoint",
        translation_key="wet_bulb_setpoint",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=wet_bulb_setpoint,
    ),
    AnovaSensorDescription(
        key="probe_temperature",
        translation_key="probe_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=probe_temperature,
    ),
    AnovaSensorDescription(
        key="relative_humidity",
        translation_key="relative_humidity",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=relative_humidity,
    ),
    AnovaSensorDescription(
        key="steam_percentage",
        translation_key="steam_percentage",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=steam_percentage,
    ),
    AnovaSensorDescription(
        key="fan_speed",
        translation_key="fan_speed",
        value_fn=fan_speed,
    ),
    AnovaSensorDescription(
        key="timer_remaining",
        translation_key="timer_remaining",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=timer_remaining,
    ),
    AnovaSensorDescription(
        key="last_seen",
        translation_key="last_seen",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=last_seen,
    ),
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    runtime = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        AnovaSensor(runtime.client, device, description)
        for device in runtime.client.devices.values()
        for description in SENSORS
    )


class AnovaSensor(AnovaOvenEntity, SensorEntity):
    entity_description: AnovaSensorDescription

    def __init__(
        self,
        client,
        device: AnovaOvenDevice,
        description: AnovaSensorDescription,
    ) -> None:
        super().__init__(client, device, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.device)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.key != "state":
            return None
        return {
            "anova_device_id": self.device.id,
            "anova_device_type": self.device.device_type,
            "last_command": self.device.state.get("_last_command"),
        }
