from __future__ import annotations

import asyncio
import hashlib
import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import AnovaAuthError, AnovaCannotConnect, AnovaOvenClient
from .const import ANOVA_PAT_DOCS_URL, CONF_DEVICES, CONF_TOKEN, DOMAIN, NAME

_LOGGER = logging.getLogger(__name__)


class AnovaPrecisionOvenConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> config_entries.ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            token = str(user_input[CONF_TOKEN]).strip()
            if not token.startswith("anova-"):
                errors["base"] = "invalid_token"
            else:
                try:
                    devices = await self._async_validate_token(token)
                except AnovaAuthError:
                    errors["base"] = "invalid_auth"
                except AnovaCannotConnect:
                    errors["base"] = "cannot_connect"
                except asyncio.TimeoutError:
                    errors["base"] = "timeout"
                except Exception:
                    _LOGGER.exception("Unexpected Anova config flow error")
                    errors["base"] = "unknown"
                else:
                    ovens = [device for device in devices if device["device_type"] == "oven_v2"]
                    if not ovens:
                        errors["base"] = "no_supported_devices"
                    else:
                        unique_id = _devices_unique_id(ovens)
                        await self.async_set_unique_id(unique_id)
                        self._abort_if_unique_id_configured(
                            updates={
                                CONF_TOKEN: token,
                                CONF_DEVICES: ovens,
                            }
                        )
                        title = ovens[0]["name"] if len(ovens) == 1 else NAME
                        return self.async_create_entry(
                            title=title,
                            data={
                                CONF_TOKEN: token,
                                CONF_DEVICES: ovens,
                            },
                        )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_TOKEN): selector.TextSelector(
                        selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                    )
                }
            ),
            errors=errors,
            description_placeholders={"docs_url": ANOVA_PAT_DOCS_URL},
        )

    async def _async_validate_token(self, token: str) -> list[dict[str, Any]]:
        client = AnovaOvenClient(async_get_clientsession(self.hass), token)
        try:
            await client.async_start()
            await client.async_wait_for_devices(10)
            return [device.as_config() for device in client.devices.values()]
        finally:
            await client.async_stop()


def _devices_unique_id(devices: list[dict[str, Any]]) -> str:
    device_ids = ",".join(sorted(str(device["id"]) for device in devices))
    return hashlib.sha256(device_ids.encode()).hexdigest()

