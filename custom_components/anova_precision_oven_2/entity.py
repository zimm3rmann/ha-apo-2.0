from __future__ import annotations

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .api import AnovaOvenClient
from .const import DOMAIN, MANUFACTURER, MODEL_OVEN_V2
from .models import AnovaOvenDevice


class AnovaOvenEntity(Entity):
    _attr_has_entity_name = True

    def __init__(self, client: AnovaOvenClient, device: AnovaOvenDevice, key: str) -> None:
        self.client = client
        self.device = device
        self._attr_unique_id = f"{device.id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device.id)},
            manufacturer=MANUFACTURER,
            model=MODEL_OVEN_V2 if device.device_type == "oven_v2" else device.device_type,
            name=device.name,
        )

    @property
    def available(self) -> bool:
        return self.client.connected and self.device.available

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.client.async_add_listener(self._handle_update))

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()

