"""Redacted first-page summary for one inventoried device incident grid."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

MAX_INCIDENT_ROWS = 100
MAX_GRID_FIELDS = 32

_GRID_FIELDS = {
    "totalRows": "int64",
    "currentPage": "int32",
    "currentSize": "int32",
    "data": "array",
    "statistic": "object",
}
_ROW_FIELDS = {
    "anomalyCode": "string",
    "category": "int32",
    "level": "int32",
    "titleParams": "object",
    "contentParams": "object",
    "objectType": "string",
    "object": "array",
    "count": "int32",
    "lastTime": "int64",
    "firstTime": "int64",
    "status": "int32",
    "devices": "object",
    "clients": "object",
    "influencingDevices": "array",
    "influencingClients": "array",
    "causes": "array",
}
_INT32_MIN = -(2 ** 31)
_INT32_LIMIT = 2 ** 31
_INT64_MIN = -(2 ** 63)
_INT64_LIMIT = 2 ** 63


def _type_state(value: object, expected: str) -> str:
    if value is None:
        return "null"
    if expected == "string":
        return "valid" if isinstance(value, str) else "invalid"
    if expected == "object":
        return "valid" if isinstance(value, Mapping) else "invalid"
    if expected == "array":
        return "valid" if isinstance(value, list) else "invalid"
    if expected == "int32":
        return ("valid" if type(value) is int and _INT32_MIN <= value < _INT32_LIMIT
                else "invalid")
    if expected == "int64":
        return ("valid" if type(value) is int and _INT64_MIN <= value < _INT64_LIMIT
                else "invalid")
    return "invalid"


def _single_field_state(source: Mapping[str, object], field: str,
                        expected: str) -> dict[str, object]:
    if field not in source:
        return {"present": False, "type_state": "missing"}
    return {"present": True, "type_state": _type_state(source[field], expected)}


def project_device_incident_grid(result: object) -> dict[str, Any]:
    """Count only schema field states and delivered rows; discard every source value."""
    if not isinstance(result, Mapping) or len(result) > MAX_GRID_FIELDS:
        return {
            "source_state": "invalid_grid",
            "row_count": None,
            "grid_field_states": {},
            "row_field_coverage": {},
            "malformed_row_count": 0,
            "unknown_grid_field_count": 0,
            "unknown_row_field_count": 0,
            "omitted_from_projection_count": 0,
            "partial": True,
        }

    grid_states = {
        field: _single_field_state(result, field, expected)
        for field, expected in _GRID_FIELDS.items()
    }
    unknown_grid = min(MAX_GRID_FIELDS, len(set(result) - set(_GRID_FIELDS)))
    malformed_rows = 0
    unknown_rows = 0
    omitted = 0
    partial = unknown_grid > 0
    for field, state in grid_states.items():
        if state["type_state"] == "invalid" or state["type_state"] == "null":
            partial = True

    raw_rows = result.get("data")
    if not isinstance(raw_rows, list):
        return {
            "source_state": "missing_data" if "data" not in result else "invalid_data",
            "row_count": None,
            "grid_field_states": grid_states,
            "row_field_coverage": {},
            "malformed_row_count": 0,
            "unknown_grid_field_count": unknown_grid,
            "unknown_row_field_count": 0,
            "omitted_from_projection_count": 0,
            "partial": True,
        }

    if len(raw_rows) > MAX_INCIDENT_ROWS:
        omitted = len(raw_rows) - MAX_INCIDENT_ROWS
        partial = True
    bounded_rows = raw_rows[:MAX_INCIDENT_ROWS]
    coverage = {
        field: {"present_count": 0, "missing_count": 0, "null_count": 0,
                "type_valid_count": 0, "type_invalid_count": 0}
        for field in _ROW_FIELDS
    }
    for row in bounded_rows:
        if not isinstance(row, Mapping):
            malformed_rows += 1
            partial = True
            continue
        unknown_rows += min(MAX_GRID_FIELDS, len(set(row) - set(_ROW_FIELDS)))
        for field, expected in _ROW_FIELDS.items():
            counts = coverage[field]
            if field not in row:
                counts["missing_count"] += 1
                continue
            counts["present_count"] += 1
            state = _type_state(row[field], expected)
            if state == "valid":
                counts["type_valid_count"] += 1
            else:
                counts["type_invalid_count"] += 1
                partial = True
            # Nested objects, arrays, codes, timestamps, values, and row keys are
            # intentionally not inspected or copied.
    if unknown_rows:
        partial = True
    if malformed_rows:
        partial = True

    return {
        "source_state": "valid_grid",
        "row_count": len(bounded_rows),
        "grid_field_states": grid_states,
        "row_field_coverage": coverage,
        "malformed_row_count": malformed_rows,
        "unknown_grid_field_count": unknown_grid,
        "unknown_row_field_count": unknown_rows,
        "omitted_from_projection_count": omitted,
        "partial": bool(partial),
    }
