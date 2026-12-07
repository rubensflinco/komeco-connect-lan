"""Data update coordinator for Komeco Connect LAN (100% local network)."""

from __future__ import annotations

import logging
from time import monotonic
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_DEVICE_ID,
    CONF_DEVICE_NAME,
    CONF_DEVICE_TYPE,
    CONNECTION_MODE_LAN,
    DEFAULT_SCAN_INTERVAL,
    DEVICE_TYPE_GAS_HEATER,
    DOMAIN,
)
from .lan import KomecoLanClient, KomecoLanError

_LOGGER = logging.getLogger(__name__)
COMMAND_OVERRIDE_SECONDS = 180.0


class KomecoDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator for 100% LAN polling and command dispatch."""

    def __init__(
        self,
        *,
        hass: HomeAssistant,
        entry: ConfigEntry,
        lan: KomecoLanClient | None = None,
    ) -> None:
        interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=interval,
        )
        self.entry = entry
        self.lan = lan
        self._command_overrides: dict[str, tuple[Any, float]] = {}

    @property
    def connection_mode(self) -> str:
        """Return configured transport (always LAN)."""
        return CONNECTION_MODE_LAN

    async def _async_update_data(self) -> dict[str, Any]:
        if self.lan is None:
            raise UpdateFailed("LAN host is not configured")

        _LOGGER.debug(
            "Coordinator LAN polling started entry_id=%s host=%s:%s",
            self.entry.entry_id,
            self.lan.host,
            self.lan.port,
        )
        try:
            data = await self.lan.async_fetch_state()
        except KomecoLanError as err:
            _LOGGER.debug("LAN fetch failed err=%s", err)
            raise UpdateFailed(f"LAN unavailable: {err}") from err

        previous = self.data if isinstance(self.data, dict) else {}
        data = self._merge_with_previous(data, previous)
        if not data.get("device"):
            data["device"] = {
                "deviceId": self.entry.data.get(CONF_DEVICE_ID, f"lan_{self.lan.host}"),
                "name": self.entry.data.get(CONF_DEVICE_NAME, "Aquecedor a Gas Komeco"),
                "deviceType": self.entry.data.get(CONF_DEVICE_TYPE, DEVICE_TYPE_GAS_HEATER),
            }
        self._apply_command_overrides(data)
        _LOGGER.debug(
            "Coordinator LAN update complete temp=%s detail=%s",
            data.get("current_temperature"),
            data.get("transport_detail"),
        )
        return data

    @staticmethod
    def _merge_with_previous(data: dict[str, Any], previous: dict[str, Any]) -> dict[str, Any]:
        previous_values = previous.get("command_values", {})
        new_values = data.get("command_values", {})
        if isinstance(previous_values, dict) and isinstance(new_values, dict):
            for key, old_value in previous_values.items():
                if new_values.get(key) is None and old_value is not None:
                    new_values[key] = old_value
        if data.get("current_temperature") is None and previous.get("current_temperature") is not None:
            data["current_temperature"] = previous.get("current_temperature")
        if data.get("last_command_at") is None and previous.get("last_command_at") is not None:
            data["last_command_at"] = previous.get("last_command_at")
        if not data.get("latest_usage") and previous.get("latest_usage"):
            data["latest_usage"] = previous.get("latest_usage")
        for usage_key in ("today_usage", "month_usage"):
            if not data.get(usage_key) and previous.get(usage_key):
                data[usage_key] = previous.get(usage_key)
        return data

    async def async_send_command(self, payload: dict[str, Any]) -> None:
        """Send device command over LAN and refresh data."""
        if self.lan is None:
            raise UpdateFailed("LAN host is not configured")

        _LOGGER.debug("Coordinator sending LAN command payload=%s", payload)
        try:
            await self.lan.async_send_command(payload)
        except KomecoLanError as err:
            _LOGGER.debug("LAN command failed err=%s", err)
            raise UpdateFailed(f"LAN unavailable: {err}") from err

        if isinstance(self.data, dict):
            merged = dict(self.data)
            command_values = dict(merged.get("command_values", {}))
            for key in ("switch", "temp_set", "zero_cold_water_mode", "zero_cold_water_mode_status"):
                if key in payload:
                    command_values[key] = payload[key]
            merged["command_values"] = command_values
            merged["transport"] = "lan"
            merged["transport_detail"] = "lan"
            self.async_set_updated_data(merged)
        self._set_command_overrides(payload)

        await self.async_request_refresh()
        _LOGGER.debug("Coordinator LAN command flow complete payload=%s", payload)

    def _set_command_overrides(self, payload: dict[str, Any]) -> None:
        expires_at = monotonic() + COMMAND_OVERRIDE_SECONDS
        for key in ("switch", "temp_set", "zero_cold_water_mode", "zero_cold_water_mode_status"):
            if key in payload:
                self._command_overrides[key] = (payload[key], expires_at)
                _LOGGER.debug("Applied override key=%s value=%s", key, payload[key])

    def _apply_command_overrides(self, data: dict[str, Any]) -> None:
        now = monotonic()
        values = data.get("command_values")
        if not isinstance(values, dict):
            values = {}
            data["command_values"] = values

        for key, (override, expires_at) in list(self._command_overrides.items()):
            if expires_at <= now:
                self._command_overrides.pop(key, None)
                _LOGGER.debug("Expired override key=%s", key)
                continue

            polled_value = values.get(key)
            if polled_value == override:
                self._command_overrides.pop(key, None)
                _LOGGER.debug("Override converged key=%s value=%s", key, override)
                continue

            values[key] = override
            if key == "temp_set":
                current_temp = data.get("current_temperature")
                if current_temp is None or current_temp == polled_value:
                    data["current_temperature"] = override
