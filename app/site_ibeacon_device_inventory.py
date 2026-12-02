"""Redacted bounded inventory coverage for site iBeacon-capable device rows."""
from __future__ import annotations

from typing import Any


class SiteIbeaconDeviceInventoryError(ValueError):
    """Raised when the documented top-level grid is malformed."""


_GRID_FIELDS = {"totalRows", "currentPage", "currentSize", "data"}
_STRING_FIELDS = {"mac", "name", "showModel", "firmwareVersion", "deviceType"}
_INT32_FIELDS = {"type", "statusCategory"}
_ROW_FIELDS = _STRING_FIELDS | _INT32_FIELDS
_INT32_MIN = -(2 ** 31)
_INT32_MAX = 2 ** 31


def project_site_ibeacon_device_inventory(grid: Any) -> dict[str, object]:
    """Return only row and schema counts; never return source values."""
    if not isinstance(grid, dict) or len(grid) > 8:
        raise SiteIbeaconDeviceInventoryError("response_invalid")
    if "result" in grid or "errorCode" in grid:
        raise SiteIbeaconDeviceInventoryError("response_invalid")
    missing = sum(field not in grid for field in _GRID_FIELDS)
    invalid = 0
    unknown = len(set(grid) - _GRID_FIELDS)

    total_rows = grid.get("totalRows")
    if "totalRows" in grid and (type(total_rows) is not int or not 0 <= total_rows < 2 ** 63):
        invalid += 1
        total_rows = None
    current_page = grid.get("currentPage")
    if "currentPage" in grid and (type(current_page) is not int or current_page != 1):
        raise SiteIbeaconDeviceInventoryError("response_invalid")
    data_present = "data" in grid
    rows = grid.get("data", [])
    if not isinstance(rows, list) or len(rows) > 100:
        raise SiteIbeaconDeviceInventoryError("response_invalid")
    current_size = grid.get("currentSize")
    if "currentSize" in grid and (
        type(current_size) is not int or current_size < 0 or current_size > 100
        or current_size not in (len(rows), 100)
    ):
        raise SiteIbeaconDeviceInventoryError("response_invalid")
    if total_rows is not None and total_rows < len(rows):
        raise SiteIbeaconDeviceInventoryError("response_invalid")

    field_present = {field: 0 for field in sorted(_ROW_FIELDS)}
    field_type_valid = {field: 0 for field in sorted(_ROW_FIELDS)}
    field_missing = {field: 0 for field in sorted(_ROW_FIELDS)}
    field_invalid = {field: 0 for field in sorted(_ROW_FIELDS)}
    for row in rows:
        if not isinstance(row, dict) or len(row) > len(_ROW_FIELDS) + 16:
            invalid += 1
            continue
        unknown += len(set(row) - _ROW_FIELDS)
        for field in _ROW_FIELDS:
            if field not in row:
                field_missing[field] += 1
                continue
            field_present[field] += 1
            value = row[field]
            if field in _STRING_FIELDS:
                valid = isinstance(value, str)
            else:
                valid = type(value) is int and _INT32_MIN <= value < _INT32_MAX
            if valid:
                field_type_valid[field] += 1
            else:
                field_invalid[field] += 1
                invalid += 1

    observed = len(rows)
    data: dict[str, object] = {
        "observed_row_count": observed if data_present else None,
        "grid_field_present_counts": {field: int(field in grid) for field in sorted(_GRID_FIELDS)},
        "grid_field_valid_type_counts": {
            "totalRows": int("totalRows" in grid and type(grid.get("totalRows")) is int
                              and 0 <= grid.get("totalRows") < 2 ** 63),
            "currentPage": int("currentPage" in grid and type(current_page) is int
                                and current_page == 1),
            "currentSize": int("currentSize" in grid and type(current_size) is int
                                and 0 <= current_size <= 100),
            "data": int(data_present and isinstance(rows, list)),
        },
        "field_present_row_counts": field_present,
        "field_valid_type_row_counts": field_type_valid,
        "field_missing_row_counts": field_missing,
        "field_invalid_row_counts": field_invalid,
    }
    return {
        "data": data,
        "missing_field_count": missing,
        "invalid_field_count": invalid,
        "unknown_field_count": unknown,
        "partial": bool(missing or invalid or unknown or not data_present
                         or total_rows is None or total_rows > observed),
    }
