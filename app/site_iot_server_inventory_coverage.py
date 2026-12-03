"""Value-free coverage for the fixed site IoT server grid."""
from __future__ import annotations

from typing import Any

PAGE_SIZE = 100
GRID_FIELDS = frozenset({"totalRows", "currentPage", "currentSize", "data"})
# Credential/client identifiers and endpoint URLs are recognized only so they
# can be counted as intentionally omitted. Their values are never read.
OMITTED_FIELDS = frozenset({"serverUrl_iotServer", "accessToken_iotServer", "clientId_iotServer"})
ROW_FIELD_TYPES = {
    "id": str,
    "name_iotServer": str,
    "enable_iotServer": bool,
    "serverType_iotServer": int,
    "deviceClasses_iotServer": list,
    "reportInterval_iotServer": int,
    "authentication_iotServer": int,
    "rssiFormat_iotServer": int,
    "filtersType_iotServer": list,
    "filters_iotServer": dict,
    "countOnly_iotServer": bool,
    "blePeriodicTelemetry_iotServer": bool,
    "rawData_iotServer": bool,
}
REQUIRED_FIELDS = frozenset({
    "name_iotServer", "enable_iotServer", "serverType_iotServer",
    "deviceClasses_iotServer", "authentication_iotServer", "rssiFormat_iotServer",
    "rawData_iotServer", "blePeriodicTelemetry_iotServer", "serverUrl_iotServer",
})
INT32_FIELDS = frozenset({"serverType_iotServer", "reportInterval_iotServer",
                          "authentication_iotServer", "rssiFormat_iotServer"})


class SiteIotServerInventoryCoverageError(ValueError):
    """The response is outside the documented bounded grid shape."""


def project_iot_server_grid(grid: Any) -> dict[str, object]:
    """Project one direct grid to aggregate shape counts without source values."""
    if not isinstance(grid, dict) or len(grid) > 8 or "result" in grid or "errorCode" in grid:
        raise SiteIotServerInventoryCoverageError("response_invalid")
    total, page, size, rows = (grid.get("totalRows"), grid.get("currentPage"),
                               grid.get("currentSize"), grid.get("data"))
    if (type(total) is not int or not 0 <= total < (1 << 63)
            or type(page) is not int or page != 1
            or type(size) is not int or size not in (PAGE_SIZE, len(rows) if isinstance(rows, list) else -1)
            or not isinstance(rows, list) or len(rows) > PAGE_SIZE or len(rows) > total):
        raise SiteIotServerInventoryCoverageError("response_invalid")

    coverage = {name: {"present": 0, "type_valid": 0, "missing": 0,
                       "null": 0, "invalid": 0} for name in ROW_FIELD_TYPES}
    missing_required = invalid_rows = unknown_fields = omitted_known_fields = 0
    for row in rows:
        if not isinstance(row, dict) or len(row) > len(ROW_FIELD_TYPES) + len(OMITTED_FIELDS) + 32:
            invalid_rows += 1
            continue
        keys = set(row)
        unknown_fields += len(keys - set(ROW_FIELD_TYPES) - OMITTED_FIELDS)
        omitted_known_fields += len(keys & OMITTED_FIELDS)
        missing_required += len(REQUIRED_FIELDS - keys)
        for field, expected in ROW_FIELD_TYPES.items():
            state = coverage[field]
            if field not in row:
                state["missing"] += 1
                continue
            state["present"] += 1
            value = row[field]
            if value is None:
                state["null"] += 1
            elif expected is int:
                if type(value) is int and (field not in INT32_FIELDS or -(1 << 31) <= value < (1 << 31)):
                    state["type_valid"] += 1
                else:
                    state["invalid"] += 1
            elif type(value) is expected:
                state["type_valid"] += 1
            else:
                state["invalid"] += 1

    unknown_grid = len(set(grid) - GRID_FIELDS)
    missing_grid = len(GRID_FIELDS - grid.keys())
    invalid_grid_types = sum((type(grid.get("totalRows")) is not int,
                              type(grid.get("currentPage")) is not int,
                              type(grid.get("currentSize")) is not int,
                              not isinstance(rows, list)))
    partial = bool(total > len(rows) or unknown_grid or missing_grid or invalid_grid_types
                   or invalid_rows or missing_required or unknown_fields
                   or any(state["null"] or state["invalid"] for state in coverage.values()))
    return {"data": {"record_count": len(rows), "reported_total_count": total,
                      "page": 1, "page_size": PAGE_SIZE, "pages_read": 1,
                      "grid_field_presence_count": len(GRID_FIELDS & grid.keys()),
                      "invalid_grid_field_count": invalid_grid_types,
                      "unknown_grid_field_count": unknown_grid,
                      "field_coverage": coverage, "invalid_record_count": invalid_rows,
                      "missing_required_field_count": missing_required,
                      "unknown_field_count": unknown_fields,
                      "intentionally_omitted_known_field_count": omitted_known_fields,
                      "omitted_record_count": total - len(rows)}, "partial": partial}
