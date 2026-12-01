from __future__ import annotations

import unittest
from unittest.mock import patch

from app.openapi import OmadaOpenApiClient, OpenApiConfig
from app.site_ip_mac_binding_general_summary import (
    SiteIpMacBindingGeneralSummaryError,
    project_site_ip_mac_binding_general_summary,
)


class SiteIpMacBindingGeneralSummaryProjectionTests(unittest.TestCase):
    def test_projects_enable_and_only_redacted_field_coverage(self) -> None:
        result = project_site_ip_mac_binding_general_summary({
            "enable": True,
            "lanIds": ["private-lan-id"],
            "wanIds": ["private-wan-id"],
            "imbPass": False,
            "garp": True,
            "interval": 30,
        })
        self.assertEqual(result["data"], {"binding_enabled": True})
        self.assertFalse(result["partial"])
        self.assertNotIn("private-lan-id", repr(result))
        self.assertNotIn("private-wan-id", repr(result))
        self.assertNotIn("interval", result["data"])

    def test_marks_missing_null_and_wrong_types_partial(self) -> None:
        missing = project_site_ip_mac_binding_general_summary({
            "lanIds": "private-id", "wanIds": [], "imbPass": False,
            "garp": True, "interval": True,
        })
        self.assertIsNone(missing["data"]["binding_enabled"])
        self.assertEqual(missing["field_coverage"]["enable"]["missing"], 1)
        self.assertEqual(missing["field_coverage"]["lanIds"]["invalid"], 1)
        self.assertEqual(missing["field_coverage"]["interval"]["invalid"], 1)
        self.assertTrue(missing["partial"])

        invalid = project_site_ip_mac_binding_general_summary({
            "enable": 1, "lanIds": None, "wanIds": [], "imbPass": False,
            "garp": True, "interval": 10_001,
        })
        self.assertIsNone(invalid["data"]["binding_enabled"])
        self.assertEqual(invalid["field_coverage"]["enable"]["invalid"], 1)
        self.assertEqual(invalid["field_coverage"]["lanIds"]["null"], 1)
        self.assertTrue(invalid["partial"])

    def test_rejects_non_object_and_oversized_result(self) -> None:
        for value in (None, [], {str(index): True for index in range(17)}):
            with self.subTest(shape=type(value).__name__), self.assertRaises(
                    SiteIpMacBindingGeneralSummaryError):
                project_site_ip_mac_binding_general_summary(value)


class SiteIpMacBindingGeneralSummaryClientTests(unittest.TestCase):
    def test_reads_fixed_site_path_without_query_and_redacts_values(self) -> None:
        client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "id", "secret",
            cert_sha256="a" * 64))
        site_ref = "a" * 24
        client._site_ids_by_ref[site_ref] = "site_internal"
        payload = {"result": {
            "enable": True, "lanIds": ["private-lan"],
            "wanIds": ["private-wan"], "imbPass": False,
            "garp": True, "interval": 30,
        }}
        with patch.object(client, "_access_token", return_value="test-token"), \
                patch.object(client, "_request_json", return_value=payload) as request:
            result = client.read_site_ip_mac_binding_general_summary(site_ref)
        request.assert_called_once_with(
            "GET", "/openapi/v1/ctrl/sites/site_internal/ip-mac-bind",
            token="test-token")
        self.assertEqual(result["resource"], "site_ip_mac_binding_general_summary")
        self.assertEqual(result["site_ref"], site_ref)
        self.assertEqual(result["data"], {"binding_enabled": True})
        self.assertNotIn("private-lan", repr(result))
        self.assertNotIn("private-wan", repr(result))

    def test_missing_result_is_marked_partial(self) -> None:
        client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "id", "secret",
            cert_sha256="a" * 64))
        site_ref = "b" * 24
        client._site_ids_by_ref[site_ref] = "site_internal"
        with patch.object(client, "_access_token", return_value="test-token"), \
                patch.object(client, "_request_json", return_value={"result": {
                    "enable": None,
                }}):
            result = client.read_site_ip_mac_binding_general_summary(site_ref)
        self.assertIsNone(result["data"]["binding_enabled"])
        self.assertEqual(result["field_coverage"]["enable"]["null"], 1)
        self.assertTrue(result["partial"])


if __name__ == "__main__":
    unittest.main()
