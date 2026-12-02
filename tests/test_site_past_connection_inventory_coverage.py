import json
import unittest

from app.site_past_connection_inventory_coverage import (
    SitePastConnectionInventoryError,
    project_site_past_connection_inventory_coverage,
)


def grid(rows):
    return {"totalRows": 500, "currentPage": 1, "currentSize": len(rows), "data": rows}


def complete_row():
    return {
        "id": "marker-id", "mac": "marker-mac", "download": 10,
        "upload": 20, "duration": 30, "firstSeen": 40, "lastSeen": 50,
        "name": "marker-name", "ssid": "marker-ssid", "port": 3,
        "guest": False, "deviceName": "marker-device", "associationTime": 4,
        "ip": "marker-ip", "ipv6List": ["marker-ipv6"],
        "authInfo": [{"info": "marker-auth"}],
    }


class SitePastConnectionInventoryCoverageTests(unittest.TestCase):
    def test_empty_grid_is_valid_and_missing_optional_metadata_is_neutral(self):
        result = project_site_past_connection_inventory_coverage({"data": []})
        self.assertEqual(result["source_state"], "grid")
        self.assertEqual(result["row_count"], 0)
        self.assertFalse(result["partial"])
        self.assertEqual(result["grid_field_coverage"]["totalRows"]["missing"], 1)

    def test_populated_rows_return_only_bounded_coverage_and_keep_auth_info_opaque(self):
        projected = project_site_past_connection_inventory_coverage(grid([complete_row()]))
        self.assertEqual(projected["row_count"], 1)
        self.assertFalse(projected["partial"])
        self.assertEqual(projected["row_field_coverage"]["authInfo"]["type_valid"], 1)
        encoded = json.dumps(projected, sort_keys=True)
        for marker in ("marker-id", "marker-mac", "marker-name", "marker-ssid",
                       "marker-device", "marker-ip", "marker-ipv6", "marker-auth",
                       '"download": 10', '"firstSeen": 40'):
            self.assertNotIn(marker, encoded)
        self.assertFalse(projected["row_values_returned"])

    def test_explicit_null_and_wrong_types_are_partial_but_missing_fields_are_not(self):
        row = complete_row()
        del row["ssid"]
        projected = project_site_past_connection_inventory_coverage(grid([row]))
        self.assertFalse(projected["partial"])
        self.assertEqual(projected["row_field_coverage"]["ssid"]["missing"], 1)

        row["download"] = None
        row["guest"] = "wrong"
        projected = project_site_past_connection_inventory_coverage(grid([row]))
        self.assertTrue(projected["partial"])
        self.assertEqual(projected["row_field_coverage"]["download"]["null"], 1)
        self.assertEqual(projected["row_field_coverage"]["guest"]["invalid"], 1)

        meta = project_site_past_connection_inventory_coverage({"totalRows": None, "data": []})
        self.assertTrue(meta["partial"])
        self.assertEqual(meta["grid_field_coverage"]["totalRows"]["null"], 1)
        null_data = project_site_past_connection_inventory_coverage({"data": None})
        self.assertEqual(null_data["source_state"], "data_null")
        self.assertIsNone(null_data["row_count"])
        self.assertTrue(null_data["partial"])

    def test_unknown_and_malformed_rows_are_counted_without_keys_or_values(self):
        result = project_site_past_connection_inventory_coverage(
            {"data": [complete_row() | {"future-private-key": "marker-unknown"}, None]})
        self.assertTrue(result["partial"])
        self.assertEqual(result["unknown_field_occurrence_count"], 1)
        self.assertEqual(result["malformed_row_count"], 1)
        encoded = json.dumps(result, sort_keys=True)
        self.assertNotIn("future-private-key", encoded)
        self.assertNotIn("marker-unknown", encoded)

    def test_fixed_page_bound_and_invalid_container(self):
        with self.assertRaisesRegex(SitePastConnectionInventoryError, "data_over_limit"):
            project_site_past_connection_inventory_coverage({"data": [{}] * 101})
        with self.assertRaisesRegex(SitePastConnectionInventoryError, "data_invalid"):
            project_site_past_connection_inventory_coverage({"data": {"private": "value"}})
        with self.assertRaisesRegex(SitePastConnectionInventoryError, "page_size_invalid"):
            project_site_past_connection_inventory_coverage({"data": []}, page_size=101)
