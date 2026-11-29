from __future__ import annotations

import unittest

from app.site_hotspot_voucher_group_config_limit import (
    MAX_VOUCHER_GROUP_CONFIG_LIMIT_ROWS,
    MISSING_VOUCHER_GROUP_CONFIG_LIMIT_RESULT,
    VoucherGroupConfigLimitError,
    project_voucher_group_config_limit,
)


class VoucherGroupConfigLimitProjectionTests(unittest.TestCase):
    def test_empty_and_missing_are_distinct(self):
        empty = project_voucher_group_config_limit([])
        missing = project_voucher_group_config_limit(
            MISSING_VOUCHER_GROUP_CONFIG_LIMIT_RESULT)
        self.assertEqual(empty["source_state"], "empty")
        self.assertEqual(empty["reported_entry_count"], 0)
        self.assertFalse(empty["partial"])
        self.assertEqual(missing["source_state"], "result_missing")
        self.assertIsNone(missing["reported_entry_count"])
        self.assertTrue(missing["partial"])

    def test_only_documented_int32_limits_are_returned(self):
        result = project_voucher_group_config_limit([
            {"amountLimit": 25}, {"amountLimit": 100},
        ])
        self.assertEqual(result["amount_limit_values"], [25, 100])
        self.assertEqual(result["reported_entry_count"], 2)
        self.assertFalse(result["partial"])

    def test_null_invalid_and_unknown_fields_are_counted_without_values(self):
        result = project_voucher_group_config_limit([
            {"amountLimit": None}, {"amountLimit": True},
            {"amountLimit": 2**31}, {"other": "private"},
        ])
        self.assertEqual(result["amount_limit_null_count"], 1)
        self.assertEqual(result["amount_limit_invalid_count"], 2)
        self.assertEqual(result["amount_limit_missing_count"], 1)
        self.assertEqual(result["unknown_field_count"], 1)
        self.assertEqual(result["amount_limit_values"], [])
        self.assertNotIn("private", repr(result))
        self.assertTrue(result["partial"])

    def test_bad_container_rows_and_over_limit_are_rejected(self):
        self.assertEqual(project_voucher_group_config_limit(None)["source_state"],
                         "result_null")
        self.assertEqual(project_voucher_group_config_limit({})["source_state"],
                         "result_invalid")
        self.assertEqual(project_voucher_group_config_limit({})["invalid_container_count"], 1)
        self.assertEqual(project_voucher_group_config_limit("bad")["source_state"],
                         "result_invalid")
        with self.assertRaises(VoucherGroupConfigLimitError):
            project_voucher_group_config_limit(
                [{}] * (MAX_VOUCHER_GROUP_CONFIG_LIMIT_ROWS + 1))


if __name__ == "__main__":
    unittest.main()
