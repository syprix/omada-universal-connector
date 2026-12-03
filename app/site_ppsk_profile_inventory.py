"""Redacted aggregate coverage for the fixed site PPSK profile list."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

MAX_PPSK_PROFILE_ROWS = 1000
_MAX_FIELDS = 16
_FIELDS = ("id", "profileName", "ssid")
_MISSING = object()


class SitePpskProfileInventoryError(ValueError):
    """Raised when the documented list response exceeds its bounded shape."""


def _coverage() -> dict[str, int]:
    return {"present": 0, "type_valid": 0, "missing": 0, "invalid": 0}


def project_site_ppsk_profile_inventory(raw: object) -> dict[str, Any]:
    """Report bounded schema counts without returning profile or SSID values."""
    if not isinstance(raw, list) or len(raw) > 100_000:
        raise SitePpskProfileInventoryError("response_invalid")

    inspected = raw[:MAX_PPSK_PROFILE_ROWS]
    coverage = {field: _coverage() for field in _FIELDS}
    valid_rows = invalid_rows = unknown_field_count = ssid_array_item_count = 0
    for row in inspected:
        if not isinstance(row, Mapping) or len(row) > _MAX_FIELDS:
            invalid_rows += 1
            continue
        unknown_field_count += sum(key not in _FIELDS for key in row)
        row_valid = True
        for field in _FIELDS:
            value = row.get(field, _MISSING)
            item = coverage[field]
            if value is _MISSING:
                item["missing"] += 1
                if field == "profileName":
                    row_valid = False
                continue
            item["present"] += 1
            valid = (isinstance(value, str) if field in {"id", "profileName"}
                     else isinstance(value, list))
            if valid:
                item["type_valid"] += 1
                if field == "ssid":
                    # The array is opaque; its entries are never inspected.
                    ssid_array_item_count += len(value)
            else:
                item["invalid"] += 1
                row_valid = False
        if row_valid:
            valid_rows += 1
        else:
            invalid_rows += 1

    omitted = len(raw) - len(inspected)
    invalid_field_count = sum(item["invalid"] for item in coverage.values())
    missing_field_count = sum(item["missing"] for item in coverage.values())
    return {
        "source_state": "empty" if not raw else "nonempty",
        "row_count": len(raw),
        "inspected_row_count": len(inspected),
        "omitted_row_count": omitted,
        "valid_row_count": valid_rows,
        "invalid_row_count": invalid_rows,
        "field_coverage": coverage,
        "missing_field_count": missing_field_count,
        "invalid_field_count": invalid_field_count,
        "unknown_field_count": unknown_field_count,
        "ssid_array_item_count": ssid_array_item_count,
        "partial": bool(omitted or invalid_rows or invalid_field_count or unknown_field_count),
        "profile_ids_names_and_ssid_contents_returned": False,
    }
