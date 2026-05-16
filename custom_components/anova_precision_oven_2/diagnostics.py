from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_TOKEN, DOMAIN

TO_REDACT = {CONF_TOKEN}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    runtime = hass.data[DOMAIN].get(entry.entry_id)
    diagnostics: dict[str, Any] = {
        "entry": async_redact_data(entry.as_dict(), TO_REDACT),
        "devices": {},
    }
    if runtime is None:
        return diagnostics
    diagnostics["devices"] = {
        device_id: {
            "name": device.name,
            "device_type": device.device_type,
            "paired_at": device.paired_at,
            "available": device.available,
            "last_seen": device.last_seen.isoformat() if device.last_seen else None,
            "state": device.state,
        }
        for device_id, device in runtime.client.devices.items()
    }
    return diagnostics

