"""Redacted projection for the site's IP/MAC-binding general settings."""
from __future__ import annotations

from typing import Any


class SiteIpMacBindingGeneralSummaryError(ValueError):
    """Raised when the documented IP/MAC-binding object is malformed."""


_FIELDS = {
    "enable": "boolean",
    "lanIds": "array",
    "wanIds": "array",
    "imbPass": "boolean",
    "garp": "boolean",
    "interval": "interval",
}
_INT32_MAX = (1 << 31) - 1


def project_site_ip_mac_binding_general_summary(result: Any) -> dict[str, object]:
    if not isinstance(result, dict) or len(result) > 16:
        raise SiteIpMacBindingGeneralSummaryError("ip_mac_binding_result_invalid")

    data: dict[str, bool | None] = {"binding_enabled": None}
    coverage: dict[str, dict[str, int]] = {}
    unknown = sum(key not in _FIELDS for key in result)
    partial = bool(unknown)

    for field, expected in _FIELDS.items():
        counts = {"present": 0, "type_valid": 0, "missing": 0, "null": 0, "invalid": 0}
        if field not in result:
            counts["missing"] = 1
            partial = True
        else:
            counts["present"] = 1
            value = result[field]
            if value is None:
                counts["null"] = 1
                partial = True
            elif expected == "boolean":
                valid = type(value) is bool
                counts["type_valid"] = int(valid)
                counts["invalid"] = int(not valid)
                partial = partial or not valid
                if field == "enable" and valid:
                    data["binding_enabled"] = value
            elif expected == "array":
                valid = isinstance(value, list)
                counts["type_valid"] = int(valid)
                counts["invalid"] = int(not valid)
                partial = partial or not valid
            else:
                valid = type(value) is int and 1 <= value <= 10_000 and value <= _INT32_MAX
                counts["type_valid"] = int(valid)
                counts["invalid"] = int(not valid)
                partial = partial or not valid
        coverage[field] = counts

    if coverage["enable"]["missing"] or coverage["enable"]["null"] or coverage["enable"]["invalid"]:
        partial = True
    return {
        "data": data,
        "field_coverage": coverage,
        "unknown_field_count": unknown,
        "partial": partial,
    }
