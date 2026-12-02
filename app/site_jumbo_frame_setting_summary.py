"""Redacted projection for the site's configured jumbo-frame size."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

MIN_JUMBO_FRAME_SIZE = 1518
MAX_JUMBO_FRAME_SIZE = 9216
INT32_MIN = -(1 << 31)
INT32_MAX = (1 << 31) - 1
MISSING_JUMBO_RESULT = object()


class SiteJumboFrameSettingError(ValueError):
    """Raised when a successful source has an unsupported result container."""


def project_site_jumbo_frame_setting(result: Any) -> dict[str, object]:
    """Return the configured size only when it is a documented in-range int32."""
    if result is MISSING_JUMBO_RESULT:
        return {"source_state": "result_missing", "size_state": "unknown",
                "size_bytes": None, "partial": True,
                "field_values_returned": False}
    if result is None:
        return {"source_state": "result_null", "size_state": "unknown",
                "size_bytes": None, "partial": True,
                "field_values_returned": False}
    if not isinstance(result, Mapping):
        raise SiteJumboFrameSettingError("result_invalid")

    if "size" not in result:
        state = "missing"
        size = None
    else:
        value = result["size"]
        if value is None:
            state, size = "null", None
        elif type(value) is not int or not INT32_MIN <= value <= INT32_MAX:
            state, size = "invalid", None
        elif not MIN_JUMBO_FRAME_SIZE <= value <= MAX_JUMBO_FRAME_SIZE:
            state, size = "out_of_range", None
        else:
            state, size = "valid", value

    unknown_count = min(32, len(set(result) - {"size"}))
    if unknown_count and state == "valid":
        partial = True
    else:
        partial = state != "valid" or unknown_count > 0
    return {"source_state": "object", "size_state": state,
            "size_bytes": size, "unknown_field_count": unknown_count,
            "partial": bool(partial), "field_values_returned": size is not None}
