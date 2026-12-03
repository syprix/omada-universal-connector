"""Bounded, content-free coverage for the documented site gateway ACL grid."""
from __future__ import annotations

from typing import Any

PAGE_SIZE = 100

# Expected JSON types are from the three local manufacturer exports. Array
# contents are intentionally opaque; the projection only checks the container.
ROW_FIELD_TYPES = {
    "id": str,
    "index": int,
    "status": bool,
    "description": str,
    "direction": int,
    "policy": int,
    "protocol": int,
    "sourceList": list,
    "sourcePort": str,
    "destinationList": list,
    "destinationPort": str,
    "logStatus": bool,
    "hitCounts": int,
}
REQUIRED_FIELDS = frozenset({
    "id", "index", "status", "description", "direction", "policy",
    "protocol", "sourceList", "destinationList", "logStatus",
})
INT32_FIELDS = frozenset({"index", "direction", "policy", "protocol", "hitCounts"})


class SiteGatewayCustomAclInventoryError(ValueError):
    """The response is outside the safe one-page ACL inventory bounds."""


def project_custom_acl_grid(result: Any) -> dict[str, object]:
    """Return page and field coverage counts without returning rule content."""
    if not isinstance(result, dict) or len(result) > 12:
        raise SiteGatewayCustomAclInventoryError("response_invalid")
    total, page, size, rows = (result.get("totalRows"), result.get("currentPage"),
                               result.get("currentSize"), result.get("data"))
    if (type(total) is not int or not 0 <= total < (1 << 63)
            or type(page) is not int or page != 1
            or type(size) is not int
            or not isinstance(rows, list) or len(rows) > PAGE_SIZE
            or size not in (len(rows), PAGE_SIZE) or len(rows) > total):
        raise SiteGatewayCustomAclInventoryError("response_invalid")

    coverage = {name: {"present": 0, "type_valid": 0, "missing": 0,
                       "null": 0, "invalid": 0}
                for name in ROW_FIELD_TYPES}
    unknown_grid_fields = len(set(result) - {"totalRows", "currentPage", "currentSize", "data"})
    invalid_rows = unknown_fields = missing_required = 0
    for row in rows:
        if not isinstance(row, dict) or len(row) > 40:
            invalid_rows += 1
            continue
        unknown_fields += len(set(row) - set(ROW_FIELD_TYPES))
        missing_required += len(REQUIRED_FIELDS - row.keys())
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
                # bool is an int subclass in Python but not a documented int32.
                if type(value) is int and (field not in INT32_FIELDS or -(1 << 31) <= value < (1 << 31)):
                    state["type_valid"] += 1
                else:
                    state["invalid"] += 1
            elif isinstance(value, expected):
                state["type_valid"] += 1
            else:
                state["invalid"] += 1

    invalid_fields = sum(item["invalid"] + item["null"] for item in coverage.values())
    return {
        "data": {
            "record_count": len(rows), "reported_total_count": total,
            "page": 1, "page_size": PAGE_SIZE, "pages_read": 1,
            "field_coverage": coverage, "invalid_record_count": invalid_rows,
            "unknown_grid_field_count": unknown_grid_fields,
            "missing_required_field_count": missing_required,
            "unknown_field_count": unknown_fields,
            "omitted_record_count": total - len(rows),
        },
        "partial": bool(total > len(rows) or unknown_grid_fields or invalid_rows or missing_required
                        or unknown_fields or invalid_fields),
    }
