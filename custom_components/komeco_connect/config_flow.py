"""Config flow for Komeco Connect LAN (100% local network)."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_CONNECTION_MODE,
    CONF_DEVICE_ID,
    CONF_DEVICE_NAME,
    CONF_DEVICE_TYPE,
    CONF_LAN_HOST,
    CONF_LAN_PORT,
    CONF_LAN_SSL,
    CONNECTION_MODE_LAN,
    DEFAULT_CONNECTION_MODE,
    DEFAULT_LAN_PORT,
    DEVICE_TYPE_GAS_HEATER,
    DEVICE_TYPE_LABELS,
    DOMAIN,
    SUPPORTED_DEVICE_TYPES,
)
from .lan import KomecoLanClient, KomecoLanError

_LOGGER = logging.getLogger(__name__)


class KomecoConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a 100% LAN config flow for Komeco Connect LAN."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow handler."""
        return KomecoOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Handle the user step (LAN host/port/device type)."""
        errors: dict[str, str] = {}

        supported_choices = {
            dt_id: DEVICE_TYPE_LABELS.get(dt_id, f"Device {dt_id}")
            for dt_id in sorted(SUPPORTED_DEVICE_TYPES)
        }

        if user_input is not None:
            host = str(user_input.get(CONF_LAN_HOST) or "").strip()
            port = int(user_input.get(CONF_LAN_PORT) or DEFAULT_LAN_PORT)
            use_ssl = bool(user_input.get(CONF_LAN_SSL, False))
            device_type = int(user_input.get(CONF_DEVICE_TYPE, DEVICE_TYPE_GAS_HEATER))
            device_name = str(user_input.get(CONF_DEVICE_NAME) or "").strip() or "Aquecedor a Gas Komeco"

            if not host:
                errors[CONF_LAN_HOST] = "lan_host_required"
            else:
                session = async_get_clientsession(self.hass)
                client = KomecoLanClient(session, host=host, port=port, use_ssl=use_ssl)
                try:
                    reachable = await client.async_reachable()
                except KomecoLanError:
                    reachable = False
                if not reachable:
                    errors["base"] = "lan_unreachable"
                    _LOGGER.debug(
                        "Config flow LAN probe failed host=%s port=%s probe=%s",
                        host,
                        port,
                        client.last_probe,
                    )

            if not errors:
                unique_id = f"lan_{host}_{port}"
                await self.async_set_unique_id(unique_id)
                self._abort_if_unique_id_configured()

                data = {
                    CONF_DEVICE_ID: unique_id,
                    CONF_DEVICE_NAME: device_name,
                    CONF_DEVICE_TYPE: device_type,
                    CONF_LAN_HOST: host,
                    CONF_LAN_PORT: port,
                    CONF_LAN_SSL: use_ssl,
                }
                options = {
                    CONF_CONNECTION_MODE: DEFAULT_CONNECTION_MODE,
                    CONF_LAN_HOST: host,
                    CONF_LAN_PORT: port,
                    CONF_LAN_SSL: use_ssl,
                }
                return self.async_create_entry(
                    title=device_name,
                    data=data,
                    options=options,
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_LAN_HOST): str,
                vol.Optional(CONF_LAN_PORT, default=DEFAULT_LAN_PORT): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=65535)
                ),
                vol.Optional(CONF_LAN_SSL, default=False): bool,
                vol.Optional(CONF_DEVICE_NAME, default="Aquecedor a Gas Komeco"): str,
                vol.Required(CONF_DEVICE_TYPE, default=DEVICE_TYPE_GAS_HEATER): vol.In(supported_choices),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)


class KomecoOptionsFlow(OptionsFlow):
    """Handle Komeco Connect LAN options."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        """Manage LAN host, port, and SSL."""
        errors: dict[str, str] = {}
        current = self.config_entry.options
        data = self.config_entry.data

        if user_input is not None:
            host = str(user_input.get(CONF_LAN_HOST) or "").strip()
            port = int(user_input.get(CONF_LAN_PORT) or DEFAULT_LAN_PORT)
            use_ssl = bool(user_input.get(CONF_LAN_SSL, False))

            if not host:
                errors[CONF_LAN_HOST] = "lan_host_required"
            else:
                session = async_get_clientsession(self.hass)
                client = KomecoLanClient(session, host=host, port=port, use_ssl=use_ssl)
                try:
                    reachable = await client.async_reachable()
                except KomecoLanError:
                    reachable = False
                if not reachable:
                    errors["base"] = "lan_unreachable"
                    _LOGGER.debug(
                        "Options LAN probe failed host=%s port=%s probe=%s",
                        host,
                        port,
                        client.last_probe,
                    )

            if not errors:
                return self.async_create_entry(
                    title="",
                    data={
                        CONF_CONNECTION_MODE: CONNECTION_MODE_LAN,
                        CONF_LAN_HOST: host,
                        CONF_LAN_PORT: port,
                        CONF_LAN_SSL: use_ssl,
                    },
                )

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_LAN_HOST,
                    default=current.get(CONF_LAN_HOST, data.get(CONF_LAN_HOST, "")),
                ): str,
                vol.Optional(
                    CONF_LAN_PORT,
                    default=int(
                        current.get(CONF_LAN_PORT, data.get(CONF_LAN_PORT, DEFAULT_LAN_PORT))
                        or DEFAULT_LAN_PORT
                    ),
                ): vol.All(vol.Coerce(int), vol.Range(min=1, max=65535)),
                vol.Optional(
                    CONF_LAN_SSL,
                    default=bool(current.get(CONF_LAN_SSL, data.get(CONF_LAN_SSL, False))),
                ): bool,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
