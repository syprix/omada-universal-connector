import json
import unittest

from app.site_network_wizard_default_network_coverage import (
    MISSING_SITE_NETWORK_WIZARD_DEFAULT_RESULT,
    SiteNetworkWizardDefaultNetworkError,
    project_site_network_wizard_default_network_coverage,
)


class SiteNetworkWizardDefaultNetworkCoverageTests(unittest.TestCase):
    def test_complete_result_reports_only_required_field_presence_and_types(self):
        result = project_site_network_wizard_default_network_coverage({
            "name": "private-network-name", "purpose": 1,
            "igmpSnoopEnable": True, "gatewaySubnet": "private-subnet",
            "dhcpSettingsVO": {"priDns": "private-dns"},
        })
        self.assertEqual(result["source_state"], "object")
        self.assertFalse(result["partial"])
        self.assertFalse(result["field_values_returned"])
        self.assertEqual(result["field_coverage"]["name"]["type_valid"], 1)
        self.assertEqual(result["field_coverage"]["purpose"]["type_valid"], 1)
        self.assertEqual(result["field_coverage"]["igmpSnoopEnable"]["type_valid"], 1)
        encoded = json.dumps(result, sort_keys=True)
        for marker in ("private-network-name", '"purpose": 1',
                       '"igmpSnoopEnable": true', "private-subnet", "private-dns",
                       "gatewaySubnet", "dhcpSettingsVO"):
            self.assertNotIn(marker, encoded)

    def test_missing_null_and_invalid_required_fields_are_partial(self):
        missing = project_site_network_wizard_default_network_coverage({})
        self.assertTrue(missing["partial"])
        self.assertEqual(missing["field_coverage"]["name"]["missing"], 1)
        self.assertEqual(missing["field_coverage"]["purpose"]["missing"], 1)
        self.assertEqual(missing["field_coverage"]["igmpSnoopEnable"]["missing"], 1)

        partial = project_site_network_wizard_default_network_coverage({
            "name": None, "purpose": True, "igmpSnoopEnable": 1})
        self.assertTrue(partial["partial"])
        self.assertEqual(partial["field_coverage"]["name"]["null"], 1)
        self.assertEqual(partial["field_coverage"]["purpose"]["invalid"], 1)
        self.assertEqual(partial["field_coverage"]["igmpSnoopEnable"]["invalid"], 1)

    def test_missing_and_null_result_have_neutral_partial_coverage(self):
        missing = project_site_network_wizard_default_network_coverage(
            MISSING_SITE_NETWORK_WIZARD_DEFAULT_RESULT)
        null = project_site_network_wizard_default_network_coverage(None)
        self.assertEqual(missing["source_state"], "result_missing")
        self.assertEqual(null["source_state"], "result_null")
        self.assertTrue(missing["partial"])
        self.assertTrue(null["partial"])
        self.assertTrue(all(value == 0 for fields in missing["field_coverage"].values()
                            for value in fields.values()))

    def test_only_object_result_is_accepted(self):
        for value in ("private", [], 4, True):
            with self.subTest(value_type=type(value)):
                with self.assertRaisesRegex(SiteNetworkWizardDefaultNetworkError,
                                            "result_invalid"):
                    project_site_network_wizard_default_network_coverage(value)


if __name__ == "__main__":
    unittest.main()
