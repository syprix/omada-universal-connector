import json
import unittest

from app.site_one_to_one_nat_inventory_coverage import (
    MISSING_SITE_ONE_TO_ONE_NAT_RESULT,
    SiteOneToOneNatInventoryError,
    project_site_one_to_one_nat_inventory_coverage,
)


class SiteOneToOneNatInventoryCoverageTests(unittest.TestCase):
    def test_empty_filled_and_partial_rows_are_redacted(self):
        empty = project_site_one_to_one_nat_inventory_coverage({"data": []})
        self.assertEqual(empty["row_count"], 0)
        self.assertFalse(empty["partial"])

        row = {"id": "marker-id", "name": "marker-name", "status": True,
               "interfaceIds": ["marker-interface"], "internalIp": "marker-internal-ip",
               "externalIp": "marker-external-ip", "dmz": False,
               "description": "marker-description"}
        filled = project_site_one_to_one_nat_inventory_coverage({
            "totalRows": 1, "currentPage": 1, "currentSize": 1,
            "supportGeneralDialingTypeWan": True, "data": [row]})
        self.assertEqual(filled["row_count"], 1)
        self.assertFalse(filled["partial"])
        self.assertEqual(filled["row_field_coverage"]["interfaceIds"]["type_valid"], 1)
        encoded = json.dumps(filled, sort_keys=True)
        for marker in ("marker-id", "marker-name", "marker-interface", "marker-internal-ip",
                       "marker-external-ip", "marker-description"):
            self.assertNotIn(marker, encoded)
        self.assertNotIn('"supportGeneralDialingTypeWan": true', encoded)
        self.assertNotIn("site_ref", filled)
        self.assertFalse(filled["row_values_returned"])

        partial = project_site_one_to_one_nat_inventory_coverage({
            "data": [{"name": "marker-name", "status": None,
                      "interfaceIds": "marker-invalid-interfaces"}]})
        self.assertTrue(partial["partial"])
        self.assertEqual(partial["row_field_coverage"]["status"]["null"], 1)
        self.assertEqual(partial["row_field_coverage"]["interfaceIds"]["invalid"], 1)
        self.assertNotIn("marker", json.dumps(partial))

    def test_missing_null_malformed_unknown_and_over_limit(self):
        missing = project_site_one_to_one_nat_inventory_coverage(
            MISSING_SITE_ONE_TO_ONE_NAT_RESULT)
        self.assertEqual(missing["source_state"], "result_missing")
        self.assertTrue(missing["partial"])
        null_data = project_site_one_to_one_nat_inventory_coverage({"data": None})
        self.assertEqual(null_data["source_state"], "data_null")
        self.assertTrue(null_data["partial"])
        malformed = project_site_one_to_one_nat_inventory_coverage({"data": [None]})
        self.assertEqual(malformed["malformed_row_count"], 1)
        self.assertTrue(malformed["partial"])
        unknown = project_site_one_to_one_nat_inventory_coverage(
            {"data": [], "unmappedSecretValue": "marker-unknown"})
        self.assertEqual(unknown["unknown_field_occurrence_count"], 1)
        self.assertTrue(unknown["partial"])
        self.assertNotIn("marker-unknown", json.dumps(unknown))
        with self.assertRaisesRegex(SiteOneToOneNatInventoryError, "data_over_limit"):
            project_site_one_to_one_nat_inventory_coverage({"data": [{}] * 101})
        with self.assertRaisesRegex(SiteOneToOneNatInventoryError, "result_invalid"):
            project_site_one_to_one_nat_inventory_coverage([{}])


if __name__ == "__main__":
    unittest.main()
