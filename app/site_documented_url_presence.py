"""Redacted presence/type state for the documented site URL field."""
from __future__ import annotations

from typing import Any


def project_site_documented_url_presence(
        result: Any, *, result_present: bool = True,
        management_host_disabled: bool = False) -> dict[str, object]:
    """Classify the documented string field without retaining its value."""
    if management_host_disabled:
        state = "unavailable_management_host_disabled"
        field_present = None
        type_valid = None
    elif not result_present:
        state = "missing"
        field_present = False
        type_valid = None
    elif not isinstance(result, dict):
        state = "invalid"
        field_present = None
        type_valid = None
    elif "siteUrl" not in result:
        state = "missing"
        field_present = False
        type_valid = None
    else:
        value = result["siteUrl"]
        field_present = True
        type_valid = type(value) is str
        if not type_valid:
            state = "invalid"
        elif value == "":
            state = "empty"
        else:
            state = "present_nonempty"

    return {
        "data": {
            "site_url_state": state,
            "field_present": field_present,
            "type_valid": type_valid,
        },
    }
