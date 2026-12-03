from __future__ import annotations

import unittest
from unittest.mock import patch

from app.openapi import OmadaOpenApiClient, OpenApiConfig, OpenApiError
from app.operation_registry import REGISTRY, RegistryError
from app.site_ppsk_profile_inventory import (
    MAX_PPSK_PROFILE_ROWS, SitePpskProfileInventoryError,
    project_site_ppsk_profile_inventory,
)


SITE_REF = "a" * 24


class SitePpskProfileProjectionTests(unittest.TestCase):
    def test_empty_and_valid_rows_are_aggregated_without_values(self) -> None:
        empty = project_site_ppsk_profile_inventory([])
        self.assertEqual(empty["source_state"], "empty")
        self.assertFalse(empty["partial"])
        result = project_site_ppsk_profile_inventory([
            {"id": "sentinel-id", "profileName": "sentinel-profile",
             "ssid": ["sentinel-ssid"]},
            {"profileName": "another-profile", "ssid": []},
        ])
        self.assertEqual(result["row_count"], 2)
        self.assertEqual(result["valid_row_count"], 2)
        self.assertEqual(result["ssid_array_item_count"], 1)
        self.assertEqual(result["field_coverage"]["id"]["missing"], 1)
        self.assertFalse(result["partial"])
        self.assertFalse(result["profile_ids_names_and_ssid_contents_returned"])
        for secret in ("sentinel-id", "sentinel-profile", "sentinel-ssid", "another-profile"):
            self.assertNotIn(secret, repr(result))

    def test_required_field_invalid_shape_extra_field_and_truncation_are_partial(self) -> None:
        result = project_site_ppsk_profile_inventory([
            {"id": 4, "profileName": None, "ssid": "opaque-invalid", "extra": "sentinel"},
            {"id": "sentinel-id"},
            None,
        ])
        self.assertEqual(result["invalid_row_count"], 3)
        self.assertEqual(result["field_coverage"]["profileName"]["missing"], 1)
        self.assertEqual(result["field_coverage"]["profileName"]["invalid"], 1)
        self.assertEqual(result["unknown_field_count"], 1)
        self.assertTrue(result["partial"])
        for secret in ("sentinel", "sentinel-id", "opaque-invalid"):
            self.assertNotIn(secret, repr(result))
        capped = project_site_ppsk_profile_inventory(
            [{"profileName": "sentinel"} for _ in range(MAX_PPSK_PROFILE_ROWS + 1)])
        self.assertEqual(capped["omitted_row_count"], 1)
        self.assertTrue(capped["partial"])

    def test_non_list_is_rejected(self) -> None:
        with self.assertRaisesRegex(SitePpskProfileInventoryError, "response_invalid"):
            project_site_ppsk_profile_inventory({"result": []})


class SitePpskProfileClientTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "id", "secret", page_size=100,
            max_pages=5, cert_sha256="a" * 64))
        self.client._site_ids_by_ref[SITE_REF] = "site_1"

    def test_exact_site_get_and_invalid_result(self) -> None:
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": []}) as req:
            result = self.client.read_site_ppsk_profile_inventory(SITE_REF)
        req.assert_called_once_with(
            "GET", "/openapi/v1/ctrl/sites/site_1/ppsk-profiles", token="token")
        self.assertEqual(result["resource"], "site_ppsk_profile_inventory")
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": None}):
            with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                self.client.read_site_ppsk_profile_inventory(SITE_REF)

    def test_route_allowlist_and_registry_are_exact_and_query_free(self) -> None:
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{SITE_REF}/ppsk-profiles/coverage")
        self.assertEqual(operation.operation_id, "site_ppsk_profile_inventory")
        self.assertEqual(dict(bindings), {"site_ref": SITE_REF})
        route = "/openapi/v1/ctrl/sites/site_1/ppsk-profiles"
        self.assertTrue(self.client._site_ppsk_profile_inventory_request_valid(route))
        for alternate in (route + "?page=1", route + "/detail",
                          "/openapi/v1/other/sites/site_1/ppsk-profiles"):
            self.assertFalse(self.client._site_ppsk_profile_inventory_request_valid(alternate))
        with self.assertRaises(RegistryError):
            REGISTRY.match("GET", f"/v1/sites/{SITE_REF}/ppsk-profiles/coverage?x=1")
