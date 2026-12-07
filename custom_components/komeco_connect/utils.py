"""Pure data normalization and usage-aggregation helpers for Komeco Connect LAN."""

from __future__ import annotations

import datetime as dt
from typing import Any


def _as_int(value: Any) -> int | None:
    """Coerce ints, floats, bools, and numeric strings into int."""
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value.strip())
        except ValueError:
            return None
    return None


def _as_bool(value: Any) -> bool | None:
    """Coerce bools, ints, and common string flags into bool."""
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


def extract_usage_records(value: Any) -> list[dict[str, Any]]:
    """Extract valid heater usage records from raw list or wrapped dict payloads."""
    raw_items: list[Any] = []
    if isinstance(value, list):
        raw_items = value
    elif isinstance(value, dict):
        for key in ("value", "data", "items"):
            candidate = value.get(key)
            if isinstance(candidate, list):
                raw_items = candidate
                break

    return [
        item
        for item in raw_items
        if isinstance(item, dict)
        and ("gas_consumption_m3_s" in item or "water_L_s" in item)
    ]


def extract_latest_usage(value: Any) -> dict[str, Any]:
    """Return the newest valid heater usage session."""
    usage_items = extract_usage_records(value)
    if not usage_items:
        return {}

    def _timestamp(item: dict[str, Any]) -> float:
        raw = item.get("timestamp")
        if isinstance(raw, (int, float)):
            return float(raw)
        if isinstance(raw, str):
            try:
                return float(raw.strip())
            except ValueError:
                return 0.0
        return 0.0

    return dict(max(usage_items, key=_timestamp))


def aggregate_usage_records(value: Any) -> dict[str, Any]:
    """Sum usage bucket records into period totals.

    Note the historical field names: ``gas_consumption_m3_s`` is a total volume
    in m³ (not m³/s) and ``water_L_s`` is a total in liters (not L/s).
    """
    records = extract_usage_records(value)
    if not records:
        empty_dataset = isinstance(value, list) and not value
        if isinstance(value, dict):
            empty_dataset = any(
                isinstance(value.get(key), list) and not value[key]
                for key in ("value", "data", "items")
            )
        if not empty_dataset:
            return {}

    gas_total = 0.0
    water_total = 0.0
    usage_min_total = 0.0
    ignitions_total = 0
    for item in records:
        gas = item.get("gas_consumption_m3_s")
        if isinstance(gas, (int, float)) and not isinstance(gas, bool):
            gas_total += float(gas)
        water = item.get("water_L_s")
        if isinstance(water, (int, float)) and not isinstance(water, bool):
            water_total += float(water)
        usage_min = item.get("usage_time_min")
        if isinstance(usage_min, (int, float)) and not isinstance(usage_min, bool):
            usage_min_total += float(usage_min)
        ignitions = item.get("turned_on_times")
        if isinstance(ignitions, (int, float)) and not isinstance(ignitions, bool):
            ignitions_total += int(ignitions)

    return {
        "gas_consumption_m3": round(gas_total, 4),
        "water_l": round(water_total, 2),
        "usage_time_min": round(usage_min_total, 2),
        "turned_on_times": ignitions_total,
        "sessions": len(records),
    }


def period_bounds(period: str) -> tuple[int, int]:
    """Return [start, end) unix-second bounds for a period in local time."""
    now = dt.datetime.now().astimezone()
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    if period == "today":
        start = start_of_day
        end = start + dt.timedelta(days=1)
    elif period == "month":
        start = start_of_day.replace(day=1)
        if start.month == 12:
            end = start.replace(year=start.year + 1, month=1)
        else:
            end = start.replace(month=start.month + 1)
    else:
        raise ValueError(f"Unknown period: {period}")
    return int(start.timestamp()), int(end.timestamp())
