from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv, device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import AnovaApiError, AnovaOvenClient
from .const import (
    ATTR_BOTTOM_ELEMENT,
    ATTR_DEVICE_ID,
    ATTR_DURATION,
    ATTR_FAN_SPEED,
    ATTR_HUMIDITY,
    ATTR_RACK_POSITION,
    ATTR_REAR_ELEMENT,
    ATTR_TEMPERATURE,
    ATTR_TEMPERATURE_UNIT,
    ATTR_TOP_ELEMENT,
    CONF_DEVICES,
    CONF_TOKEN,
    DOMAIN,
    PLATFORMS,
    SERVICE_SET_TEMPERATURE_UNIT,
    SERVICE_START_ROAST,
    SERVICE_START_SOUS_VIDE,
    SERVICE_START_STEAM,
    SERVICE_STOP,
)


@dataclass
class AnovaRuntime:
    client: AnovaOvenClient


DEVICE_SCHEMA = vol.Schema({vol.Required(ATTR_DEVICE_ID): cv.string})

START_ROAST_SCHEMA = DEVICE_SCHEMA.extend(
    {
        vol.Required(ATTR_TEMPERATURE): vol.All(vol.Coerce(float), vol.Range(min=25, max=250)),
        vol.Required(ATTR_DURATION, default=timedelta(minutes=30)): cv.positive_time_period,
        vol.Optional(ATTR_FAN_SPEED, default=75): vol.All(vol.Coerce(int), vol.Range(min=0, max=100)),
        vol.Optional(ATTR_RACK_POSITION, default=3): vol.All(vol.Coerce(int), vol.Range(min=1, max=5)),
        vol.Optional(ATTR_TOP_ELEMENT, default=False): cv.boolean,
        vol.Optional(ATTR_BOTTOM_ELEMENT, default=True): cv.boolean,
        vol.Optional(ATTR_REAR_ELEMENT, default=True): cv.boolean,
    }
)

START_STEAM_SCHEMA = DEVICE_SCHEMA.extend(
    {
        vol.Required(ATTR_TEMPERATURE): vol.All(vol.Coerce(float), vol.Range(min=25, max=250)),
        vol.Required(ATTR_HUMIDITY): vol.All(vol.Coerce(int), vol.Range(min=0, max=100)),
        vol.Required(ATTR_DURATION, default=timedelta(minutes=30)): cv.positive_time_period,
        vol.Optional(ATTR_FAN_SPEED, default=100): vol.All(vol.Coerce(int), vol.Range(min=0, max=100)),
        vol.Optional(ATTR_RACK_POSITION, default=3): vol.All(vol.Coerce(int), vol.Range(min=1, max=5)),
        vol.Optional(ATTR_TOP_ELEMENT, default=False): cv.boolean,
        vol.Optional(ATTR_BOTTOM_ELEMENT, default=True): cv.boolean,
        vol.Optional(ATTR_REAR_ELEMENT, default=True): cv.boolean,
    }
)

START_SOUS_VIDE_SCHEMA = DEVICE_SCHEMA.extend(
    {
        vol.Required(ATTR_TEMPERATURE): vol.All(vol.Coerce(float), vol.Range(min=25, max=100)),
        vol.Required(ATTR_DURATION, default=timedelta(hours=1)): cv.positive_time_period,
        vol.Optional(ATTR_FAN_SPEED, default=100): vol.All(vol.Coerce(int), vol.Range(min=0, max=100)),
        vol.Optional(ATTR_RACK_POSITION, default=3): vol.All(vol.Coerce(int), vol.Range(min=1, max=5)),
    }
)

SET_TEMPERATURE_UNIT_SCHEMA = DEVICE_SCHEMA.extend(
    {
        vol.Required(ATTR_TEMPERATURE_UNIT): vol.In(["C", "F"]),
    }
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    hass.data.setdefault(DOMAIN, {})

    async def handle_start_roast(call: ServiceCall) -> None:
        client, oven_id = _client_for_device(hass, call.data[ATTR_DEVICE_ID])
        _validate_heating_elements(
            call.data[ATTR_TOP_ELEMENT],
            call.data[ATTR_BOTTOM_ELEMENT],
            call.data[ATTR_REAR_ELEMENT],
        )
        await _call_anova(
            client.start_roast(
                oven_id,
                call.data[ATTR_TEMPERATURE],
                _duration_seconds(call.data[ATTR_DURATION]),
                call.data[ATTR_FAN_SPEED],
                call.data[ATTR_RACK_POSITION],
                call.data[ATTR_TOP_ELEMENT],
                call.data[ATTR_BOTTOM_ELEMENT],
                call.data[ATTR_REAR_ELEMENT],
            )
        )

    async def handle_start_steam(call: ServiceCall) -> None:
        client, oven_id = _client_for_device(hass, call.data[ATTR_DEVICE_ID])
        _validate_heating_elements(
            call.data[ATTR_TOP_ELEMENT],
            call.data[ATTR_BOTTOM_ELEMENT],
            call.data[ATTR_REAR_ELEMENT],
        )
        await _call_anova(
            client.start_steam(
                oven_id,
                call.data[ATTR_TEMPERATURE],
                call.data[ATTR_HUMIDITY],
                _duration_seconds(call.data[ATTR_DURATION]),
                call.data[ATTR_FAN_SPEED],
                call.data[ATTR_RACK_POSITION],
                call.data[ATTR_TOP_ELEMENT],
                call.data[ATTR_BOTTOM_ELEMENT],
                call.data[ATTR_REAR_ELEMENT],
            )
        )

    async def handle_start_sous_vide(call: ServiceCall) -> None:
        client, oven_id = _client_for_device(hass, call.data[ATTR_DEVICE_ID])
        await _call_anova(
            client.start_sous_vide(
                oven_id,
                call.data[ATTR_TEMPERATURE],
                _duration_seconds(call.data[ATTR_DURATION]),
                call.data[ATTR_FAN_SPEED],
                call.data[ATTR_RACK_POSITION],
            )
        )

    async def handle_stop(call: ServiceCall) -> None:
        client, oven_id = _client_for_device(hass, call.data[ATTR_DEVICE_ID])
        await _call_anova(client.stop_oven(oven_id))

    async def handle_set_temperature_unit(call: ServiceCall) -> None:
        client, oven_id = _client_for_device(hass, call.data[ATTR_DEVICE_ID])
        await _call_anova(client.set_temperature_unit(oven_id, call.data[ATTR_TEMPERATURE_UNIT]))

    if not hass.services.has_service(DOMAIN, SERVICE_START_ROAST):
        hass.services.async_register(DOMAIN, SERVICE_START_ROAST, handle_start_roast, schema=START_ROAST_SCHEMA)
        hass.services.async_register(DOMAIN, SERVICE_START_STEAM, handle_start_steam, schema=START_STEAM_SCHEMA)
        hass.services.async_register(DOMAIN, SERVICE_START_SOUS_VIDE, handle_start_sous_vide, schema=START_SOUS_VIDE_SCHEMA)
        hass.services.async_register(DOMAIN, SERVICE_STOP, handle_stop, schema=DEVICE_SCHEMA)
        hass.services.async_register(
            DOMAIN,
            SERVICE_SET_TEMPERATURE_UNIT,
            handle_set_temperature_unit,
            schema=SET_TEMPERATURE_UNIT_SCHEMA,
        )

    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    client = AnovaOvenClient(async_get_clientsession(hass), entry.data[CONF_TOKEN])
    client.load_devices(entry.data.get(CONF_DEVICES, []))
    entry.runtime_data = AnovaRuntime(client)
    hass.data[DOMAIN][entry.entry_id] = entry.runtime_data
    await client.async_start()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    runtime = hass.data[DOMAIN].pop(entry.entry_id, None)
    if runtime is not None:
        await runtime.client.async_stop()
    return unload_ok


def _client_for_device(hass: HomeAssistant, ha_device_id: str) -> tuple[AnovaOvenClient, str]:
    registry = dr.async_get(hass)
    device_entry = registry.async_get(ha_device_id)
    if device_entry is None:
        raise HomeAssistantError(f"Device {ha_device_id} was not found")
    oven_ids = [identifier for domain, identifier in device_entry.identifiers if domain == DOMAIN]
    if not oven_ids:
        raise HomeAssistantError(f"Device {ha_device_id} is not an Anova oven")
    oven_id = oven_ids[0]
    for runtime in hass.data.get(DOMAIN, {}).values():
        if oven_id in runtime.client.devices:
            return runtime.client, oven_id
    raise HomeAssistantError(f"Anova oven {oven_id} is not loaded")


def _duration_seconds(value: timedelta) -> int:
    return int(value.total_seconds())


def _validate_heating_elements(top: bool, bottom: bool, rear: bool) -> None:
    if top == bottom == rear:
        raise HomeAssistantError("Anova requires at least one, but not all, heating elements to be active")


async def _call_anova(awaitable: Any) -> None:
    try:
        await awaitable
    except AnovaApiError as err:
        raise HomeAssistantError(str(err)) from err
