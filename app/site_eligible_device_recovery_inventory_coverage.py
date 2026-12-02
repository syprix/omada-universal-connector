"""Redacted bounded coverage for the first eligible Intelli Recover device page."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

MAX_SITE_ELIGIBLE_DEVICE_RECOVERY_PAGE_SIZE = 100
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
_ROW_TYPES = {
    "id": "string",
    "customId": "string",
    "name": "string",
    "mac": "string",
    "ip": "string",
    "deviceType": "int32",
    "type": "string",
    "showModel": "string",
    "specialModel": "string",
    "model": "string",
    "modelVersion": "string",
    "modelModelVersion": "string",
    "clientFlag": "boolean",
    "statusCategory": "int32",
    "clientType": "string",
    "monitoringStatus": "int32",
    "recoveryCycles": "int32",
    "uplinkDevice": "object_opaque",
    "eligibleFlag": "boolean",
    "notEligibleReason": "string",
}
_REQUIRED_ROW_FIELDS = frozenset({"mac"})
_MISSING = object()
MISSING_SITE_ELIGIBLE_DEVICE_RECOVERY_RESULT = _MISSING


class SiteEligibleDeviceRecoveryInventoryError(ValueError):
    """Raised when the source shape or local projection bound is invalid."""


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


def project_site_eligible_device_recovery_inventory_coverage(
        result: Any, *, page_size: int = MAX_SITE_ELIGIBLE_DEVICE_RECOVERY_PAGE_SIZE
        ) -> dict[str, object]:
    """Return page/field counts and eligible-flag totals only; never source values."""
    if (type(page_size) is not int or not 1 <= page_size
            <= MAX_SITE_ELIGIBLE_DEVICE_RECOVERY_PAGE_SIZE):
        raise SiteEligibleDeviceRecoveryInventoryError("page_size_invalid")
    if result is _MISSING:
        return {
            "source_state": "result_missing", "row_count": None,
            "grid_field_coverage": {key: _field_coverage(False, None, kind)
                                    for key, kind in _GRID_TYPES.items()},
            "row_field_coverage": {key: _counts() for key in _ROW_TYPES},
            "eligible_true_count": 0, "eligible_false_count": 0,
            "malformed_row_count": 0, "unknown_field_occurrence_count": 0,
            "partial": True, "row_values_returned": False,
        }
    if (not isinstance(result, Mapping) or len(result) > 8
            or any(not isinstance(key, str) for key in result)):
        raise SiteEligibleDeviceRecoveryInventoryError("result_invalid")

    grid = {key: _field_coverage(key in result, result.get(key), kind)
            for key, kind in _GRID_TYPES.items()}
    data = result.get("data", _MISSING)
    unknown = sum(key not in _GRID_TYPES for key in result)
    if data is _MISSING or data is None:
        return {
            "source_state": "data_missing" if data is _MISSING else "data_null",
            "row_count": None, "grid_field_coverage": grid,
            "row_field_coverage": {key: _counts() for key in _ROW_TYPES},
            "eligible_true_count": 0, "eligible_false_count": 0,
            "malformed_row_count": 0, "unknown_field_occurrence_count": unknown,
            "partial": True, "row_values_returned": False,
        }
    if not isinstance(data, list):
        raise SiteEligibleDeviceRecoveryInventoryError("data_invalid")
    if len(data) > page_size:
        raise SiteEligibleDeviceRecoveryInventoryError("data_over_limit")

    rows = {key: _counts() for key in _ROW_TYPES}
    malformed = 0
    eligible_true = 0
    eligible_false = 0
    for row in data:
        if (not isinstance(row, Mapping) or len(row) > 32
                or any(not isinstance(key, str) for key in row)):
            malformed += 1
            continue
        unknown += sum(key not in _ROW_TYPES for key in row)
        for key, kind in _ROW_TYPES.items():
            item = _field_coverage(key in row, row.get(key), kind)
            for counter, value in item.items():
                rows[key][counter] += value
        if type(row.get("eligibleFlag")) is bool:
            if row["eligibleFlag"]:
                eligible_true += 1
            else:
                eligible_false += 1

    missing_required = any(rows[key]["missing"] for key in _REQUIRED_ROW_FIELDS)
    partial = bool(
        malformed or unknown or missing_required
        or any(count["null"] or count["invalid"] for count in grid.values())
        or any(count["null"] or count["invalid"] for count in rows.values())
    )
    return {
        "source_state": "grid", "row_count": len(data),
        "grid_field_coverage": grid, "row_field_coverage": rows,
        "eligible_true_count": eligible_true,
        "eligible_false_count": eligible_false,
        "malformed_row_count": malformed,
        "unknown_field_occurrence_count": unknown,
        "partial": partial, "row_values_returned": False,
    }
