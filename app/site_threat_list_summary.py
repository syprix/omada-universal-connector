"""Bounded, content-free projection for the site IPS threat list."""
from __future__ import annotations

from typing import Any

PAGE_SIZE = 100
ROW_FIELDS = {
    "id": "string",
    "time": "int64",
    "srcCountry": "string",
    "service": "string",
    "severity": "int32",
    "category": "int32",
    "classification": "string",
}
SEVERITY_VALUES = range(5)


class SiteThreatListError(ValueError):
    """The threat-list response cannot be summarized safely."""


def _valid_value(value: Any, expected: str) -> bool:
    if expected == "string":
        return isinstance(value, str)
    if expected == "int32":
        return type(value) is int and -(1 << 31) <= value < (1 << 31)
    if expected == "int64":
        return type(value) is int and -(1 << 63) <= value < (1 << 63)
    return False


def project_site_threat_list(result: object, *, page_size: int = PAGE_SIZE) -> dict[str, object]:
    """Return counts only. Never return or format a threat row or its values."""
    if not isinstance(result, dict) or len(result) > 16:
        raise SiteThreatListError("response_invalid")
    rows = result.get("data")
    total = result.get("totalRows")
    current_page = result.get("currentPage")
    current_size = result.get("currentSize")
    if (type(total) is not int or not 0 <= total < (1 << 63)
            or type(current_page) is not int or current_page != 1
            or type(current_size) is not int or current_size != page_size
            or not isinstance(rows, list) or len(rows) > page_size
            or len(rows) > total):
        raise SiteThreatListError("response_invalid")

    severity_counts = {str(value): 0 for value in SEVERITY_VALUES}
    invalid_rows = 0
    unknown_rows = 0
    unknown_field_count = 0
    for row in rows:
        if not isinstance(row, dict) or len(row) > 32:
            invalid_rows += 1
            continue
        unknown_field_count += len(set(row) - set(ROW_FIELDS))
        row_invalid = (set(row) != set(ROW_FIELDS) or
                       any(not _valid_value(row.get(field), expected)
                           for field, expected in ROW_FIELDS.items()))
        if row_invalid:
            invalid_rows += 1
            continue
        severity = row["severity"]
        if severity in SEVERITY_VALUES:
            severity_counts[str(severity)] += 1
        else:
            unknown_rows += 1

    missing_rows = total > len(rows)
    return {
        "data": {
            "record_count": len(rows),
            "reported_total_count": total,
            "requested_page_size": page_size,
            "severity_counts": severity_counts,
            "unknown_severity_count": unknown_rows,
            "unknown_field_count": unknown_field_count,
            "invalid_record_count": invalid_rows,
            "omitted_record_count": max(0, total - len(rows)),
        },
        "partial": bool(missing_rows or invalid_rows or unknown_rows or unknown_field_count),
    }
