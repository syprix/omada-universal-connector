"""Bounded aggregate view of documented site time range profiles."""
from __future__ import annotations

MAX_PROFILES = 1_000

_FIELD_VALIDATORS = {
    "profileId": lambda value: isinstance(value, str),
    "name": lambda value: isinstance(value, str) and 1 <= len(value) <= 64,
    "dayMode": lambda value: type(value) is int and 0 <= value <= 3,
    "customDayMode": lambda value: isinstance(value, dict),
    "timeList": lambda value: isinstance(value, list),
}
_DAY_MODES = ("every_day", "weekday", "weekend", "custom")


class TimeRangeProfileInventoryError(ValueError):
    """The controller did not return the documented profile list."""


def project_time_range_profile_inventory(result: object) -> dict[str, object]:
    if not isinstance(result, list):
        raise TimeRangeProfileInventoryError("response_invalid")
    rows = result[:MAX_PROFILES]
    counts = {field: {"missing": 0, "valid": 0, "null": 0, "invalid": 0}
              for field in _FIELD_VALIDATORS}
    day_modes = dict.fromkeys(_DAY_MODES, 0)
    unknown_fields = invalid_rows = configured_time_slots = 0
    truncated = len(result) > len(rows)
    for row in rows:
        if not isinstance(row, dict):
            invalid_rows += 1
            continue
        unknown_fields += len(row.keys() - _FIELD_VALIDATORS.keys())
        for field, validator in _FIELD_VALIDATORS.items():
            value = row.get(field)
            if field not in row:
                counts[field]["missing"] += 1
            elif value is None:
                counts[field]["null"] += 1
            elif validator(value):
                counts[field]["valid"] += 1
            else:
                counts[field]["invalid"] += 1
        day_mode = row.get("dayMode")
        if _FIELD_VALIDATORS["dayMode"](day_mode):
            day_modes[_DAY_MODES[day_mode]] += 1
        time_list = row.get("timeList")
        if isinstance(time_list, list):
            configured_time_slots += len(time_list)
    invalid_fields = any(state["null"] or state["invalid"] for state in counts.values())
    return {
        "data": {
            "profile_count": len(result),
            "examined_profile_count": len(rows),
            "invalid_profile_count": invalid_rows,
            "unknown_field_count": unknown_fields,
            "field_coverage": counts,
            "day_mode_counts": day_modes,
            "time_slot_count": configured_time_slots,
            "truncated": truncated,
        },
        "partial": bool(truncated or invalid_rows or unknown_fields or invalid_fields),
    }
