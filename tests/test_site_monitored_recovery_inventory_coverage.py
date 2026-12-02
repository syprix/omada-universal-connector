import json
import unittest

from app.site_monitored_recovery_inventory_coverage import (
    SiteMonitoredRecoveryInventoryError,
    project_site_monitored_client_inventory_coverage,
    project_site_monitored_device_inventory_coverage,
)


def grid(rows, **metadata):
    return {"totalRows": len(rows), "currentPage": 1,
            "currentSize": len(rows), "data": rows, **metadata}


class SiteMonitoredRecoveryInventoryCoverageTests(unittest.TestCase):
    def test_device_list_is_bounded_and_redacts_values(self):
        result = project_site_monitored_device_inventory_coverage(grid([{
            "mac": "marker-mac", "name": "marker-name", "ip": "marker-ip",
            "monitoringStatus": 2, "recoveryCycles": 3,
            "eligibleFlag": True, "notEligibleReason": "marker-reason",
            "uplinkDevice": {"name": "marker-uplink"},
        }]))
        self.assertEqual(result["row_count"], 1)
        self.assertFalse(result["partial"])
        self.assertEqual(result["row_field_coverage"]["monitoringStatus"]["type_valid"], 1)
        self.assertEqual(result["row_field_coverage"]["recoveryCycles"]["type_valid"], 1)
        self.assertNotIn("eligible_true_count", result)
        self.assertFalse(result["row_values_returned"])
        encoded = json.dumps(result, sort_keys=True)
        for marker in ("marker-mac", "marker-name", "marker-ip", "marker-reason", "marker-uplink"):
            self.assertNotIn(marker, encoded)

    def test_client_list_uses_its_own_uplink_field_contract(self):
        result = project_site_monitored_client_inventory_coverage(grid([{
            "mac": "marker-mac", "monitoringStatus": 1,
            "recoveryCycles": 0, "ClientUplinkDevice": {"ip": "marker-ip"},
        }]))
        self.assertEqual(result["row_count"], 1)
        self.assertEqual(result["row_field_coverage"]["ClientUplinkDevice"]["type_valid"], 1)
        self.assertNotIn("uplinkDevice", result["row_field_coverage"])
        self.assertNotIn("eligible_true_count", result)
        self.assertNotIn("marker-ip", json.dumps(result))

    def test_empty_and_missing_optional_fields(self):
        empty = project_site_monitored_device_inventory_coverage(grid([]))
        sparse = project_site_monitored_device_inventory_coverage({"data": [{"mac": "x"}]})
        self.assertEqual(empty["row_count"], 0)
        self.assertFalse(empty["partial"])
        self.assertEqual(sparse["row_field_coverage"]["name"]["missing"], 1)
        self.assertFalse(sparse["partial"])

    def test_required_null_and_unknown_fields_mark_partial_without_values(self):
        result = project_site_monitored_device_inventory_coverage(
            {"data": [{"mac": None, "unlisted": "marker-unknown"}]})
        self.assertTrue(result["partial"])
        self.assertEqual(result["row_field_coverage"]["mac"]["null"], 1)
        self.assertEqual(result["unknown_field_occurrence_count"], 1)
        self.assertNotIn("marker-unknown", json.dumps(result))

    def test_malformed_and_over_limit_rows_are_handled(self):
        malformed = project_site_monitored_client_inventory_coverage({"data": [None]})
        self.assertTrue(malformed["partial"])
        self.assertEqual(malformed["malformed_row_count"], 1)
        with self.assertRaisesRegex(SiteMonitoredRecoveryInventoryError, "data_over_limit"):
            project_site_monitored_client_inventory_coverage({"data": [{}] * 101})
        with self.assertRaisesRegex(SiteMonitoredRecoveryInventoryError, "data_invalid"):
            project_site_monitored_client_inventory_coverage({"data": {}})

    def test_missing_result_and_page_bound(self):
        from app.site_monitored_recovery_inventory_coverage import (
            MISSING_SITE_MONITORED_RECOVERY_RESULT,
        )
        missing = project_site_monitored_device_inventory_coverage(
            MISSING_SITE_MONITORED_RECOVERY_RESULT)
        self.assertEqual(missing["source_state"], "result_missing")
        self.assertIsNone(missing["row_count"])
        self.assertTrue(missing["partial"])
        with self.assertRaisesRegex(SiteMonitoredRecoveryInventoryError, "page_size_invalid"):
            project_site_monitored_device_inventory_coverage({"data": []}, page_size=101)


if __name__ == "__main__":
    unittest.main()
