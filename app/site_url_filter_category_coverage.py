"""Redacted coverage for the site's URL-filter category reference object."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

MAX_URL_FILTER_CATEGORIES = 1000


class UrlFilterCategoryError(ValueError):
    """Invalid or oversized category response shape."""


def summarize_url_filter_categories(payload: object) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        raise UrlFilterCategoryError("input_invalid")

    category_state = "missing"
    category_count: int | None = None
    partial = False
    if "categories" in payload:
        categories = payload["categories"]
        if isinstance(categories, Mapping):
            if len(categories) > MAX_URL_FILTER_CATEGORIES:
                raise UrlFilterCategoryError("categories_over_limit")
            category_state = "object"
            category_count = len(categories)
        elif categories is None:
            category_state = "null"
            partial = True
        else:
            category_state = "invalid"
            partial = True
    else:
        partial = True

    protocol_state = "missing"
    if "protocolVer" in payload:
        value = payload["protocolVer"]
        if isinstance(value, str):
            protocol_state = "string"
        elif value is None:
            protocol_state = "null"
        else:
            protocol_state = "invalid"
            partial = True

    return {
        "status": "partial" if partial else "ok",
        "resource": "site_url_filter_category_coverage",
        "category_container_state": category_state,
        "reported_category_count": category_count,
        "protocol_version_state": protocol_state,
        "category_values_returned": False,
        "partial": partial,
    }
