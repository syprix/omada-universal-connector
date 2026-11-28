"""Redacted coverage for the documented site portal logout-enabled list."""
from __future__ import annotations

from typing import Any


MAX_LOGOUT_ENABLED_ROWS = 256


def project_site_portal_logout_enabled(result: Any, *, present: bool = True) -> dict[str, object]:
    """Count only response shape and string types; never retain list values."""
    if not present:
        return {
            "data": {
                "source_state": "missing",
                "row_count": None,
                "string_count": None,
                "non_string_count": None,
            },
            "partial": True,
        }
    if not isinstance(result, list):
        return {
            "data": {
                "source_state": "malformed",
                "row_count": None,
                "string_count": None,
                "non_string_count": None,
            },
            "partial": True,
        }
    if len(result) > MAX_LOGOUT_ENABLED_ROWS:
        return {
            "data": {
                "source_state": "over_limit",
                "row_count": MAX_LOGOUT_ENABLED_ROWS + 1,
                "string_count": None,
                "non_string_count": None,
            },
            "partial": True,
        }

    string_count = sum(1 for item in result if isinstance(item, str))
    non_string_count = len(result) - string_count
    state = "empty" if not result else "present"
    return {
        "data": {
            "source_state": state,
            "row_count": len(result),
            "string_count": string_count,
            "non_string_count": non_string_count,
        },
        "partial": bool(non_string_count),
    }
