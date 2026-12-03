import unittest
from unittest.mock import patch

from app.openapi import OmadaOpenApiClient, OpenApiConfig, OpenApiError
from app.site_gateway_custom_acl_inventory import (
    SiteGatewayCustomAclInventoryError, project_custom_acl_grid,
)


class SiteGatewayCustomAclInventoryTests(unittest.TestCase):
    def setUp(self):
        self.client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "client-id", "client-secret",
            cert_sha256="a" * 64))
        self.site_ref = "b" * 24
        self.client._site_ids_by_ref = {self.site_ref: "site-id"}

    @staticmethod
    def grid(rows, total=None, size=100):
        return {"totalRows": len(rows) if total is None else total,
                "currentPage": 1, "currentSize": size, "data": rows}

    def test_projection_redacts_every_source_value_and_nested_list_content(self):
        marker = "PRIVATE_ACL_POLICY_ADDRESS_NAME_SENTINEL"
        row = {"id": marker, "index": 1, "status": True, "description": marker,
               "direction": 0, "policy": 1, "protocol": 6,
               "sourceList": [marker], "sourcePort": marker,
               "destinationList": [marker], "destinationPort": marker,
               "logStatus": False, "hitCounts": 2}
        result = project_custom_acl_grid(self.grid([row]))
        self.assertEqual(result["data"]["record_count"], 1)
        self.assertTrue(result["data"]["field_coverage"]["sourceList"]["type_valid"] == 1)
        self.assertNotIn(marker, repr(result))
        self.assertFalse(result["partial"])

    def test_empty_filled_and_partial_first_page(self):
        self.assertFalse(project_custom_acl_grid(self.grid([]))["partial"])
        complete = {"id": "x", "index": 1, "status": True, "description": "x",
                    "direction": 0, "policy": 1, "protocol": 6,
                    "sourceList": [], "destinationList": [], "logStatus": False}
        self.assertFalse(project_custom_acl_grid(self.grid([complete]))["partial"])
        partial = project_custom_acl_grid(self.grid([{"id": "x"}], total=101))
        self.assertTrue(partial["partial"])
        self.assertEqual(partial["data"]["omitted_record_count"], 100)

    def test_missing_required_invalid_and_unknown_fields_are_aggregated(self):
        marker = "PRIVATE_UNKNOWN_VALUE"
        result = project_custom_acl_grid(self.grid([
            {"id": 7, "secretUnlistedField": marker, "sourceList": {"nested": marker}}]))
        data = result["data"]
        self.assertEqual(data["invalid_record_count"], 0)
        self.assertEqual(data["missing_required_field_count"], 8)
        self.assertEqual(data["unknown_field_count"], 1)
        self.assertEqual(data["field_coverage"]["id"]["invalid"], 1)
        self.assertTrue(result["partial"])
        self.assertNotIn(marker, repr(result))

    def test_invalid_grid_metadata_is_rejected(self):
        for result in (
            {"totalRows": True, "currentPage": 1, "currentSize": 100, "data": []},
            {"totalRows": 0, "currentPage": 2, "currentSize": 100, "data": []},
            {"totalRows": 0, "currentPage": 1, "currentSize": 0, "data": [None]},
            {"totalRows": 1, "currentPage": 1, "currentSize": 100, "data": [{}] * 101},
        ):
            with self.assertRaises(SiteGatewayCustomAclInventoryError):
                project_custom_acl_grid(result)

    def test_unknown_grid_metadata_only_marks_partial(self):
        marker = "PRIVATE_UNKNOWN_GRID_VALUE"
        payload = self.grid([]) | {"unlisted": marker}
        result = project_custom_acl_grid(payload)
        self.assertTrue(result["partial"])
        self.assertEqual(result["data"]["unknown_grid_field_count"], 1)
        self.assertNotIn(marker, repr(result))

    def test_exact_upstream_path_and_query_allowlist(self):
        good = "/openapi/v1/ctrl/sites/site-id/acls/osg-custom-acls?page=1&pageSize=100"
        self.assertTrue(self.client._site_gateway_custom_acl_request_valid(good))
        for bad in (good + "&searchKey=x", good.replace("page=1", "page=2"),
                    good.replace("&pageSize=100", "&pageSize=100&page=1"),
                    good.replace("page=1&pageSize=100", "pageSize=100&page=1"),
                    good.replace("osg-custom-acls?", "osg-custom-acls/extra?")):
            self.assertFalse(self.client._site_gateway_custom_acl_request_valid(bad), bad)

    def test_normal_reader_uses_one_fixed_get_and_returns_no_values(self):
        marker = "PRIVATE_ACL_SENTINEL"
        payload = {"errorCode": 0, "result": self.grid([{"id": marker}], total=2)}
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value=payload) as request:
            result = self.client.read_site_gateway_custom_acl_inventory_coverage(self.site_ref)
        request.assert_called_once_with(
            "GET", "/openapi/v1/ctrl/sites/site-id/acls/osg-custom-acls?page=1&pageSize=100",
            token="token")
        self.assertNotIn(marker, repr(result))
        self.assertTrue(result["partial"])

    def test_invalid_controller_envelope_is_generic_and_redacted(self):
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json",
                             return_value={"errorCode": 9, "msg": "private policy"}):
            with self.assertRaises(OpenApiError) as caught:
                self.client.read_site_gateway_custom_acl_inventory_coverage(self.site_ref)
        self.assertEqual(caught.exception.code, "openapi_response_invalid")
        self.assertNotIn("private policy", str(caught.exception))
