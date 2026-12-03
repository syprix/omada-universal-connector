"""Bounded, content-free coverage for the documented site IPS block-list grid."""
from __future__ import annotations

from typing import Any

PAGE_SIZE = 100
ROW_FIELDS = ("id", "name", "sourceIp", "destination", "sourceLocation")


class SiteIpsBlockListCoverageError(ValueError):
    """The response is outside the safe block-list projection bounds."""


def project_block_list(result: Any) -> dict[str, object]:
    """Project one already validated page; never copy or stringify source values."""
    if not isinstance(result, dict) or len(result) > 16:
        raise SiteIpsBlockListCoverageError("response_invalid")
    total = result.get("totalRows")
    page = result.get("currentPage")
    size = result.get("currentSize")
    rows = result.get("data")
    if (type(total) is not int or not 0 <= total < (1 << 63)
            or type(page) is not int or page != 1
            or type(size) is not int
            or not isinstance(rows, list) or len(rows) > PAGE_SIZE
            or size not in (len(rows), PAGE_SIZE) or len(rows) > total):
        raise SiteIpsBlockListCoverageError("response_invalid")

    fields = {name: {"present": 0, "type_valid": 0, "missing": 0,
                     "null": 0, "invalid": 0} for name in ROW_FIELDS}
    invalid_rows = unknown_fields = 0
    for row in rows:
        if not isinstance(row, dict) or len(row) > 32:
            invalid_rows += 1
            continue
        unknown_fields += len(set(row) - set(ROW_FIELDS))
        for name in ROW_FIELDS:
            state = fields[name]
            if name not in row:
                state["missing"] += 1
            else:
                state["present"] += 1
                value = row[name]
                if value is None:
                    state["null"] += 1
                elif isinstance(value, str):
                    state["type_valid"] += 1
                else:
                    state["invalid"] += 1
    invalid_fields = sum(x["invalid"] + x["null"] for x in fields.values())
    return {
        "data": {
            "record_count": len(rows), "reported_total_count": total,
            "page": 1, "page_size": PAGE_SIZE, "pages_read": 1,
            "field_coverage": fields, "invalid_record_count": invalid_rows,
            "unknown_field_count": unknown_fields,
            "omitted_record_count": total - len(rows),
        },
        "partial": bool(total > len(rows) or invalid_rows or unknown_fields or invalid_fields),
    }
