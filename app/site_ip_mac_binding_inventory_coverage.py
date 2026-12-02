"""Redacted first-page field and type coverage for site IP/MAC bindings."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

MAX_SITE_IP_MAC_BINDING_PAGE_SIZE = 100
_INT32_MIN = -(1 << 31)
_INT32_MAX = (1 << 31) - 1
_INT64_MAX = (1 << 63) - 1
_GRID_FIELDS = ("totalRows", "currentPage", "currentSize", "data")
_ROW_TYPES = {
    "description": "string",
    "mac": "string",
    "ip": "string",
    "status": "boolean",
    "interfaceType": "int32",
    "interfaceId": "string",
    "exportToDhcpReservation": "boolean",
    "supportExport": "boolean",
    "enableExportToDhcpReservation": "boolean",
}
_REQUIRED_ROW_FIELDS = frozenset(
    ("interfaceId", "interfaceType", "ip", "mac", "status")
)
_MISSING = object()
MISSING_SITE_IP_MAC_BINDING_RESULT = _MISSING


class SiteIpMacBindingInventoryError(ValueError):
    """Raised when the documented grid or its bounds are invalid."""


def _counts() -> dict[str, int]:
    return {"present": 0, "type_valid": 0, "missing": 0, "null": 0, "invalid": 0}


def _coverage(present: bool, value: Any = None, expected: str | None = None) -> dict[str, int]:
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
    elif expected == "nonnegative_int32":
        valid = type(value) is int and 0 <= value <= _INT32_MAX
    elif expected == "int64":
        valid = type(value) is int and 0 <= value <= _INT64_MAX
    elif expected == "data":
        valid = isinstance(value, list)
    else:
        valid = False
    return {"present": 1, "type_valid": int(valid), "missing": 0,
            "null": 0, "invalid": int(not valid)}


def missing_site_ip_mac_binding_result() -> dict[str, object]:
    """Represent an absent result without treating it as a valid empty grid."""
    return {
        "source_state": "result_missing",
        "row_count": None,
        "grid_field_coverage": {key: _coverage(False) for key in _GRID_FIELDS},
        "row_field_coverage": {key: _counts() for key in _ROW_TYPES},
        "malformed_row_count": 0,
        "unknown_field_occurrence_count": 0,
        "partial": True,
        "row_values_returned": False,
    }


def project_site_ip_mac_binding_inventory_coverage(
        result: Any, *, page_size: int = MAX_SITE_IP_MAC_BINDING_PAGE_SIZE) -> dict[str, object]:
    """Project only bounded row counts and documented field presence/type counts."""
    if type(page_size) is not int or not 1 <= page_size <= MAX_SITE_IP_MAC_BINDING_PAGE_SIZE:
        raise SiteIpMacBindingInventoryError("page_size_invalid")
    if result is _MISSING:
        return missing_site_ip_mac_binding_result()
    if not isinstance(result, Mapping) or len(result) > 8 or any(not isinstance(key, str) for key in result):
        raise SiteIpMacBindingInventoryError("result_invalid")

    grid_coverage = {
        "totalRows": _coverage("totalRows" in result, result.get("totalRows"), "int64"),
        "currentPage": _coverage("currentPage" in result, result.get("currentPage"), "nonnegative_int32"),
        "currentSize": _coverage("currentSize" in result, result.get("currentSize"), "nonnegative_int32"),
        "data": _coverage("data" in result, result.get("data"), "data"),
    }
    data = result.get("data", _MISSING)
    if data is _MISSING:
        return {
            "source_state": "data_missing", "row_count": None,
            "grid_field_coverage": grid_coverage,
            "row_field_coverage": {key: _counts() for key in _ROW_TYPES},
            "malformed_row_count": 0,
            "unknown_field_occurrence_count": sum(key not in _GRID_FIELDS for key in result),
            "partial": True, "row_values_returned": False,
        }
    if not isinstance(data, list):
        raise SiteIpMacBindingInventoryError("data_invalid")
    if len(data) > page_size:
        raise SiteIpMacBindingInventoryError("data_over_limit")

    row_coverage = {key: _counts() for key in _ROW_TYPES}
    malformed_rows = 0
    unknown_fields = sum(key not in _GRID_FIELDS for key in result)
    required_missing_or_invalid = False
    for row in data:
        if not isinstance(row, Mapping) or len(row) > 24 or any(not isinstance(key, str) for key in row):
            malformed_rows += 1
            continue
        unknown_fields += sum(key not in _ROW_TYPES for key in row)
        for key, expected in _ROW_TYPES.items():
            counts = row_coverage[key]
            item = _coverage(key in row, row.get(key), expected)
            for counter, count in item.items():
                counts[counter] += count
            if key in _REQUIRED_ROW_FIELDS and (item["missing"] or item["null"] or item["invalid"]):
                required_missing_or_invalid = True

    row_field_invalid = any(counts["invalid"] or counts["null"] for counts in row_coverage.values())
    partial = bool(
        malformed_rows or unknown_fields or required_missing_or_invalid or row_field_invalid
        or any(counts["invalid"] or counts["null"] for counts in grid_coverage.values())
    )
    return {
        "source_state": "grid",
        "row_count": len(data),
        "grid_field_coverage": grid_coverage,
        "row_field_coverage": row_coverage,
        "malformed_row_count": malformed_rows,
        "unknown_field_occurrence_count": unknown_fields,
        "partial": partial,
        "row_values_returned": False,
    }
