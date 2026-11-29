"""Bounded projection of documented voucher-group amount limits."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any


MAX_VOUCHER_GROUP_CONFIG_LIMIT_ROWS = 100
_INT32_MIN = -(1 << 31)
_INT32_MAX = (1 << 31) - 1
MISSING_VOUCHER_GROUP_CONFIG_LIMIT_RESULT = object()


class VoucherGroupConfigLimitError(ValueError):
    """The controller response is outside the documented bounded shape."""


def project_voucher_group_config_limit(result: object) -> dict[str, Any]:
    """Return only validated amountLimit values and redacted shape counts."""
    if result is MISSING_VOUCHER_GROUP_CONFIG_LIMIT_RESULT:
        return {
            "source_state": "result_missing",
            "reported_entry_count": None,
            "amount_limit_values": [],
            "amount_limit_missing_count": 0,
            "amount_limit_null_count": 0,
            "amount_limit_invalid_count": 0,
            "invalid_row_count": 0,
            "invalid_container_count": 0,
            "unknown_field_count": 0,
            "partial": True,
        }
    if result is None:
        return {
            "source_state": "result_null",
            "reported_entry_count": None,
            "amount_limit_values": [],
            "amount_limit_missing_count": 0,
            "amount_limit_null_count": 0,
            "amount_limit_invalid_count": 0,
            "invalid_row_count": 0,
            "invalid_container_count": 0,
            "unknown_field_count": 0,
            "partial": True,
        }
    if isinstance(result, Mapping):
        if (len(result) == 1 and "amountLimit" in result
                and type(result["amountLimit"]) is int
                and _INT32_MIN <= result["amountLimit"] <= _INT32_MAX):
            return {
                "source_state": "single_object",
                "reported_entry_count": 1,
                "amount_limit_values": [result["amountLimit"]],
                "amount_limit_missing_count": 0,
                "amount_limit_null_count": 0,
                "amount_limit_invalid_count": 0,
                "invalid_row_count": 0,
                "invalid_container_count": 0,
                "unknown_field_count": 0,
                "partial": False,
            }
    if not isinstance(result, list):
        return {
            "source_state": "result_invalid",
            "reported_entry_count": None,
            "amount_limit_values": [],
            "amount_limit_missing_count": 0,
            "amount_limit_null_count": 0,
            "amount_limit_invalid_count": 0,
            "invalid_row_count": 0,
            "invalid_container_count": 1,
            "unknown_field_count": 0,
            "partial": True,
        }
    if len(result) > MAX_VOUCHER_GROUP_CONFIG_LIMIT_ROWS:
        raise VoucherGroupConfigLimitError("rows_over_limit")

    if not result:
        return {
            "source_state": "empty",
            "reported_entry_count": 0,
            "amount_limit_values": [],
            "amount_limit_missing_count": 0,
            "amount_limit_null_count": 0,
            "amount_limit_invalid_count": 0,
            "invalid_row_count": 0,
            "invalid_container_count": 0,
            "unknown_field_count": 0,
            "partial": False,
        }

    values: list[int] = []
    missing = null = invalid = invalid_rows = unknown = 0
    partial = False
    for row in result:
        if (not isinstance(row, Mapping) or len(row) > 32 or
                any(not isinstance(key, str) for key in row)):
            invalid_rows += 1
            partial = True
            continue
        unknown += sum(key != "amountLimit" for key in row)
        if "amountLimit" not in row:
            missing += 1
            partial = True
            continue
        value = row["amountLimit"]
        if value is None:
            null += 1
            partial = True
        elif type(value) is int and _INT32_MIN <= value <= _INT32_MAX:
            values.append(value)
        else:
            invalid += 1
            partial = True
    partial = partial or bool(invalid_rows or unknown)
    return {
        "source_state": "list",
        "reported_entry_count": len(result),
        "amount_limit_values": values,
        "amount_limit_missing_count": missing,
        "amount_limit_null_count": null,
        "amount_limit_invalid_count": invalid,
        "invalid_row_count": invalid_rows,
        "invalid_container_count": 0,
        "unknown_field_count": unknown,
        "partial": partial,
    }
