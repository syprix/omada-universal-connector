"""Redacted inventory coverage for the site upgrade-schedule endpoint.

The source schema labels several fields as reboot-schedule fields. This reader
reports only shape coverage and makes no inference about schedule behavior.
"""
from __future__ import annotations

from collections.abc import Mapping


class SiteUpgradeScheduleInventoryError(ValueError):
    """Raised when the response exceeds the documented bounded shape."""


MAX_UPGRADE_SCHEDULE_ROWS = 64
MAX_DEVICE_REFERENCES_PER_ROW = 128
_INT32_MAX = (1 << 31) - 1
_INT64_MAX = (1 << 63) - 1
_FIELD_TYPES = {
    "id": "string",
    "name": "string",
    "status": "boolean",
    "deviceMacs": "array",
    "type": "int32",
    "nextExecuteTime": "int64",
    "occurrenceTime": "object",
}
_REQUIRED_FIELDS = frozenset({"name", "status", "deviceMacs", "type"})


def _matches_type(key: str, value: object) -> bool:
    if key in {"id", "name"}:
        return isinstance(value, str) and len(value) <= 512
    if key == "status":
        return type(value) is bool
    if key == "deviceMacs":
        return isinstance(value, list) and len(value) <= MAX_DEVICE_REFERENCES_PER_ROW
    if key == "type":
        return type(value) is int and 0 <= value <= _INT32_MAX
    if key == "nextExecuteTime":
        return type(value) is int and 0 <= value <= _INT64_MAX
    if key == "occurrenceTime":
        return isinstance(value, Mapping)
    return False


def project_site_upgrade_schedule_inventory(result: object) -> dict[str, object]:
    """Return bounded row and field-shape counts without returning source values."""
    if not isinstance(result, list) or len(result) > MAX_UPGRADE_SCHEDULE_ROWS:
        raise SiteUpgradeScheduleInventoryError("response_invalid")

    coverage = {
        key: {"present": 0, "missing": 0, "null": 0,
              "type_valid": 0, "invalid": 0}
        for key in _FIELD_TYPES
    }
    invalid_rows = 0
    unknown_fields = 0
    partial = False

    for row in result:
        if (not isinstance(row, Mapping) or len(row) > 16 or
                any(not isinstance(key, str) for key in row)):
            invalid_rows += 1
            partial = True
            continue
        unknown_fields += sum(key not in _FIELD_TYPES for key in row)
        if set(row) - _FIELD_TYPES.keys():
            partial = True
        for key, counts in coverage.items():
            if key not in row:
                counts["missing"] += 1
                if key in _REQUIRED_FIELDS:
                    partial = True
                continue
            counts["present"] += 1
            value = row[key]
            if value is None:
                counts["null"] += 1
                if key in _REQUIRED_FIELDS:
                    partial = True
                continue
            valid = _matches_type(key, value)
            counts["type_valid"] += int(valid)
            counts["invalid"] += int(not valid)
            partial = partial or not valid

    partial = partial or invalid_rows > 0 or unknown_fields > 0
    return {
        "row_count": len(result),
        "field_coverage": coverage,
        "invalid_row_count": invalid_rows,
        "unknown_field_occurrence_count": unknown_fields,
        "partial": partial,
        "server_completeness_established": False,
        "source_values_returned": False,
        "schedule_semantics_interpreted": False,
    }


def missing_site_upgrade_schedule_result() -> dict[str, object]:
    return {"row_count": None, "field_coverage": None,
            "invalid_row_count": 0, "unknown_field_occurrence_count": 0,
            "partial": True, "result_state": "missing",
            "server_completeness_established": False,
            "source_values_returned": False,
            "schedule_semantics_interpreted": False}
