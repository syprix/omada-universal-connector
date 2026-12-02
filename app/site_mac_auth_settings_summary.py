"""Redacted projection for site-level MAC-Based Authentication settings."""
from __future__ import annotations

from typing import Any


class MacAuthSettingsError(ValueError):
    """Raised when the documented settings object is malformed."""


_FIELDS = {
    "enable": "boolean",
    "ssids": "array",
    "radiusProfileId": "string",
    "mabEnable": "boolean",
    "macFormat": "int32",
    "emptyPwdEnable": "boolean",
    "nasId": "string",
}
_INT32_MIN = -(2 ** 31)
_INT32_LIMIT = 2 ** 31


def summarize_site_mac_auth_settings(result: Any) -> dict[str, object]:
    """Return only enable and field presence/type states; never source values."""
    if not isinstance(result, dict) or len(result) > 16:
        raise MacAuthSettingsError("response_invalid")

    missing = 0
    invalid = 0
    unknown = len(set(result) - set(_FIELDS))
    field_states: dict[str, dict[str, object]] = {}
    enable: bool | None = None
    enable_state = "unknown"

    for field, expected in _FIELDS.items():
        if field not in result:
            missing += 1
            field_states[field] = {"present": False, "type_state": "missing"}
            continue

        value = result[field]
        if value is None:
            valid = False
            state = "null"
        elif expected == "string":
            valid = isinstance(value, str)
            state = "valid" if valid else "invalid"
        elif expected == "boolean":
            valid = type(value) is bool
            state = "valid" if valid else "invalid"
        elif expected == "array":
            valid = isinstance(value, list)
            state = "valid" if valid else "invalid"
        else:
            valid = type(value) is int and _INT32_MIN <= value < _INT32_LIMIT
            state = "valid" if valid else "invalid"

        field_states[field] = {"present": True, "type_state": state}
        if not valid:
            invalid += 1
        if field == "enable" and valid:
            enable = value
            enable_state = "enabled" if value else "disabled"

    return {
        "data": {"enable": enable, "enable_state": enable_state,
                 "field_states": field_states},
        "missing_optional_field_count": missing,
        "invalid_field_count": invalid,
        "unknown_field_count": unknown,
        # Every documented property is optional; absence alone is not partial.
        "partial": bool(invalid or unknown),
    }
