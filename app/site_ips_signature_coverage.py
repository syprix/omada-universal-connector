"""Bounded, content-free coverage for the documented site IPS signature grid."""
from __future__ import annotations

from typing import Any


MAX_SIGNATURE_PAGE_SIZE = 100
MAX_SIGNATURE_PAGES = 10
MAX_SIGNATURE_ROWS = MAX_SIGNATURE_PAGE_SIZE * MAX_SIGNATURE_PAGES
MAX_ROW_FIELDS = 64

SIGNATURE_FIELD_TYPES = {
    "category": "int32",
    "classification": "string",
    "direction": "int32",
    "id": "string",
    "service": "string",
    "sid": "int64",
    "signature": "string",
    "trafficSource": "string",
    "trafficType": "int32",
    "type": "int32",
}


class SiteIpsSignatureCoverageError(ValueError):
    """The paged IPS signature response is outside safe projection bounds."""


def empty_field_coverage() -> dict[str, dict[str, int]]:
    return {
        field: {"present": 0, "type_valid": 0, "missing": 0, "null": 0, "invalid": 0}
        for field in SIGNATURE_FIELD_TYPES
    }


def _type_valid(value: Any, expected: str) -> bool:
    if expected in {"int32", "int64"}:
        return type(value) is int and -(1 << 63) <= value < (1 << 63) and (
            expected == "int64" or -(1 << 31) <= value < (1 << 31))
    return isinstance(value, str)


def accumulate_signature_rows(rows: Any, coverage: dict[str, dict[str, int]]) -> dict[str, int]:
    """Read only row shape and field types; never serialize or return field values."""
    if not isinstance(rows, list) or len(rows) > MAX_SIGNATURE_PAGE_SIZE:
        raise SiteIpsSignatureCoverageError("response_invalid")
    counts = {"record_count": len(rows), "invalid_record_count": 0, "unknown_field_count": 0}
    for row in rows:
        if not isinstance(row, dict) or len(row) > MAX_ROW_FIELDS:
            counts["invalid_record_count"] += 1
            continue
        counts["unknown_field_count"] += len(set(row) - set(SIGNATURE_FIELD_TYPES))
        for field, expected in SIGNATURE_FIELD_TYPES.items():
            state = coverage[field]
            if field not in row:
                state["missing"] += 1
                continue
            state["present"] += 1
            value = row[field]
            if value is None:
                state["null"] += 1
            elif _type_valid(value, expected):
                state["type_valid"] += 1
            else:
                state["invalid"] += 1
    return counts


def project_signature_inventory(
    *, coverage: dict[str, dict[str, int]], record_count: int,
    invalid_record_count: int, unknown_field_count: int, page_count: int,
    reported_total_count: int | None, truncated: bool,
) -> dict[str, object]:
    """Build the only allowed output shape for the sensitive signature catalog."""
    invalid_field_count = sum(state["invalid"] + state["null"] for state in coverage.values())
    missing_field_count = sum(state["missing"] for state in coverage.values())
    return {
        "data": {
            "record_count": min(record_count, MAX_SIGNATURE_ROWS),
            "reported_total_count": reported_total_count,
            "page_count": min(page_count, MAX_SIGNATURE_PAGES),
            "field_coverage": coverage,
            "missing_field_count": missing_field_count,
            "invalid_field_count": invalid_field_count,
            "invalid_record_count": invalid_record_count,
            "unknown_field_count": unknown_field_count,
            "omitted_record_count": max(0, (reported_total_count or 0) - record_count),
        },
        "partial": bool(truncated or invalid_record_count or unknown_field_count
                         or missing_field_count or invalid_field_count),
    }
