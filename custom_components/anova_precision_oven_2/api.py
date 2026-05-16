from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlencode

from aiohttp import ClientError, ClientSession, ClientWebSocketResponse, WSServerHandshakeError, WSMsgType

from .const import API_ENDPOINT, API_SUPPORTED_ACCESSORIES
from .models import AnovaOvenDevice
from .state import deep_merge, first_path

_LOGGER = logging.getLogger(__name__)

UpdateListener = Callable[[], None]


class AnovaApiError(Exception):
    pass


class AnovaCannotConnect(AnovaApiError):
    pass


class AnovaAuthError(AnovaApiError):
    pass


class AnovaDeviceNotFound(AnovaApiError):
    pass


class AnovaUnsupportedDevice(AnovaApiError):
    pass


class AnovaOvenClient:
    def __init__(self, session: ClientSession, token: str, logger: logging.Logger | None = None) -> None:
        self.devices: dict[str, AnovaOvenDevice] = {}
        self._session = session
        self._token = token
        self._logger = logger or _LOGGER
        self._ws: ClientWebSocketResponse | None = None
        self._listen_task: asyncio.Task[None] | None = None
        self._listeners: set[UpdateListener] = set()
        self._pending: dict[str, asyncio.Future[dict[str, Any]]] = {}
        self._closing = False
        self._connected_event = asyncio.Event()
        self._devices_event = asyncio.Event()
        self._error_event = asyncio.Event()
        self._last_error: AnovaApiError | None = None

    @property
    def connected(self) -> bool:
        return self._ws is not None and not self._ws.closed

    def load_devices(self, devices: list[dict[str, Any]]) -> None:
        for item in devices:
            device = AnovaOvenDevice.from_config(item)
            self.devices[device.id] = device
        if self.devices:
            self._devices_event.set()

    def async_add_listener(self, listener: UpdateListener) -> Callable[[], None]:
        self._listeners.add(listener)

        def remove() -> None:
            self._listeners.discard(listener)

        return remove

    async def async_start(self) -> None:
        if self._listen_task is not None and not self._listen_task.done():
            return
        self._closing = False
        self._last_error = None
        self._error_event.clear()
        self._listen_task = asyncio.create_task(self._run())

    async def async_wait_for_devices(self, timeout: float) -> None:
        devices_task = asyncio.create_task(self._devices_event.wait())
        error_task = asyncio.create_task(self._error_event.wait())
        try:
            done, pending = await asyncio.wait(
                {devices_task, error_task},
                timeout=timeout,
                return_when=asyncio.FIRST_COMPLETED,
            )
            if not done:
                raise asyncio.TimeoutError
            if error_task in done and self._last_error is not None:
                raise self._last_error
        finally:
            for task in (devices_task, error_task):
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task

    async def async_stop(self) -> None:
        self._closing = True
        if self._listen_task is not None:
            self._listen_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._listen_task
            self._listen_task = None
        await self._close_ws()
        self._set_available(False)

    async def async_send_command(self, command: dict[str, Any], wait_for_response: bool = False) -> dict[str, Any] | None:
        await self._ensure_connected()
        request_id = command.setdefault("requestId", str(uuid.uuid4()))
        future: asyncio.Future[dict[str, Any]] | None = None
        if wait_for_response:
            future = asyncio.get_running_loop().create_future()
            self._pending[request_id] = future
        assert self._ws is not None
        await self._ws.send_str(json.dumps(command))
        if future is None:
            return None
        try:
            return await asyncio.wait_for(future, 10)
        finally:
            self._pending.pop(request_id, None)

    async def stop_oven(self, device_id: str) -> None:
        self._ensure_oven_v2(device_id)
        await self.async_send_command(
            {
                "command": "CMD_APO_STOP",
                "payload": {
                    "id": device_id,
                    "type": "CMD_APO_STOP",
                },
            }
        )

    async def set_temperature_unit(self, device_id: str, unit: str) -> None:
        self._ensure_oven_v2(device_id)
        await self.async_send_command(
            {
                "command": "CMD_APO_SET_TEMPERATURE_UNIT",
                "payload": {
                    "id": device_id,
                    "payload": {
                        "temperatureUnit": unit,
                    },
                    "type": "CMD_APO_SET_TEMPERATURE_UNIT",
                },
            }
        )

    async def start_roast(
        self,
        device_id: str,
        temperature: float,
        duration: int,
        fan_speed: int = 75,
        rack_position: int = 3,
        top_element: bool = False,
        bottom_element: bool = True,
        rear_element: bool = True,
    ) -> None:
        await self._start_cook(
            device_id=device_id,
            title="Roast",
            temperature=temperature,
            duration=duration,
            temperature_mode="dry",
            fan_speed=fan_speed,
            rack_position=rack_position,
            top_element=top_element,
            bottom_element=bottom_element,
            rear_element=rear_element,
        )

    async def start_manual(
        self,
        device_id: str,
        temperature: float,
        humidity: int = 0,
        fan_speed: int = 75,
        rack_position: int = 3,
        top_element: bool = False,
        bottom_element: bool = False,
        rear_element: bool = True,
    ) -> None:
        steam: dict[str, Any] = {
            "mode": "idle",
        }
        title = "Manual"
        if humidity > 0:
            title = "Manual Steam"
            steam = {
                "mode": "relative-humidity",
                "relativeHumidity": {
                    "setpoint": humidity,
                },
            }
        await self._start_cook(
            device_id=device_id,
            title=title,
            temperature=temperature,
            duration=None,
            temperature_mode="dry",
            fan_speed=fan_speed,
            rack_position=rack_position,
            top_element=top_element,
            bottom_element=bottom_element,
            rear_element=rear_element,
            steam=steam,
        )

    async def start_steam(
        self,
        device_id: str,
        temperature: float,
        humidity: int,
        duration: int | None,
        fan_speed: int = 100,
        rack_position: int = 3,
        top_element: bool = False,
        bottom_element: bool = True,
        rear_element: bool = True,
    ) -> None:
        await self._start_cook(
            device_id=device_id,
            title="Steam",
            temperature=temperature,
            duration=duration,
            temperature_mode="dry",
            fan_speed=fan_speed,
            rack_position=rack_position,
            top_element=top_element,
            bottom_element=bottom_element,
            rear_element=rear_element,
            steam={
                "mode": "relative-humidity",
                "relativeHumidity": {
                    "setpoint": humidity,
                },
            },
        )

    async def start_sous_vide(
        self,
        device_id: str,
        temperature: float,
        duration: int,
        fan_speed: int = 100,
        rack_position: int = 3,
    ) -> None:
        await self._start_cook(
            device_id=device_id,
            title="Sous Vide",
            temperature=temperature,
            duration=duration,
            temperature_mode="wet",
            fan_speed=fan_speed,
            rack_position=rack_position,
            top_element=False,
            bottom_element=False,
            rear_element=True,
            steam={
                "mode": "relative-humidity",
                "relativeHumidity": {
                    "setpoint": 100,
                },
            },
        )

    async def _start_cook(
        self,
        *,
        device_id: str,
        title: str,
        temperature: float,
        duration: int,
        temperature_mode: str,
        fan_speed: int,
        rack_position: int,
        top_element: bool,
        bottom_element: bool,
        rear_element: bool,
        steam: dict[str, Any] | None = None,
    ) -> None:
        device = self._ensure_oven_v2(device_id)
        action: dict[str, Any] = {
            "type": "cook",
            "fan": {
                "speed": fan_speed,
            },
            "heatingElements": {
                "top": {
                    "on": top_element,
                },
                "bottom": {
                    "on": bottom_element,
                },
                "rear": {
                    "on": rear_element,
                },
            },
            "exhaustVent": {
                "state": "closed",
            },
            "temperatureBulbs": {
                "mode": temperature_mode,
                temperature_mode: {
                    "setpoint": {
                        "celsius": temperature,
                    },
                },
            },
        }
        exit_conditions: dict[str, Any] = {}
        if duration is not None:
            action["timer"] = {
                "initial": duration,
            }
            exit_conditions = {
                "nodes.timer.mode": {
                    "=": "completed",
                },
            }
        if steam is not None:
            action["steamGenerators"] = steam
        stage_id = str(uuid.uuid4())
        cook_id = str(uuid.uuid4())
        await self.async_send_command(
            {
                "command": "CMD_APO_START",
                "payload": {
                    "id": device_id,
                    "payload": {
                        "stages": [
                            {
                                "id": stage_id,
                                "do": action,
                                "exit": {
                                    "conditions": {
                                        "and": exit_conditions,
                                    },
                                },
                                "entry": {
                                    "conditions": {
                                        "and": {},
                                    },
                                },
                                "title": title,
                                "description": "",
                                "rackPosition": rack_position,
                            },
                        ],
                        "cookId": cook_id,
                        "cookerId": device_id,
                        "cookableId": "",
                        "title": title,
                        "type": device.device_type,
                        "originSource": "api",
                        "cookableType": "manual",
                    },
                    "type": "CMD_APO_START",
                },
            }
        )

    async def _run(self) -> None:
        reconnect_delay = 5
        while not self._closing:
            try:
                await self._connect()
                reconnect_delay = 5
                await self._listen()
            except AnovaAuthError:
                self._logger.warning("Anova authentication failed")
                self._last_error = AnovaAuthError()
                self._error_event.set()
                self._set_available(False)
                return
            except (AnovaCannotConnect, asyncio.TimeoutError, ClientError, OSError, json.JSONDecodeError) as err:
                self._last_error = AnovaCannotConnect(str(err))
                self._error_event.set()
                self._logger.warning("Anova connection failed: %s", err)
            finally:
                await self._close_ws()
                self._connected_event.clear()
                self._set_available(False)
            if not self._closing:
                await asyncio.sleep(reconnect_delay)
                reconnect_delay = min(reconnect_delay * 2, 60)

    async def _connect(self) -> None:
        params = urlencode({"token": self._token, "supportedAccessories": API_SUPPORTED_ACCESSORIES})
        try:
            self._ws = await self._session.ws_connect(f"{API_ENDPOINT}?{params}", heartbeat=30)
        except WSServerHandshakeError as err:
            if err.status in {401, 403}:
                raise AnovaAuthError from err
            raise AnovaCannotConnect from err
        self._connected_event.set()

    async def _listen(self) -> None:
        assert self._ws is not None
        async for message in self._ws:
            if message.type == WSMsgType.TEXT:
                self._handle_message(json.loads(message.data))
            elif message.type in {WSMsgType.CLOSE, WSMsgType.CLOSED, WSMsgType.ERROR}:
                break

    def _handle_message(self, data: dict[str, Any]) -> None:
        request_id = data.get("requestId")
        if isinstance(request_id, str) and request_id in self._pending and not self._pending[request_id].done():
            self._pending[request_id].set_result(data)
        command = str(data.get("command") or "")
        payload = data.get("payload")
        if command == "EVENT_APO_WIFI_LIST" and isinstance(payload, list):
            for item in payload:
                if isinstance(item, dict) and "cookerId" in item:
                    self._upsert_device(item)
            self._devices_event.set()
            self._notify_listeners()
            return
        if not isinstance(payload, dict):
            return
        device_id = self._extract_device_id(payload)
        if device_id is None and len(self.devices) == 1 and command.startswith(("EVENT_APO", "CMD_APO", "RESPONSE")):
            device_id = next(iter(self.devices))
        if device_id is None or device_id not in self.devices:
            return
        device = self.devices[device_id]
        update = dict(payload)
        update["_last_command"] = command
        update["_last_message"] = data
        deep_merge(device.state, update)
        device.available = True
        device.last_seen = datetime.now(UTC)
        self._notify_listeners()

    def _upsert_device(self, data: dict[str, Any]) -> None:
        incoming = AnovaOvenDevice.from_api(data)
        if incoming.id in self.devices:
            device = self.devices[incoming.id]
            device.name = incoming.name
            device.device_type = incoming.device_type
            device.paired_at = incoming.paired_at
            device.available = True
        else:
            self.devices[incoming.id] = incoming
        self.devices[incoming.id].last_seen = datetime.now(UTC)

    def _extract_device_id(self, payload: dict[str, Any]) -> str | None:
        value = first_path(payload, ("cookerId", "deviceId", "id", "payload.cookerId", "payload.deviceId", "payload.id"))
        if isinstance(value, str):
            return value
        return None

    async def _ensure_connected(self) -> None:
        if self.connected:
            return
        await self.async_start()
        with contextlib.suppress(asyncio.TimeoutError):
            await asyncio.wait_for(self._connected_event.wait(), 10)
        if not self.connected:
            raise AnovaCannotConnect("Not connected to Anova")

    def _ensure_oven_v2(self, device_id: str) -> AnovaOvenDevice:
        device = self.devices.get(device_id)
        if device is None:
            raise AnovaDeviceNotFound(device_id)
        if device.device_type != "oven_v2":
            raise AnovaUnsupportedDevice(f"{device.name} is {device.device_type}, not oven_v2")
        return device

    def _set_available(self, available: bool) -> None:
        changed = False
        for device in self.devices.values():
            if device.available != available:
                device.available = available
                changed = True
        if changed:
            self._notify_listeners()

    def _notify_listeners(self) -> None:
        for listener in list(self._listeners):
            listener()

    async def _close_ws(self) -> None:
        if self._ws is not None and not self._ws.closed:
            await self._ws.close()
        self._ws = None
