"""Komeco Connect LAN integration (100% local network, no cloud dependency)."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_LAN_HOST,
    CONF_LAN_PORT,
    CONF_LAN_SSL,
    DEFAULT_LAN_PORT,
    DOMAIN,
    PLATFORMS,
)
from .coordinator import KomecoDataUpdateCoordinator
from .lan import KomecoLanClient, async_discover_lan_hosts
from .presets import KomecoPresetStore

KomecoConfigEntry = ConfigEntry
_LOGGER = logging.getLogger(__name__)


def _build_lan_client(hass: HomeAssistant, entry: KomecoConfigEntry) -> KomecoLanClient | None:
    host = (entry.options.get(CONF_LAN_HOST) or entry.data.get(CONF_LAN_HOST) or "").strip()
    if not host:
        return None
    session = async_get_clientsession(hass)
    port = int(
        entry.options.get(CONF_LAN_PORT, entry.data.get(CONF_LAN_PORT, DEFAULT_LAN_PORT))
        or DEFAULT_LAN_PORT
    )
    use_ssl = bool(entry.options.get(CONF_LAN_SSL, entry.data.get(CONF_LAN_SSL, False)))
    return KomecoLanClient(session=session, host=host, port=port, use_ssl=use_ssl)


async def async_setup_entry(hass: HomeAssistant, entry: KomecoConfigEntry) -> bool:
    """Set up Komeco Connect LAN from a config entry."""
    _LOGGER.debug("Setting up Komeco LAN entry_id=%s", entry.entry_id)
    hass.data.setdefault(DOMAIN, {})

    lan = _build_lan_client(hass, entry)
    coordinator = KomecoDataUpdateCoordinator(hass=hass, entry=entry, lan=lan)
    await coordinator.async_config_entry_first_refresh()
    _LOGGER.debug(
        "Initial LAN refresh completed for entry_id=%s lan_host=%s",
        entry.entry_id,
        lan.host if lan else None,
    )

    hass.data[DOMAIN][entry.entry_id] = {
        "lan": lan,
        "coordinator": coordinator,
        "presets": KomecoPresetStore(hass, entry),
    }

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    if not hass.services.has_service(DOMAIN, "probe_lan"):
        hass.services.async_register(DOMAIN, "probe_lan", _async_service_probe_lan)
    if not hass.services.has_service(DOMAIN, "discover_lan"):
        hass.services.async_register(DOMAIN, "discover_lan", _async_service_discover_lan)

    return True


async def _async_update_listener(hass: HomeAssistant, entry: KomecoConfigEntry) -> None:
    """Reload when options change (LAN host/port/SSL)."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: KomecoConfigEntry) -> bool:
    """Unload a config entry."""
    _LOGGER.debug("Unloading Komeco LAN entry_id=%s", entry.entry_id)
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        if not hass.data[DOMAIN]:
            hass.data.pop(DOMAIN)
            if hass.services.has_service(DOMAIN, "probe_lan"):
                hass.services.async_remove(DOMAIN, "probe_lan")
            if hass.services.has_service(DOMAIN, "discover_lan"):
                hass.services.async_remove(DOMAIN, "discover_lan")
    _LOGGER.debug("Unload finished for entry_id=%s unload_ok=%s", entry.entry_id, unload_ok)
    return unload_ok


async def _async_service_probe_lan(call: ServiceCall) -> None:
    """Probe the configured LAN host for the local protocol."""
    hass = call.hass
    entry_id = call.data.get("entry_id")
    if entry_id and entry_id in hass.data.get(DOMAIN, {}):
        targets = [hass.data[DOMAIN][entry_id]]
    else:
        targets = list(hass.data.get(DOMAIN, {}).values())

    for bucket in targets:
        lan: KomecoLanClient | None = bucket.get("lan")
        coordinator: KomecoDataUpdateCoordinator = bucket["coordinator"]
        if lan is None:
            _LOGGER.warning("probe_lan skipped: no lan_host configured for entry %s", coordinator.entry.entry_id)
            continue
        result = await lan.async_probe()
        _LOGGER.info("probe_lan entry=%s result=%s", coordinator.entry.entry_id, result)
        if isinstance(coordinator.data, dict):
            merged = dict(coordinator.data)
            merged["lan_probe"] = result
            coordinator.async_set_updated_data(merged)


async def _async_service_discover_lan(call: ServiceCall) -> None:
    """Scan the local /24 for open probe ports (diagnostic helper)."""
    hass = call.hass
    session = async_get_clientsession(hass)
    network = call.data.get("network")
    hits = await async_discover_lan_hosts(session, network=network)
    _LOGGER.info("discover_lan network=%s hits=%s", network or "auto", hits)
    for bucket in hass.data.get(DOMAIN, {}).values():
        coordinator: KomecoDataUpdateCoordinator = bucket["coordinator"]
        if isinstance(coordinator.data, dict):
            merged = dict(coordinator.data)
            merged["lan_discovery"] = hits
            coordinator.async_set_updated_data(merged)
        break
