from __future__ import annotations

import unittest

from app.site_mac_filter_rule_inventory_coverage import (
    MAX_SITE_MAC_FILTER_RULE_PAGE_SIZE,
    MISSING_SITE_MAC_FILTER_RULE_RESULT,
    SiteMacFilterRuleInventoryError,
    project_site_mac_filter_rule_inventory_coverage,
)


class SiteMacFilterRuleInventoryCoverageTests(unittest.TestCase):
    def test_empty_and_filled_grids_are_redacted(self) -> None:
        empty = project_site_mac_filter_rule_inventory_coverage({"data": []})
        self.assertEqual(empty["row_count"], 0)
        self.assertFalse(empty["partial"])
        self.assertFalse(empty["row_values_returned"])

        private = {
            "id": "marker-policy-id", "name": "marker-policy-name",
            "filterMode": 0, "type": 1,
            "macAddresses": [{"macAddress": "marker-mac", "name": "marker-address-name"}],
            "macGroupIds": ["marker-group-id"],
        }
        result = project_site_mac_filter_rule_inventory_coverage({
            "totalRows": 1, "currentPage": 1, "currentSize": 1, "data": [private],
        })
        self.assertEqual(result["row_count"], 1)
        self.assertFalse(result["partial"])
        self.assertEqual(result["row_field_coverage"]["macAddresses"]["type_valid"], 1)
        encoded = repr(result)
        for marker in ("marker-policy-id", "marker-policy-name", "marker-mac",
                       "marker-address-name", "marker-group-id"):
            self.assertNotIn(marker, encoded)

    def test_partial_and_malformed_shapes_are_counted(self) -> None:
        result = project_site_mac_filter_rule_inventory_coverage({
            "data": [
                {"name": "marker", "filterMode": None, "type": True,
                 "macAddresses": "invalid"},
                None,
                {"name": "valid", "filterMode": 0, "type": 0, "future": "marker"},
            ],
        })
        self.assertEqual(result["row_count"], 3)
        self.assertEqual(result["malformed_row_count"], 1)
        self.assertEqual(result["unknown_field_occurrence_count"], 1)
        self.assertEqual(result["row_field_coverage"]["filterMode"]["null"], 1)
        self.assertEqual(result["row_field_coverage"]["type"]["invalid"], 1)
        self.assertTrue(result["partial"])
        self.assertNotIn("marker", repr(result))

    def test_missing_null_data_and_required_fields_are_partial(self) -> None:
        missing = project_site_mac_filter_rule_inventory_coverage(
            MISSING_SITE_MAC_FILTER_RULE_RESULT)
        self.assertEqual(missing["source_state"], "result_missing")
        self.assertTrue(missing["partial"])
        null_grid = project_site_mac_filter_rule_inventory_coverage(None)
        self.assertEqual(null_grid["source_state"], "result_null")
        self.assertTrue(null_grid["partial"])
        data_missing = project_site_mac_filter_rule_inventory_coverage({})
        self.assertEqual(data_missing["source_state"], "data_missing")
        self.assertIsNone(data_missing["row_count"])
        self.assertTrue(data_missing["partial"])
        required_missing = project_site_mac_filter_rule_inventory_coverage({
            "data": [{"name": "marker", "filterMode": 0}],
        })
        self.assertTrue(required_missing["partial"])
        self.assertEqual(required_missing["row_field_coverage"]["type"]["missing"], 1)

    def test_wrong_grid_types_and_over_limit_are_rejected(self) -> None:
        for result in ([], "private", {"data": "private"},
                       {"data": [{}] * (MAX_SITE_MAC_FILTER_RULE_PAGE_SIZE + 1)}):
            with self.subTest(result_type=type(result).__name__):
                with self.assertRaises(SiteMacFilterRuleInventoryError):
                    project_site_mac_filter_rule_inventory_coverage(result)
        with self.assertRaises(SiteMacFilterRuleInventoryError):
            project_site_mac_filter_rule_inventory_coverage({"data": []}, page_size=101)


if __name__ == "__main__":
    unittest.main()
