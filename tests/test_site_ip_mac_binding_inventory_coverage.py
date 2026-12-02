from __future__ import annotations

import json
import unittest

from app.site_ip_mac_binding_inventory_coverage import (
    SiteIpMacBindingInventoryError,
    project_site_ip_mac_binding_inventory_coverage,
)


def _row() -> dict[str, object]:
    return {
        "description": "sentinel-description",
        "mac": "sentinel-mac",
        "ip": "sentinel-ip",
        "status": True,
        "interfaceType": 1,
        "interfaceId": "sentinel-interface",
        "exportToDhcpReservation": False,
        "supportExport": True,
        "enableExportToDhcpReservation": False,
    }


class SiteIpMacBindingInventoryProjectionTests(unittest.TestCase):
    def test_empty_grid_is_complete_and_returns_only_counts(self) -> None:
        result = project_site_ip_mac_binding_inventory_coverage({
            "totalRows": 0, "currentPage": 1, "currentSize": 0, "data": [],
        })
        self.assertEqual(result["source_state"], "grid")
        self.assertEqual(result["row_count"], 0)
        self.assertFalse(result["partial"])
        self.assertFalse(result["row_values_returned"])
        self.assertEqual(result["row_field_coverage"]["mac"]["missing"], 0)

    def test_filled_grid_counts_types_without_returning_any_values(self) -> None:
        result = project_site_ip_mac_binding_inventory_coverage({
            "totalRows": 1234, "currentPage": 1, "currentSize": 1, "data": [_row()],
        })
        encoded = json.dumps(result, sort_keys=True)
        self.assertEqual(result["row_count"], 1)
        self.assertFalse(result["partial"])
        self.assertEqual(result["row_field_coverage"]["mac"]["type_valid"], 1)
        self.assertEqual(result["row_field_coverage"]["interfaceType"]["type_valid"], 1)
        for sentinel in ("sentinel-description", "sentinel-mac", "sentinel-ip", "sentinel-interface", "1234"):
            self.assertNotIn(sentinel, encoded)

    def test_required_field_missing_and_optional_field_wrong_type_are_partial(self) -> None:
        row = _row()
        row.pop("interfaceId")
        row["description"] = 17
        row["interfaceType"] = True
        row["status"] = 1
        result = project_site_ip_mac_binding_inventory_coverage({"data": [row]})
        self.assertTrue(result["partial"])
        self.assertEqual(result["row_field_coverage"]["interfaceId"]["missing"], 1)
        self.assertEqual(result["row_field_coverage"]["description"]["invalid"], 1)
        self.assertEqual(result["row_field_coverage"]["interfaceType"]["invalid"], 1)
        self.assertEqual(result["row_field_coverage"]["status"]["invalid"], 1)

    def test_malformed_row_and_unknown_fields_are_counted_without_names(self) -> None:
        row = _row()
        row["unseen-private-field"] = "sentinel-value"
        result = project_site_ip_mac_binding_inventory_coverage({"data": [row, None]})
        encoded = json.dumps(result, sort_keys=True)
        self.assertTrue(result["partial"])
        self.assertEqual(result["malformed_row_count"], 1)
        self.assertEqual(result["unknown_field_occurrence_count"], 1)
        self.assertNotIn("unseen-private-field", encoded)
        self.assertNotIn("sentinel-value", encoded)

    def test_invalid_paging_metadata_is_counted_without_reporting_its_value(self) -> None:
        result = project_site_ip_mac_binding_inventory_coverage({
            "currentPage": -1, "data": [],
        })
        self.assertTrue(result["partial"])
        self.assertEqual(result["grid_field_coverage"]["currentPage"]["invalid"], 1)
        self.assertNotIn("-1", json.dumps(result))

        null_metadata = project_site_ip_mac_binding_inventory_coverage({
            "currentSize": None, "data": [],
        })
        self.assertTrue(null_metadata["partial"])
        self.assertEqual(null_metadata["grid_field_coverage"]["currentSize"]["null"], 1)

    def test_missing_result_is_distinct_from_null_and_empty(self) -> None:
        from app.site_ip_mac_binding_inventory_coverage import MISSING_SITE_IP_MAC_BINDING_RESULT

        missing = project_site_ip_mac_binding_inventory_coverage(MISSING_SITE_IP_MAC_BINDING_RESULT)
        self.assertEqual(missing["source_state"], "result_missing")
        self.assertIsNone(missing["row_count"])
        self.assertTrue(missing["partial"])
        with self.assertRaises(SiteIpMacBindingInventoryError):
            project_site_ip_mac_binding_inventory_coverage(None)

    def test_rejects_bad_data_shape_and_over_limit(self) -> None:
        for result in ({"data": {}}, {"data": [_row()] * 101}, ["not-grid"]):
            with self.subTest(shape=type(result).__name__), self.assertRaises(
                    SiteIpMacBindingInventoryError):
                project_site_ip_mac_binding_inventory_coverage(result)


if __name__ == "__main__":
    unittest.main()
