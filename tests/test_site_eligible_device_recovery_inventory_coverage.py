import json
import unittest

from app.site_eligible_device_recovery_inventory_coverage import (
    SiteEligibleDeviceRecoveryInventoryError,
    project_site_eligible_device_recovery_inventory_coverage,
)


def grid(rows):
    return {"totalRows": 500, "currentPage": 1, "currentSize": len(rows), "data": rows}


def device(mac="marker-mac", eligible=True):
    return {
        "id": "marker-id", "customId": "marker-custom-id", "name": "marker-name",
        "mac": mac, "ip": "marker-ip", "deviceType": 1, "type": "marker-type",
        "showModel": "marker-show-model", "specialModel": "marker-special-model",
        "model": "marker-model", "modelVersion": "marker-version",
        "modelModelVersion": "marker-model-model-version", "clientFlag": False,
        "statusCategory": 2, "clientType": "marker-client-type", "monitoringStatus": 3,
        "recoveryCycles": 4,
        "uplinkDevice": {"mac": "marker-uplink-mac", "name": "marker-uplink-name",
                         "uplinkPort": "marker-uplink-port"},
        "eligibleFlag": eligible, "notEligibleReason": "marker-reason",
    }


class SiteEligibleDeviceRecoveryInventoryCoverageTests(unittest.TestCase):
    def test_empty_grid_and_missing_optional_metadata_are_neutral(self):
        result = project_site_eligible_device_recovery_inventory_coverage({"data": []})
        self.assertEqual(result["source_state"], "grid")
        self.assertEqual(result["row_count"], 0)
        self.assertFalse(result["partial"])
        self.assertEqual(result["grid_field_coverage"]["totalRows"]["missing"], 1)

    def test_filled_grid_counts_only_documented_eligibility_booleans(self):
        result = project_site_eligible_device_recovery_inventory_coverage(
            grid([device(eligible=True), device(mac="marker-mac-2", eligible=False)]))
        self.assertEqual(result["row_count"], 2)
        self.assertEqual(result["eligible_true_count"], 1)
        self.assertEqual(result["eligible_false_count"], 1)
        self.assertFalse(result["partial"])
        self.assertEqual(result["row_field_coverage"]["mac"]["type_valid"], 2)
        encoded = json.dumps(result, sort_keys=True)
        for marker in ("marker-id", "marker-custom-id", "marker-name", "marker-mac",
                       "marker-ip", "marker-type", "marker-model", "marker-client-type",
                       "marker-reason", "marker-uplink"):
            self.assertNotIn(marker, encoded)
        self.assertFalse(result["row_values_returned"])
        self.assertNotIn("ClientUplinkDevice", encoded)

    def test_required_mac_missing_is_partial_but_optional_fields_may_be_missing(self):
        partial = project_site_eligible_device_recovery_inventory_coverage(
            {"data": [{"eligibleFlag": True}]})
        self.assertTrue(partial["partial"])
        self.assertEqual(partial["row_field_coverage"]["mac"]["missing"], 1)
        optional = project_site_eligible_device_recovery_inventory_coverage(
            {"data": [{"mac": "marker-mac", "eligibleFlag": True}]})
        self.assertFalse(optional["partial"])

    def test_explicit_null_and_wrong_types_are_counted_as_partial(self):
        item = device()
        item["eligibleFlag"] = None
        item["monitoringStatus"] = "wrong"
        result = project_site_eligible_device_recovery_inventory_coverage(grid([item]))
        self.assertTrue(result["partial"])
        self.assertEqual(result["row_field_coverage"]["eligibleFlag"]["null"], 1)
        self.assertEqual(result["row_field_coverage"]["monitoringStatus"]["invalid"], 1)
        self.assertEqual(result["eligible_true_count"], 0)
        self.assertEqual(result["eligible_false_count"], 0)
        metadata = project_site_eligible_device_recovery_inventory_coverage(
            {"totalRows": None, "data": []})
        self.assertTrue(metadata["partial"])
        self.assertEqual(metadata["grid_field_coverage"]["totalRows"]["null"], 1)

    def test_malformed_and_unknown_rows_are_counted_without_persisting_keys(self):
        result = project_site_eligible_device_recovery_inventory_coverage(
            {"data": [device() | {"future-private-key": "marker-unknown"}, None]})
        self.assertTrue(result["partial"])
        self.assertEqual(result["unknown_field_occurrence_count"], 1)
        self.assertEqual(result["malformed_row_count"], 1)
        encoded = json.dumps(result, sort_keys=True)
        self.assertNotIn("future-private-key", encoded)
        self.assertNotIn("marker-unknown", encoded)

    def test_invalid_container_and_page_over_limit_are_rejected(self):
        with self.assertRaisesRegex(SiteEligibleDeviceRecoveryInventoryError, "data_invalid"):
            project_site_eligible_device_recovery_inventory_coverage({"data": {"private": 1}})
        with self.assertRaisesRegex(SiteEligibleDeviceRecoveryInventoryError, "data_over_limit"):
            project_site_eligible_device_recovery_inventory_coverage({"data": [{}] * 101})
        with self.assertRaisesRegex(SiteEligibleDeviceRecoveryInventoryError, "page_size_invalid"):
            project_site_eligible_device_recovery_inventory_coverage({"data": []}, page_size=1001)
