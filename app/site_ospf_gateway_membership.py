"""Redacted membership projection for an inventoried site gateway."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any
import re

MAX_OSPF_DEVICE_ROWS = 1_000
_MAC = re.compile(r"(?:(?:[0-9A-Fa-f]{2}:){5}|(?:[0-9A-Fa-f]{2}-){5})[0-9A-Fa-f]{2}")


def project_ospf_gateway_membership(result: object, gateway_mac: object) -> dict[str, Any]:
    """Compare a bound gateway MAC in memory and return only membership state."""
    if not isinstance(gateway_mac, str) or _MAC.fullmatch(gateway_mac) is None:
        return {"membership_state": "unknown", "list_state": "invalid_binding",
                "target_row_count": None, "partial": True}
    if not isinstance(result, list):
        return {"membership_state": "unknown", "list_state": "invalid_or_unavailable",
                "target_row_count": None, "partial": True}
    if len(result) > MAX_OSPF_DEVICE_ROWS:
        return {"membership_state": "unknown", "list_state": "over_limit",
                "target_row_count": None, "partial": True}

    wanted = gateway_mac.replace(":", "").replace("-", "").casefold()
    matches = 0
    for row in result:
        if not isinstance(row, Mapping):
            return {"membership_state": "unknown", "list_state": "incomplete",
                    "target_row_count": None, "partial": True}
        row_mac = row.get("mac")
        if not isinstance(row_mac, str) or _MAC.fullmatch(row_mac) is None:
            return {"membership_state": "unknown", "list_state": "incomplete",
                    "target_row_count": None, "partial": True}
        if row_mac.replace(":", "").replace("-", "").casefold() == wanted:
            matches += 1
    if matches == 1:
        state = "member"
    elif matches == 0:
        state = "not_member"
    else:
        state = "unknown"
    return {"membership_state": state,
            "list_state": "valid" if matches < 2 else "duplicate_match",
            "target_row_count": len(result), "partial": matches > 1}
