"""Sensor entities for Komeco."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTemperature, UnitOfVolume, UnitOfVolumeFlowRate
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.restore_state import RestoreEntity
import homeassistant.util.dt as dt_util

from .const import DOMAIN
from .entity import KomecoEntity

_SHADOW_SENSOR_ICONS: dict[str, str] = {
    "error_code": "mdi:alert-circle-outline",
    "mode": "mdi:tune-variant",
    "temp_current_input": "mdi:thermometer-chevron-down",
    "temp_current_output": "mdi:thermometer-chevron-up",
    "water_flow_current": "mdi:waves-arrow-right",
    "water_productivity": "mdi:water-pump",
}

_SHADOW_SENSOR_NAMES: dict[str, str] = {
    "error_code": "Error Code",
    "mode": "Device Mode Code",
    "temp_current_input": "Water Inlet Temperature",
    "temp_current_output": "Water Outlet Temperature",
    "water_flow_current": "Water Flow Current",
    "water_productivity": "Water Productivity",
}

# Shadow telemetry keys that are never surfaced as auto-generated sensors. The
# raw ``consumption_gas``/``consumption_water`` shadow fields are vestigial: the
# official app never reads them (they only appear in its mock data) and live
# devices report a constant ``1``. Real consumption comes from the getDataset /
# getGasHeaterUse dataset endpoints instead.
_SHADOW_SENSOR_EXCLUDED: set[str] = {
    "switch",
    "temp_set",
    "zero_cold_water_mode",
    "zero_cold_water_mode_status",
    "connected",
    "consumption_gas",
    "consumption_water",
    "state_antifreeze",
    "state_flame",
    "state_motor",
    "state_water",
}

_SHADOW_SENSOR_UNITS: dict[str, str] = {
    "temp_current_input": UnitOfTemperature.CELSIUS,
    "temp_current_output": UnitOfTemperature.CELSIUS,
    # Live shadow reports a dimensionless integer; field tests show ~5 during a
    # shower which matches L/min on KO-series heaters (not the daily dataset).
    "water_flow_current": UnitOfVolumeFlowRate.LITERS_PER_MINUTE,
}

_SHADOW_SENSOR_DEVICE_CLASS: dict[str, SensorDeviceClass] = {
    "temp_current_input": SensorDeviceClass.TEMPERATURE,
    "temp_current_output": SensorDeviceClass.TEMPERATURE,
    "water_flow_current": SensorDeviceClass.VOLUME_FLOW_RATE,
}

_SHADOW_SENSOR_STATE_CLASS: dict[str, SensorStateClass] = {
    "water_flow_current": SensorStateClass.MEASUREMENT,
}

# Fallback m³ gas per liter of water when month dataset ratio is unavailable.
# Observed on RuGiu KO 38D: ~3.16 m³ / 1718 L ≈ 0.00184.
_DEFAULT_GAS_M3_PER_LITER = 0.00184
_LIVE_TICK_SECONDS = 5
_LIVE_MAX_GAP_SECONDS = 120


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Komeco sensor entities."""
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    entities: list[SensorEntity] = [
        KomecoLastCommandSensor(coordinator),
        KomecoShadowTimestampSensor(coordinator),
        KomecoTransportSensor(coordinator),
    ]

    reported = coordinator.data.get("shadow_reported", {})
    if isinstance(reported, dict):
        for key, value in reported.items():
            if key in _SHADOW_SENSOR_EXCLUDED or isinstance(value, bool):
                continue
            entities.append(KomecoShadowValueSensor(coordinator, key))

    entities.extend(
        [
            KomecoUsageConsumptionSensor(
                coordinator,
                key="gas_consumption_m3_s",
                name="Last Use Gas Consumption",
                icon="mdi:fire",
                unit=UnitOfVolume.CUBIC_METERS,
            ),
            KomecoUsageConsumptionSensor(
                coordinator,
                key="water_L_s",
                name="Last Use Water Consumption",
                icon="mdi:water",
                unit=UnitOfVolume.LITERS,
            ),
        ]
    )

    for period, period_label in (("today", "Today"), ("month", "This Month")):
        entities.extend(
            [
                KomecoPeriodUsageSensor(
                    coordinator,
                    period=period,
                    metric="gas_consumption_m3",
                    name=f"{period_label} Gas Consumption",
                    icon="mdi:fire",
                    unit=UnitOfVolume.CUBIC_METERS,
                    device_class=SensorDeviceClass.GAS,
                ),
                KomecoPeriodUsageSensor(
                    coordinator,
                    period=period,
                    metric="water_l",
                    name=f"{period_label} Water Consumption",
                    icon="mdi:water",
                    unit=UnitOfVolume.LITERS,
                    device_class=SensorDeviceClass.WATER,
                ),
            ]
        )

    # Live totals for Energy dashboard: getDataset today/month only refresh in
    # cloud batches (often end-of-day), while water_flow_current updates via MQTT.
    entities.extend(
        [
            KomecoRealtimeWaterTotalSensor(coordinator),
            KomecoRealtimeGasTotalSensor(coordinator),
        ]
    )

    async_add_entities(entities)


def _coerce_bool(value: Any) -> bool | None:
    """Convert bool-like shadow values into bool."""
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value != 0
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"1", "true", "on", "yes"}:
            return True
        if normalized in {"0", "false", "off", "no"}:
            return False
    return None


def _shadow_reported(coordinator) -> dict[str, Any]:
    reported = coordinator.data.get("shadow_reported", {})
    return reported if isinstance(reported, dict) else {}


def _flow_liters_per_minute(coordinator) -> float:
    """Return live water flow in L/min when water is flowing."""
    reported = _shadow_reported(coordinator)
    if _coerce_bool(reported.get("state_water")) is False:
        return 0.0
    raw = reported.get("water_flow_current")
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return 0.0
    if value <= 0:
        return 0.0
    return value


def _gas_m3_per_liter(coordinator) -> float:
    """Estimate gas intensity (m³/L) from month dataset, else fallback."""
    month = coordinator.data.get("month_usage", {})
    if isinstance(month, dict):
        gas = month.get("gas_consumption_m3")
        water = month.get("water_l")
        if (
            isinstance(gas, (int, float))
            and isinstance(water, (int, float))
            and not isinstance(gas, bool)
            and not isinstance(water, bool)
            and water >= 10
            and gas > 0
        ):
            return float(gas) / float(water)
    return _DEFAULT_GAS_M3_PER_LITER


class KomecoLastCommandSensor(KomecoEntity, SensorEntity):
    """Timestamp for last known command event."""

    _attr_name = "Last Command"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.api.device_id}_last_command"
        self._attr_icon = "mdi:history"

    @property
    def native_value(self) -> datetime | None:
        """Return timestamp value."""
        raw = self.coordinator.data.get("last_command_at")
        if not isinstance(raw, str):
            return None
        parsed = dt_util.parse_datetime(raw)
        if parsed is None:
            return None
        if parsed.tzinfo is None:
            return dt_util.as_utc(parsed)
        return parsed


class KomecoTransportSensor(KomecoEntity, SensorEntity):
    """Active transport used for the last successful poll/command."""

    _attr_name = "Connection Transport"
    _attr_icon = "mdi:lan"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.api.device_id}_transport"

    @property
    def native_value(self) -> str | None:
        """Return cloud / lan / unknown."""
        value = self.coordinator.data.get("transport")
        return value if isinstance(value, str) else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose LAN diagnostics."""
        data = self.coordinator.data if isinstance(self.coordinator.data, dict) else {}
        attrs: dict[str, Any] = {}
        for key in (
            "transport_detail",
            "lan_host",
            "lan_port",
            "lan_error",
            "lan_probe",
            "lan_discovery",
        ):
            if key in data and data[key] not in (None, {}, []):
                attrs[key] = data[key]
        attrs["connection_mode"] = self.coordinator.connection_mode
        return attrs


class KomecoShadowTimestampSensor(KomecoEntity, SensorEntity):
    """Timestamp from AWS IoT Shadow document."""

    _attr_name = "Shadow Timestamp"
    _attr_icon = "mdi:clock-outline"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.api.device_id}_shadow_timestamp"

    @property
    def native_value(self) -> datetime | None:
        """Return shadow timestamp."""
        value = self.coordinator.data.get("shadow_timestamp")
        if not isinstance(value, int):
            return None
        return dt_util.utc_from_timestamp(value)

    @property
    def available(self) -> bool:
        """Return availability state."""
        return super().available and isinstance(self.coordinator.data.get("shadow_timestamp"), int)


class KomecoShadowValueSensor(KomecoEntity, SensorEntity):
    """Expose numeric/string telemetry from shadow reported."""

    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_unique_id = f"{coordinator.api.device_id}_shadow_{key}"
        self._attr_name = _SHADOW_SENSOR_NAMES.get(key, key.replace("_", " ").title())
        self._attr_icon = _SHADOW_SENSOR_ICONS.get(key, "mdi:gauge")
        self._attr_native_unit_of_measurement = _SHADOW_SENSOR_UNITS.get(key)
        self._attr_device_class = _SHADOW_SENSOR_DEVICE_CLASS.get(key)
        self._attr_state_class = _SHADOW_SENSOR_STATE_CLASS.get(key)
        if key == "mode":
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self) -> Any:
        """Return sensor value."""
        reported = self.coordinator.data.get("shadow_reported", {})
        if not isinstance(reported, dict):
            return None
        value = reported.get(self._key)
        if isinstance(value, bool):
            return None
        return value

    @property
    def available(self) -> bool:
        """Return availability state."""
        if not super().available:
            return False
        reported = self.coordinator.data.get("shadow_reported", {})
        return isinstance(reported, dict) and self._key in reported

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose shadow metadata timestamps per key when available."""
        raw = self.coordinator.data.get("shadow_raw", {})
        if not isinstance(raw, dict):
            return {}
        metadata = raw.get("metadata")
        if not isinstance(metadata, dict):
            return {}
        reported_meta = metadata.get("reported")
        if not isinstance(reported_meta, dict):
            return {}
        key_meta = reported_meta.get(self._key)
        if not isinstance(key_meta, dict):
            return {}
        ts = key_meta.get("timestamp")
        attrs: dict[str, Any] = {}
        if isinstance(ts, int):
            attrs["source_timestamp"] = dt_util.utc_from_timestamp(ts)
        version = self.coordinator.data.get("shadow_version")
        if isinstance(version, int):
            attrs["shadow_version"] = version
        thing_name = self.coordinator.data.get("shadow_thing_name")
        if isinstance(thing_name, str) and thing_name:
            attrs["thing_name"] = thing_name
        attrs["shadow_key"] = self._key
        return attrs


class KomecoUsageConsumptionSensor(KomecoEntity, SensorEntity):
    """Expose consumption from the newest getGasHeaterUse session.

    The dataset field names are misleading: ``gas_consumption_m3_s`` is a total
    volume in m³ for the session bucket (not m³/s) and ``water_L_s`` is total
    liters, so the volume unit/device class below is correct as-is.
    """

    _attr_device_class = SensorDeviceClass.VOLUME

    def __init__(
        self,
        coordinator,
        *,
        key: str,
        name: str,
        icon: str,
        unit: str,
    ) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_unique_id = f"{coordinator.api.device_id}_usage_{key}"
        self._attr_name = name
        self._attr_icon = icon
        self._attr_native_unit_of_measurement = unit

    @property
    def native_value(self) -> Any:
        """Return consumption from the newest usage session."""
        usage = self.coordinator.data.get("latest_usage", {})
        if not isinstance(usage, dict):
            return None
        value = usage.get(self._key)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        return value

    @property
    def available(self) -> bool:
        """Return availability state."""
        return super().available and self.native_value is not None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose details for the newest session bucket."""
        attrs: dict[str, Any] = {
            "source": "getGasHeaterUse",
            "dataset_key": self._key,
        }
        usage = self.coordinator.data.get("latest_usage", {})
        if isinstance(usage, dict):
            timestamp = usage.get("timestamp")
            if isinstance(timestamp, (int, float)):
                epoch = float(timestamp)
                if epoch > 10_000_000_000:
                    epoch /= 1000
                attrs["usage_timestamp"] = dt_util.utc_from_timestamp(epoch)
            for src_key, attr_key in (
                ("usage_time", "usage_time_seconds"),
                ("usage_time_min", "usage_time_minutes"),
                ("usage_time_hour", "usage_time_hours"),
                ("turned_on_times", "ignitions"),
            ):
                value = usage.get(src_key)
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    attrs[attr_key] = value
        return attrs


class KomecoPeriodUsageSensor(KomecoEntity, SensorEntity):
    """Expose period totals aggregated from getDataset daily buckets."""

    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    def __init__(
        self,
        coordinator,
        *,
        period: str,
        metric: str,
        name: str,
        icon: str,
        unit: str,
        device_class: SensorDeviceClass,
    ) -> None:
        super().__init__(coordinator)
        self._period = period
        self._metric = metric
        self._data_key = f"{period}_usage"
        self._attr_unique_id = f"{coordinator.api.device_id}_{period}_{metric}"
        self._attr_name = name
        self._attr_icon = icon
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class

    def _totals(self) -> dict[str, Any]:
        totals = self.coordinator.data.get(self._data_key, {})
        return totals if isinstance(totals, dict) else {}

    @property
    def native_value(self) -> Any:
        """Return the aggregated period total."""
        value = self._totals().get(self._metric)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        return value

    @property
    def available(self) -> bool:
        """Return availability state."""
        return super().available and self.native_value is not None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose supporting totals for the period."""
        attrs: dict[str, Any] = {
            "source": "getDataset",
            "period": self._period,
            "dataset_name": "daily",
        }
        totals = self._totals()
        for src_key, attr_key in (
            ("usage_time_min", "usage_time_minutes"),
            ("turned_on_times", "ignitions"),
            ("sessions", "sessions"),
        ):
            value = totals.get(src_key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                attrs[attr_key] = value
        return attrs


class KomecoRealtimeIntegratorSensor(KomecoEntity, RestoreEntity, SensorEntity):
    """Base for live cumulative volume sensors integrated from shadow flow."""

    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _metric_attr: str = "flow_lpm"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator)
        self._total = 0.0
        self._last_tick: datetime | None = None
        self._last_rate = 0.0

    async def async_added_to_hass(self) -> None:
        """Restore previous total and start the integration tick."""
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state not in (None, "unknown", "unavailable"):
            try:
                restored = float(last.state)
            except (TypeError, ValueError):
                restored = None
            if restored is not None and restored >= 0:
                self._total = restored
        self._last_tick = dt_util.utcnow()
        self.async_on_remove(
            async_track_time_interval(
                self.hass,
                self._async_tick,
                timedelta(seconds=_LIVE_TICK_SECONDS),
            )
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        """Integrate immediately on shadow updates (MQTT), then publish."""
        self._integrate(dt_util.utcnow())
        super()._handle_coordinator_update()

    @callback
    def _async_tick(self, now: datetime) -> None:
        """Periodic integration so steady flow still accumulates."""
        self._integrate(now if now.tzinfo else dt_util.as_utc(now))
        self.async_write_ha_state()

    def _rate_per_minute(self) -> float:
        """Return the instantaneous rate used for integration (override)."""
        raise NotImplementedError

    def _integrate(self, now: datetime) -> None:
        if self._last_tick is None:
            self._last_tick = now
            self._last_rate = self._rate_per_minute()
            return
        elapsed = (now - self._last_tick).total_seconds()
        self._last_tick = now
        rate = self._rate_per_minute()
        self._last_rate = rate
        if elapsed <= 0 or elapsed > _LIVE_MAX_GAP_SECONDS or rate <= 0:
            return
        self._total += rate * (elapsed / 60.0)

    @property
    def native_value(self) -> float:
        """Return cumulative volume."""
        return round(self._total, 3)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose live rate used by the integrator."""
        return {
            "source": "shadow_flow_integral",
            self._metric_attr: round(self._last_rate, 4),
            "tick_seconds": _LIVE_TICK_SECONDS,
        }


class KomecoRealtimeWaterTotalSensor(KomecoRealtimeIntegratorSensor):
    """Ever-increasing water volume integrated from water_flow_current (L/min)."""

    _attr_name = "Water Consumption Live"
    _attr_icon = "mdi:water-plus"
    _attr_native_unit_of_measurement = UnitOfVolume.LITERS
    _attr_device_class = SensorDeviceClass.WATER
    _metric_attr = "flow_lpm"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.api.device_id}_water_consumption_live"

    def _rate_per_minute(self) -> float:
        return _flow_liters_per_minute(self.coordinator)


class KomecoRealtimeGasTotalSensor(KomecoRealtimeIntegratorSensor):
    """Ever-increasing gas volume estimated while flame is on.

    Uses live water flow × (month gas / month water) so Energy gets a near-realtime
    gas curve even though Komeco only publishes official totals via getDataset.
    """

    _attr_name = "Gas Consumption Live"
    _attr_icon = "mdi:fire"
    _attr_native_unit_of_measurement = UnitOfVolume.CUBIC_METERS
    _attr_device_class = SensorDeviceClass.GAS
    _metric_attr = "gas_m3_per_min"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.api.device_id}_gas_consumption_live"

    def _rate_per_minute(self) -> float:
        reported = _shadow_reported(self.coordinator)
        if _coerce_bool(reported.get("state_flame")) is not True:
            return 0.0
        flow = _flow_liters_per_minute(self.coordinator)
        if flow <= 0:
            return 0.0
        return flow * _gas_m3_per_liter(self.coordinator)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose rate and gas/water intensity used for the estimate."""
        attrs = super().extra_state_attributes
        attrs["gas_m3_per_liter"] = round(_gas_m3_per_liter(self.coordinator), 6)
        attrs["estimate"] = True
        return attrs
