from __future__ import annotations

from typing import Any

from homeassistant.components.climate import ClimateEntity, ClimateEntityFeature, HVACAction, HVACMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_TEMPERATURE as HA_ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import AnovaApiError, AnovaOvenClient
from .const import DOMAIN
from .entity import AnovaOvenEntity
from .models import AnovaOvenDevice
from .state import (
    HEAT_ELEMENT_MODES,
    dry_bulb_temperature,
    fan_speed,
    heat_element_mode,
    heating,
    humidity_setpoint,
    relative_humidity,
    running,
    target_temperature,
    wet_bulb_temperature,
)

FAN_MODES = ["0%", "25%", "50%", "75%", "100%"]
DEFAULT_TARGET_TEMPERATURE = 25.0
DEFAULT_TARGET_HUMIDITY = 0
DEFAULT_FAN_MODE = "75%"
DEFAULT_HEAT_MODE = "Rear"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    runtime = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(AnovaClimate(runtime.client, device) for device in runtime.client.devices.values())


class AnovaClimate(AnovaOvenEntity, ClimateEntity):
    _attr_name = None
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_min_temp = 25
    _attr_max_temp = 250
    _attr_target_temperature_step = 1
    _attr_min_humidity = 0
    _attr_max_humidity = 100
    _attr_target_humidity_step = 5
    _attr_hvac_modes = [HVACMode.OFF, HVACMode.HEAT]
    _attr_fan_modes = FAN_MODES
    _attr_preset_modes = list(HEAT_ELEMENT_MODES)
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.TARGET_HUMIDITY
        | ClimateEntityFeature.FAN_MODE
        | ClimateEntityFeature.PRESET_MODE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )

    def __init__(self, client: AnovaOvenClient, device: AnovaOvenDevice) -> None:
        super().__init__(client, device, "climate")
        self._target_temperature = target_temperature(device) or DEFAULT_TARGET_TEMPERATURE
        self._target_humidity = humidity_setpoint(device) or DEFAULT_TARGET_HUMIDITY
        self._fan_mode = DEFAULT_FAN_MODE
        self._preset_mode = DEFAULT_HEAT_MODE
        self._optimistic_hvac_mode: HVACMode | None = None

    @property
    def current_temperature(self) -> float | int | None:
        return dry_bulb_temperature(self.device) or wet_bulb_temperature(self.device)

    @property
    def target_temperature(self) -> float | int | None:
        return target_temperature(self.device) or self._target_temperature

    @property
    def current_humidity(self) -> float | int | None:
        return relative_humidity(self.device)

    @property
    def target_humidity(self) -> float | int | None:
        return humidity_setpoint(self.device) or self._target_humidity

    @property
    def hvac_mode(self) -> HVACMode:
        device_running = running(self.device)
        if device_running is True:
            return HVACMode.HEAT
        if device_running is False:
            return self._optimistic_hvac_mode or HVACMode.OFF
        return self._optimistic_hvac_mode or HVACMode.OFF

    @property
    def hvac_action(self) -> HVACAction:
        if self.hvac_mode == HVACMode.OFF:
            return HVACAction.OFF
        is_heating = heating(self.device)
        if is_heating:
            return HVACAction.HEATING
        return HVACAction.IDLE

    @property
    def fan_mode(self) -> str | None:
        speed = fan_speed(self.device)
        if isinstance(speed, int | float):
            mode = f"{int(speed)}%"
            if mode in FAN_MODES:
                return mode
        if isinstance(speed, str) and speed in FAN_MODES:
            return speed
        return self._fan_mode

    @property
    def preset_mode(self) -> str | None:
        return heat_element_mode(self.device) or self._preset_mode

    async def async_turn_on(self) -> None:
        await self._start()

    async def async_turn_off(self) -> None:
        try:
            await self.client.stop_oven(self.device.id)
        except AnovaApiError as err:
            raise HomeAssistantError(str(err)) from err
        self._optimistic_hvac_mode = HVACMode.OFF
        self.async_write_ha_state()

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        if hvac_mode == HVACMode.OFF:
            await self.async_turn_off()
            return
        if hvac_mode == HVACMode.HEAT:
            await self._start()
            return
        raise HomeAssistantError(f"Unsupported HVAC mode: {hvac_mode}")

    async def async_set_temperature(self, **kwargs: Any) -> None:
        if HA_ATTR_TEMPERATURE not in kwargs:
            return
        self._target_temperature = float(kwargs[HA_ATTR_TEMPERATURE])
        await self._restart_if_running()

    async def async_set_humidity(self, humidity: int) -> None:
        self._target_humidity = int(humidity)
        await self._restart_if_running()

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        if fan_mode not in FAN_MODES:
            raise HomeAssistantError(f"Unsupported fan mode: {fan_mode}")
        self._fan_mode = fan_mode
        await self._restart_if_running()

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        if preset_mode not in HEAT_ELEMENT_MODES:
            raise HomeAssistantError(f"Unsupported heat mode: {preset_mode}")
        self._preset_mode = preset_mode
        await self._restart_if_running()

    async def _restart_if_running(self) -> None:
        if self.hvac_mode == HVACMode.HEAT:
            await self._start()
            return
        self.async_write_ha_state()

    async def _start(self) -> None:
        top, bottom, rear = HEAT_ELEMENT_MODES[self.preset_mode or DEFAULT_HEAT_MODE]
        try:
            await self.client.start_manual(
                self.device.id,
                float(self.target_temperature or DEFAULT_TARGET_TEMPERATURE),
                int(self.target_humidity or DEFAULT_TARGET_HUMIDITY),
                _fan_speed_from_mode(self.fan_mode or DEFAULT_FAN_MODE),
                top_element=top,
                bottom_element=bottom,
                rear_element=rear,
            )
        except AnovaApiError as err:
            raise HomeAssistantError(str(err)) from err
        self._optimistic_hvac_mode = HVACMode.HEAT
        self.async_write_ha_state()

    @callback
    def _handle_update(self) -> None:
        self._optimistic_hvac_mode = None
        super()._handle_update()


def _fan_speed_from_mode(fan_mode: str) -> int:
    return int(fan_mode.removesuffix("%"))

