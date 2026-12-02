import json
import unittest

from app.site_network_report_tab_inventory_coverage import (
    MISSING_SITE_NETWORK_REPORT_TAB_RESULT,
    SiteNetworkReportTabInventoryError,
    project_site_network_report_tab_inventory_coverage,
)


def tab_row():
    return {
        "tabId": "private-tab-id", "name": "private-tab-name",
        "cards": ["private-card"], "cardGroupList": [{"group": "private-group"}],
        "type": 1, "status": 1, "rank": 4,
        "defaultKey": "private-default-key", "defaultTab": "private-default-tab",
        "cancelCards": ["private-cancel-card"],
    }


class SiteNetworkReportTabInventoryCoverageTests(unittest.TestCase):
    def test_empty_list_is_complete(self):
        result = project_site_network_report_tab_inventory_coverage([])
        self.assertEqual(result["source_state"], "list")
        self.assertEqual(result["row_count"], 0)
        self.assertFalse(result["partial"])
        self.assertFalse(result["tab_values_returned"])

    def test_populated_list_reports_only_top_level_field_coverage(self):
        result = project_site_network_report_tab_inventory_coverage([tab_row()])
        self.assertEqual(result["row_count"], 1)
        self.assertFalse(result["partial"])
        self.assertEqual(result["field_coverage"]["cardGroupList"]["type_valid"], 1)
        encoded = json.dumps(result, sort_keys=True)
        for marker in ("private-tab-id", "private-tab-name", "private-card",
                       "private-group", "private-default-key", "private-default-tab",
                       "private-cancel-card", '"status": 1', '"rank": 4'):
            self.assertNotIn(marker, encoded)

    def test_optional_missing_fields_are_neutral_and_null_or_bad_types_are_partial(self):
        result = project_site_network_report_tab_inventory_coverage([{"name": "private"}])
        self.assertFalse(result["partial"])
        self.assertEqual(result["field_coverage"]["tabId"]["missing"], 1)
        self.assertNotIn("private", json.dumps(result))

        result = project_site_network_report_tab_inventory_coverage([
            {"type": None, "status": True, "cards": {"private": "value"}}
        ])
        self.assertTrue(result["partial"])
        self.assertEqual(result["field_coverage"]["type"]["null"], 1)
        self.assertEqual(result["field_coverage"]["status"]["invalid"], 1)
        self.assertEqual(result["field_coverage"]["cards"]["invalid"], 1)
        self.assertNotIn("private", json.dumps(result))

    def test_missing_and_null_result_are_distinct_partial_states(self):
        missing = project_site_network_report_tab_inventory_coverage(
            MISSING_SITE_NETWORK_REPORT_TAB_RESULT)
        null = project_site_network_report_tab_inventory_coverage(None)
        self.assertEqual(missing["source_state"], "result_missing")
        self.assertEqual(null["source_state"], "result_null")
        self.assertIsNone(missing["row_count"])
        self.assertIsNone(null["row_count"])
        self.assertTrue(missing["partial"])
        self.assertTrue(null["partial"])

    def test_unknown_result_objects_are_partial_without_inspecting_content(self):
        empty = project_site_network_report_tab_inventory_coverage({})
        populated = project_site_network_report_tab_inventory_coverage({
            "private-key-marker": {"nested-private-marker": "secret-marker"},
            "name": "private-tab-name",
        })
        self.assertEqual(empty["source_state"], "unmapped_result_object")
        self.assertEqual(populated, empty)
        self.assertTrue(empty["partial"])
        self.assertIsNone(empty["row_count"])
        self.assertEqual(empty["malformed_row_count"], 0)
        self.assertEqual(empty["unknown_field_occurrence_count"], 0)
        self.assertTrue(all(count == 0 for coverage in empty["field_coverage"].values()
                            for count in coverage.values()))
        encoded = json.dumps(populated, sort_keys=True)
        for marker in ("private-key-marker", "nested-private-marker", "secret-marker",
                       "private-tab-name"):
            self.assertNotIn(marker, encoded)

    def test_malformed_and_unknown_rows_are_counted_without_names_or_values(self):
        result = project_site_network_report_tab_inventory_coverage(
            [tab_row() | {"future-private-key": "secret-marker"}, None])
        self.assertTrue(result["partial"])
        self.assertEqual(result["malformed_row_count"], 1)
        self.assertEqual(result["unknown_field_occurrence_count"], 1)
        encoded = json.dumps(result, sort_keys=True)
        self.assertNotIn("future-private-key", encoded)
        self.assertNotIn("secret-marker", encoded)

    def test_list_bound_and_result_shape_are_enforced(self):
        with self.assertRaisesRegex(SiteNetworkReportTabInventoryError, "result_over_limit"):
            project_site_network_report_tab_inventory_coverage([{}] * 101)
        for invalid in ("private-value", 7, True):
            with self.subTest(invalid_type=type(invalid)):
                with self.assertRaisesRegex(SiteNetworkReportTabInventoryError, "result_invalid"):
                    project_site_network_report_tab_inventory_coverage(invalid)
        with self.assertRaisesRegex(SiteNetworkReportTabInventoryError, "max_items_invalid"):
            project_site_network_report_tab_inventory_coverage([], max_items=101)


if __name__ == "__main__":
    unittest.main()
