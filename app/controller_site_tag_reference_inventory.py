"""Bounded, value-free projection of controller site-tag reference rows."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any


MAX_SITE_TAG_REFERENCE_ROWS = 256
_FIELDS = ("tagId", "name")


class ControllerSiteTagReferenceInventoryError(ValueError):
    """Raised when the documented site-tag array is malformed or too large."""


def project_site_tag_reference_inventory(rows: Any) -> dict[str, object]:
    if not isinstance(rows, list) or len(rows) > MAX_SITE_TAG_REFERENCE_ROWS:
        raise ControllerSiteTagReferenceInventoryError("response_invalid")

    coverage = {
        field: {"present_count": 0, "string_type_count": 0, "missing_count": 0,
                "null_count": 0, "invalid_type_count": 0}
        for field in _FIELDS
    }
    invalid_row_count = 0
    unknown_field_count = 0
    for row in rows:
        if (not isinstance(row, Mapping) or len(row) > 16
                or any(not isinstance(key, str) for key in row)):
            invalid_row_count += 1
            continue
        unknown_field_count += sum(key not in _FIELDS for key in row)
        for field in _FIELDS:
            field_coverage = coverage[field]
            if field not in row:
                field_coverage["missing_count"] += 1
                continue
            field_coverage["present_count"] += 1
            value = row[field]
            if value is None:
                field_coverage["null_count"] += 1
            elif type(value) is str:
                field_coverage["string_type_count"] += 1
            else:
                field_coverage["invalid_type_count"] += 1

    partial = bool(invalid_row_count or unknown_field_count or any(
        counts["null_count"] or counts["invalid_type_count"]
        for counts in coverage.values()))
    return {
        "source_state": "empty" if not rows else "list",
        "row_count": len(rows),
        "tag_id_coverage": coverage["tagId"],
        "name_coverage": coverage["name"],
        "invalid_row_count": invalid_row_count,
        "unknown_field_count": unknown_field_count,
        "partial": partial,
        "tag_values_returned": False,
        "site_assignments_returned": False,
    }
