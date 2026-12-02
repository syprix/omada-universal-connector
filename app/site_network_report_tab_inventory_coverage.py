"""Redacted bounded coverage for one site's report-tab list."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

MAX_SITE_NETWORK_REPORT_TAB_COUNT = 100
_INT32_MIN = -(1 << 31)
_INT32_MAX = (1 << 31) - 1
_FIELD_TYPES = {
    "tabId": "string",
    "name": "string",
    "cards": "array_opaque",
    "cardGroupList": "array_opaque",
    "type": "int32",
    "status": "int32",
    "rank": "int32",
    "defaultKey": "string",
    "defaultTab": "string",
    "cancelCards": "array_opaque",
}
_MISSING = object()
MISSING_SITE_NETWORK_REPORT_TAB_RESULT = _MISSING


class SiteNetworkReportTabInventoryError(ValueError):
    """Raised when a source shape or local projection bound is invalid."""


def _counts() -> dict[str, int]:
    return {"present": 0, "type_valid": 0, "missing": 0, "null": 0, "invalid": 0}


def _field_coverage(present: bool, value: Any, expected: str) -> dict[str, int]:
    if not present:
        return {"present": 0, "type_valid": 0, "missing": 1, "null": 0, "invalid": 0}
    if value is None:
        return {"present": 1, "type_valid": 0, "missing": 0, "null": 1, "invalid": 0}
    if expected == "string":
        valid = isinstance(value, str)
    elif expected == "int32":
        valid = type(value) is int and _INT32_MIN <= value <= _INT32_MAX
    elif expected == "array_opaque":
        valid = isinstance(value, list)
    else:
        valid = False
    return {"present": 1, "type_valid": int(valid), "missing": 0,
            "null": 0, "invalid": int(not valid)}


def project_site_network_report_tab_inventory_coverage(
        result: Any, *, max_items: int = MAX_SITE_NETWORK_REPORT_TAB_COUNT) -> dict[str, object]:
    """Return row and documented-field coverage without report-tab values."""
    if type(max_items) is not int or not 1 <= max_items <= MAX_SITE_NETWORK_REPORT_TAB_COUNT:
        raise SiteNetworkReportTabInventoryError("max_items_invalid")
    if result is _MISSING:
        return {
            "source_state": "result_missing", "row_count": None,
            "field_coverage": {key: _counts() for key in _FIELD_TYPES},
            "malformed_row_count": 0, "unknown_field_occurrence_count": 0,
            "partial": True, "tab_values_returned": False,
        }
    if result is None:
        return {
            "source_state": "result_null", "row_count": None,
            "field_coverage": {key: _counts() for key in _FIELD_TYPES},
            "malformed_row_count": 0, "unknown_field_occurrence_count": 0,
            "partial": True, "tab_values_returned": False,
        }
    if isinstance(result, Mapping):
        return {
            "source_state": "unmapped_result_object", "row_count": None,
            "field_coverage": {key: _counts() for key in _FIELD_TYPES},
            "malformed_row_count": 0, "unknown_field_occurrence_count": 0,
            "partial": True, "tab_values_returned": False,
        }
    if not isinstance(result, list):
        raise SiteNetworkReportTabInventoryError("result_invalid")
    if len(result) > max_items:
        raise SiteNetworkReportTabInventoryError("result_over_limit")

    coverage = {key: _counts() for key in _FIELD_TYPES}
    malformed = unknown = 0
    for row in result:
        if (not isinstance(row, Mapping) or len(row) > 32
                or any(not isinstance(key, str) for key in row)):
            malformed += 1
            continue
        unknown += sum(key not in _FIELD_TYPES for key in row)
        for key, expected in _FIELD_TYPES.items():
            counts = _field_coverage(key in row, row.get(key), expected)
            for name, value in counts.items():
                coverage[key][name] += value

    partial = bool(
        malformed or unknown
        or any(count["null"] or count["invalid"] for count in coverage.values())
    )
    return {
        "source_state": "list", "row_count": len(result),
        "field_coverage": coverage,
        "malformed_row_count": malformed,
        "unknown_field_occurrence_count": unknown,
        "partial": partial, "tab_values_returned": False,
    }
