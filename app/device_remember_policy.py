"""Redacted projection of an inventory-bound device remember policy."""
from __future__ import annotations

from collections.abc import Mapping

_POLICIES = {0: "disabled", 1: "enabled", 2: "follow_site"}


class DeviceRememberPolicyError(ValueError):
    """Raised when the documented policy value is missing or invalid."""


def project_device_remember_policy(result: object) -> dict[str, object]:
    if not isinstance(result, Mapping) or len(result) > 8:
        raise DeviceRememberPolicyError("result_invalid")
    value = result.get("remember")
    if type(value) is not int or value not in _POLICIES:
        raise DeviceRememberPolicyError("remember_invalid")
    return {"remember_policy": _POLICIES[value]}
