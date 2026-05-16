from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import AnovaApiError
from .const import DOMAIN
from .entity import AnovaOvenEntity
from .models import AnovaOvenDevice


@dataclass(frozen=True, kw_only=True)
class AnovaButtonDescription(ButtonEntityDescription):
    icon: str


BUTTONS: tuple[AnovaButtonDescription, ...] = (
    AnovaButtonDescription(
        key="stop_cook",
        translation_key="stop_cook",
        icon="mdi:stop-circle-outline",
    ),
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    runtime = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        AnovaButton(runtime.client, device, description)
        for device in runtime.client.devices.values()
        for description in BUTTONS
    )


class AnovaButton(AnovaOvenEntity, ButtonEntity):
    entity_description: AnovaButtonDescription
    _attr_entity_registry_enabled_default = False

    def __init__(self, client, device: AnovaOvenDevice, description: AnovaButtonDescription) -> None:
        super().__init__(client, device, description.key)
        self.entity_description = description
        self._attr_icon = description.icon

    async def async_press(self) -> None:
        try:
            await self.client.stop_oven(self.device.id)
        except AnovaApiError as err:
            raise HomeAssistantError(str(err)) from err
