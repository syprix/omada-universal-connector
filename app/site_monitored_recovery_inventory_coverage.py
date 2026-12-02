"""Redacted bounded coverage for configured Intelli Recover lists."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

MAX_SITE_MONITORED_RECOVERY_PAGE_SIZE = 100
_INT32_MIN = -(1 << 31)
_INT32_MAX = (1 << 31) - 1
_INT64_MIN = -(1 << 63)
_INT64_MAX = (1 << 63) - 1
_GRID_TYPES = {
    "totalRows": "int64",
    "currentPage": "int32",
    "currentSize": "int32",
    "data": "array",
}
_DEVICE_ROW_TYPES = {
    "id": "string", "customId": "string", "name": "string", "mac": "string",
    "ip": "string", "deviceType": "int32", "type": "string",
    "showModel": "string", "specialModel": "string", "model": "string",
    "modelVersion": "string", "modelModelVersion": "string",
    "clientFlag": "boolean", "statusCategory": "int32", "clientType": "string",
    "monitoringStatus": "int32", "recoveryCycles": "int32",
    "uplinkDevice": "object_opaque", "eligibleFlag": "boolean",
    "notEligibleReason": "string",
}
_CLIENT_ROW_TYPES = {
    "id": "string", "customId": "string", "name": "string", "mac": "string",
    "ip": "string", "deviceType": "int32", "type": "string",
    "showModel": "string", "specialModel": "string", "model": "string",
    "modelVersion": "string", "modelModelVersion": "string",
    "clientFlag": "boolean", "statusCategory": "int32",
    "monitoringStatus": "int32", "recoveryCycles": "int32",
    "ClientUplinkDevice": "object_opaque", "eligibleFlag": "boolean",
    "notEligibleReason": "string",
}
_REQUIRED_ROW_FIELDS = frozenset({"mac"})
_MISSING = object()
MISSING_SITE_MONITORED_RECOVERY_RESULT = _MISSING


class SiteMonitoredRecoveryInventoryError(ValueError):
    """Raised when the source shape exceeds the fixed reader contract."""


def _counts() -> dict[str, int]:
    return {"present": 0, "type_valid": 0, "missing": 0, "null": 0, "invalid": 0}


def _field_coverage(present: bool, value: Any, expected: str) -> dict[str, int]:
    if not present:
        return {"present": 0, "type_valid": 0, "missing": 1, "null": 0, "invalid": 0}
    if value is None:
        return {"present": 1, "type_valid": 0, "missing": 0, "null": 1, "invalid": 0}
    if expected == "string":
        valid = isinstance(value, str)
    elif expected == "boolean":
        valid = type(value) is bool
    elif expected == "int32":
        valid = type(value) is int and _INT32_MIN <= value <= _INT32_MAX
    elif expected == "int64":
        valid = type(value) is int and _INT64_MIN <= value <= _INT64_MAX
    elif expected == "array":
        valid = isinstance(value, list)
    elif expected == "object_opaque":
        valid = isinstance(value, Mapping)
    else:
        valid = False
    return {"present": 1, "type_valid": int(valid), "missing": 0,
            "null": 0, "invalid": int(not valid)}


def _project(result: Any, row_types: dict[str, str], *, page_size: int
             ) -> dict[str, object]:
    if (type(page_size) is not int or not 1 <= page_size
            <= MAX_SITE_MONITORED_RECOVERY_PAGE_SIZE):
        raise SiteMonitoredRecoveryInventoryError("page_size_invalid")
    empty_rows = {key: _counts() for key in row_types}
    if result is _MISSING:
        return {
            "source_state": "result_missing", "row_count": None,
            "grid_field_coverage": {
                key: _field_coverage(False, None, kind)
                for key, kind in _GRID_TYPES.items()},
            "row_field_coverage": empty_rows, "malformed_row_count": 0,
            "unknown_field_occurrence_count": 0, "partial": True,
            "row_values_returned": False,
        }
    if (not isinstance(result, Mapping) or len(result) > 8
            or any(not isinstance(key, str) for key in result)):
        raise SiteMonitoredRecoveryInventoryError("result_invalid")

    grid = {key: _field_coverage(key in result, result.get(key), kind)
            for key, kind in _GRID_TYPES.items()}
    data = result.get("data", _MISSING)
    unknown = sum(key not in _GRID_TYPES for key in result)
    if data is _MISSING or data is None:
        return {
            "source_state": "data_missing" if data is _MISSING else "data_null",
            "row_count": None, "grid_field_coverage": grid,
            "row_field_coverage": empty_rows, "malformed_row_count": 0,
            "unknown_field_occurrence_count": unknown, "partial": True,
            "row_values_returned": False,
        }
    if not isinstance(data, list):
        raise SiteMonitoredRecoveryInventoryError("data_invalid")
    if len(data) > page_size:
        raise SiteMonitoredRecoveryInventoryError("data_over_limit")

    rows = {key: _counts() for key in row_types}
    malformed = 0
    for row in data:
        if (not isinstance(row, Mapping) or len(row) > 32
                or any(not isinstance(key, str) for key in row)):
            malformed += 1
            continue
        unknown += sum(key not in row_types for key in row)
        for key, kind in row_types.items():
            coverage = _field_coverage(key in row, row.get(key), kind)
            for counter, value in coverage.items():
                rows[key][counter] += value

    missing_required = any(rows[key]["missing"] for key in _REQUIRED_ROW_FIELDS)
    partial = bool(
        malformed or unknown or missing_required
        or any(count["null"] or count["invalid"] for count in grid.values())
        or any(count["null"] or count["invalid"] for count in rows.values())
    )
    return {
        "source_state": "grid", "row_count": len(data),
        "grid_field_coverage": grid, "row_field_coverage": rows,
        "malformed_row_count": malformed,
        "unknown_field_occurrence_count": unknown,
        "partial": partial, "row_values_returned": False,
    }


def project_site_monitored_device_inventory_coverage(
        result: Any, *, page_size: int = MAX_SITE_MONITORED_RECOVERY_PAGE_SIZE
        ) -> dict[str, object]:
    """Return counts for the configured device list, never row values."""
    return _project(result, _DEVICE_ROW_TYPES, page_size=page_size)


def project_site_monitored_client_inventory_coverage(
        result: Any, *, page_size: int = MAX_SITE_MONITORED_RECOVERY_PAGE_SIZE
        ) -> dict[str, object]:
    """Return counts for the configured client list, never row values."""
    return _project(result, _CLIENT_ROW_TYPES, page_size=page_size)
