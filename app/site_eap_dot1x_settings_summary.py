"""Redacted projection for site-level EAP 802.1X settings."""
from __future__ import annotations

from typing import Any


class EapDot1xSettingsError(ValueError):
    """Raised when the documented settings object is malformed."""


_FIELDS = {
    "enable": "boolean",
    "radiusProfileId": "string",
    "macFormat": "int32",
    "guestVlanSetting": "object",
}
_INT32_MIN = -(2 ** 31)
_INT32_MAX = 2 ** 31


def summarize_site_eap_dot1x_settings(result: Any) -> dict[str, object]:
    """Return the enable flag and presence/type states, never source values."""
    if not isinstance(result, dict) or len(result) > 16:
        raise EapDot1xSettingsError("response_invalid")

    missing = 0
    invalid = 0
    unknown = len(set(result) - set(_FIELDS))
    raw_enable = result.get("enable")
    if "enable" not in result:
        missing += 1
        enable = None
        enable_state = "unknown"
    elif type(raw_enable) is bool:
        enable = raw_enable
        enable_state = "enabled" if raw_enable else "disabled"
    else:
        invalid += 1
        enable = None
        enable_state = "unknown"

    optional_fields: dict[str, dict[str, object]] = {}
    for field in ("radiusProfileId", "macFormat", "guestVlanSetting"):
        expected = _FIELDS[field]
        if field not in result:
            optional_fields[field] = {"present": False, "type_state": "missing"}
            continue
        value = result[field]
        if expected == "string":
            valid = isinstance(value, str)
        elif expected == "int32":
            valid = type(value) is int and _INT32_MIN <= value < _INT32_MAX
        else:
            valid = isinstance(value, dict)
        optional_fields[field] = {
            "present": True,
            "type_state": "valid" if valid else "invalid",
        }
        if not valid:
            invalid += 1

    return {
        "data": {"enable": enable, "enable_state": enable_state,
                 "optional_field_states": optional_fields},
        "missing_field_count": missing,
        "invalid_field_count": invalid,
        "unknown_field_count": unknown,
        "partial": bool(missing or invalid or unknown),
    }
