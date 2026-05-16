from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity, BinarySensorEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import AnovaOvenEntity
from .models import AnovaOvenDevice
from .state import door_open, heating, running, steam_active


@dataclass(frozen=True, kw_only=True)
class AnovaBinarySensorDescription(BinarySensorEntityDescription):
    value_fn: Callable[[AnovaOvenDevice], bool | None]


BINARY_SENSORS: tuple[AnovaBinarySensorDescription, ...] = (
    AnovaBinarySensorDescription(
        key="running",
        translation_key="running",
        device_class=BinarySensorDeviceClass.RUNNING,
        value_fn=running,
    ),
    AnovaBinarySensorDescription(
        key="door",
        translation_key="door",
        device_class=BinarySensorDeviceClass.DOOR,
        value_fn=door_open,
    ),
    AnovaBinarySensorDescription(
        key="heating",
        translation_key="heating",
        device_class=BinarySensorDeviceClass.HEAT,
        value_fn=heating,
    ),
    AnovaBinarySensorDescription(
        key="steam",
        translation_key="steam",
        device_class=BinarySensorDeviceClass.MOISTURE,
        value_fn=steam_active,
    ),
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    runtime = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        AnovaBinarySensor(runtime.client, device, description)
        for device in runtime.client.devices.values()
        for description in BINARY_SENSORS
    )


class AnovaBinarySensor(AnovaOvenEntity, BinarySensorEntity):
    entity_description: AnovaBinarySensorDescription

    def __init__(self, client, device: AnovaOvenDevice, description: AnovaBinarySensorDescription) -> None:
        super().__init__(client, device, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        return self.entity_description.value_fn(self.device)

