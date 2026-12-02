"""Redacted presence/type coverage for the network wizard default network."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

_INT32_MIN = -(1 << 31)
_INT32_MAX = (1 << 31) - 1
_FIELD_TYPES = {
    "name": "string",
    "purpose": "int32",
    "igmpSnoopEnable": "boolean",
}
_MISSING = object()
MISSING_SITE_NETWORK_WIZARD_DEFAULT_RESULT = _MISSING


class SiteNetworkWizardDefaultNetworkError(ValueError):
    """Raised when the successful source has an unsupported result shape."""


def _empty_coverage() -> dict[str, dict[str, int]]:
    return {key: {"present": 0, "type_valid": 0, "missing": 0,
                  "null": 0, "invalid": 0} for key in _FIELD_TYPES}


def project_site_network_wizard_default_network_coverage(result: Any) -> dict[str, object]:
    """Return required-field presence and type counts without any source values."""
    if result is _MISSING:
        return {"source_state": "result_missing", "field_coverage": _empty_coverage(),
                "partial": True, "field_values_returned": False}
    if result is None:
        return {"source_state": "result_null", "field_coverage": _empty_coverage(),
                "partial": True, "field_values_returned": False}
    if not isinstance(result, Mapping):
        raise SiteNetworkWizardDefaultNetworkError("result_invalid")

    coverage = _empty_coverage()
    for key, expected in _FIELD_TYPES.items():
        counts = coverage[key]
        if key not in result:
            counts["missing"] = 1
            continue
        counts["present"] = 1
        value = result[key]
        if value is None:
            counts["null"] = 1
            continue
        if expected == "string":
            valid = isinstance(value, str)
        elif expected == "boolean":
            valid = type(value) is bool
        else:
            valid = type(value) is int and _INT32_MIN <= value <= _INT32_MAX
        counts["type_valid"] = int(valid)
        counts["invalid"] = int(not valid)

    partial = any(counts["missing"] or counts["null"] or counts["invalid"]
                  for counts in coverage.values())
    return {"source_state": "object", "field_coverage": coverage,
            "partial": partial, "field_values_returned": False}
