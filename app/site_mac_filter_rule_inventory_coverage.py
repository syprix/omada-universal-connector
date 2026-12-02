"""Redacted bounded coverage for one fixed site MAC-filter list page."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

MAX_SITE_MAC_FILTER_RULE_PAGE_SIZE = 100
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
    "name": "string",
    "filterMode": "int32",
    "type": "int32",
    # These arrays contain addresses or group identifiers; their contents are opaque.
    "macAddresses": "array_opaque",
    "macGroupIds": "array_opaque",
}
_REQUIRED_ROW_FIELDS = frozenset(("name", "filterMode", "type"))
_MISSING = object()
MISSING_SITE_MAC_FILTER_RULE_RESULT = _MISSING


class SiteMacFilterRuleInventoryError(ValueError):
    """Raised when a source grid shape or its local bound is invalid."""


def _counts() -> dict[str, int]:
    return {"present": 0, "type_valid": 0, "missing": 0, "null": 0, "invalid": 0}


def _coverage(present: bool, value: Any, expected: str) -> dict[str, int]:
    if not present:
        return {"present": 0, "type_valid": 0, "missing": 1, "null": 0, "invalid": 0}
    if value is None:
        return {"present": 1, "type_valid": 0, "missing": 0, "null": 1, "invalid": 0}
    if expected == "string":
        valid = isinstance(value, str)
    elif expected == "int32":
        valid = type(value) is int and _INT32_MIN <= value <= _INT32_MAX
    elif expected == "int64":
        valid = type(value) is int and _INT64_MIN <= value <= _INT64_MAX
    elif expected in ("array", "array_opaque"):
        valid = isinstance(value, list)
    else:
        valid = False
    return {"present": 1, "type_valid": int(valid), "missing": 0,
            "null": 0, "invalid": int(not valid)}


def project_site_mac_filter_rule_inventory_coverage(
        result: Any, *, page_size: int = MAX_SITE_MAC_FILTER_RULE_PAGE_SIZE
        ) -> dict[str, object]:
    """Return bounded counters only; never inspect nested list items or values."""
    if type(page_size) is not int or not 1 <= page_size <= MAX_SITE_MAC_FILTER_RULE_PAGE_SIZE:
        raise SiteMacFilterRuleInventoryError("page_size_invalid")
    if result is _MISSING:
        return {
            "source_state": "result_missing", "row_count": None,
            "grid_field_coverage": {key: _coverage(False, None, kind)
                                    for key, kind in _GRID_TYPES.items()},
            "row_field_coverage": {key: _counts() for key in _ROW_TYPES},
            "malformed_row_count": 0, "unknown_field_occurrence_count": 0,
            "partial": True, "row_values_returned": False,
        }
    if result is None:
        return {
            "source_state": "result_null", "row_count": None,
            "grid_field_coverage": {key: _coverage(False, None, kind)
                                    for key, kind in _GRID_TYPES.items()},
            "row_field_coverage": {key: _counts() for key in _ROW_TYPES},
            "malformed_row_count": 0, "unknown_field_occurrence_count": 0,
            "partial": True, "row_values_returned": False,
        }
    if (not isinstance(result, Mapping) or len(result) > 8
            or any(not isinstance(key, str) for key in result)):
        raise SiteMacFilterRuleInventoryError("result_invalid")

    grid = {key: _coverage(key in result, result.get(key), kind)
            for key, kind in _GRID_TYPES.items()}
    data = result.get("data", _MISSING)
    unknown = sum(key not in _GRID_TYPES for key in result)
    if data is _MISSING or data is None:
        return {
            "source_state": "data_missing" if data is _MISSING else "data_null",
            "row_count": None, "grid_field_coverage": grid,
            "row_field_coverage": {key: _counts() for key in _ROW_TYPES},
            "malformed_row_count": 0, "unknown_field_occurrence_count": unknown,
            "partial": True, "row_values_returned": False,
        }
    if not isinstance(data, list):
        raise SiteMacFilterRuleInventoryError("data_invalid")
    if len(data) > page_size:
        raise SiteMacFilterRuleInventoryError("data_over_limit")

    rows = {key: _counts() for key in _ROW_TYPES}
    malformed = 0
    required_incomplete = False
    for row in data:
        if (not isinstance(row, Mapping) or len(row) > 24
                or any(not isinstance(key, str) for key in row)):
            malformed += 1
            continue
        unknown += sum(key not in _ROW_TYPES for key in row)
        for key, expected in _ROW_TYPES.items():
            field = _coverage(key in row, row.get(key), expected)
            for counter, count in field.items():
                rows[key][counter] += count
            if key in _REQUIRED_ROW_FIELDS and (
                    field["missing"] or field["null"] or field["invalid"]):
                required_incomplete = True

    partial = bool(
        malformed or unknown or required_incomplete
        or any(c["null"] or c["invalid"] for c in grid.values())
        or any(c["null"] or c["invalid"] for c in rows.values())
    )
    return {
        "source_state": "grid", "row_count": len(data),
        "grid_field_coverage": grid, "row_field_coverage": rows,
        "malformed_row_count": malformed,
        "unknown_field_occurrence_count": unknown,
        "partial": partial, "row_values_returned": False,
    }
