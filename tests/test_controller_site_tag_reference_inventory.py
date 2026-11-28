from __future__ import annotations

import unittest
from unittest.mock import patch

from app.controller_site_tag_reference_inventory import (
    ControllerSiteTagReferenceInventoryError,
    project_site_tag_reference_inventory,
)
from app.openapi import OmadaOpenApiClient, OpenApiConfig, OpenApiError
from tests.test_openapi import FakeConnection, FakeResponse


class ControllerSiteTagReferenceProjectionTests(unittest.TestCase):
    def test_counts_empty_and_string_fields_without_returning_values(self) -> None:
        self.assertEqual(project_site_tag_reference_inventory([]), {
            "source_state": "empty", "row_count": 0,
            "tag_id_coverage": {"present_count": 0, "string_type_count": 0,
                                "missing_count": 0, "null_count": 0,
                                "invalid_type_count": 0},
            "name_coverage": {"present_count": 0, "string_type_count": 0,
                              "missing_count": 0, "null_count": 0,
                              "invalid_type_count": 0},
            "invalid_row_count": 0, "unknown_field_count": 0,
            "partial": False, "tag_values_returned": False,
            "site_assignments_returned": False,
        })
        result = project_site_tag_reference_inventory([
            {"tagId": "private-tag-id", "name": "private-tag-name"},
            {"tagId": "another-private-id", "name": "another-private-name"},
        ])
        self.assertEqual(result["source_state"], "list")
        self.assertEqual(result["row_count"], 2)
        self.assertEqual(result["tag_id_coverage"]["string_type_count"], 2)
        self.assertEqual(result["name_coverage"]["string_type_count"], 2)
        for private in ("private-tag-id", "private-tag-name", "another-private-id",
                        "another-private-name"):
            self.assertNotIn(private, repr(result))

    def test_missing_invalid_and_unknown_fields_are_only_counted(self) -> None:
        result = project_site_tag_reference_inventory([
            {"tagId": 3, "name": None, "futureField": "private-value"},
            {"name": "private-name"},
            None,
        ])
        self.assertEqual(result["tag_id_coverage"]["invalid_type_count"], 1)
        self.assertEqual(result["tag_id_coverage"]["missing_count"], 1)
        self.assertEqual(result["name_coverage"]["null_count"], 1)
        self.assertEqual(result["unknown_field_count"], 1)
        self.assertEqual(result["invalid_row_count"], 1)
        self.assertTrue(result["partial"])
        self.assertNotIn("futureField", repr(result))
        self.assertNotIn("private-value", repr(result))

    def test_malformed_or_over_limit_lists_are_rejected(self) -> None:
        for value in ({"result": []}, None, ["not-a-row"] * 257):
            with self.subTest(value_type=type(value).__name__), \
                    self.assertRaises(ControllerSiteTagReferenceInventoryError):
                project_site_tag_reference_inventory(value)


class ControllerSiteTagReferenceClientTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "controller_1", "client-id", "client-secret",
            cert_sha256="a" * 64))

    def test_reads_fixed_controller_route_and_returns_only_coverage(self) -> None:
        response = {"_site_tag_reference_items": [
            {"tagId": "private-id", "name": "private-name"}]}
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value=response) as request:
            result = self.client.read_controller_site_tag_reference_inventory()
        request.assert_called_once_with(
            "GET", "/openapi/v1/controller_1/sites/tags", token="token")
        self.assertEqual(result["resource"], "controller_site_tag_reference_inventory")
        self.assertEqual(result["data"]["row_count"], 1)
        self.assertNotIn("private-id", repr(result))
        self.assertNotIn("private-name", repr(result))

    def test_naked_array_is_allowed_only_for_exact_controller_tag_route(self) -> None:
        path = "/openapi/v1/controller_1/sites/tags"
        connection = FakeConnection(FakeResponse([{"tagId": "private", "name": "private"}]))
        with patch.object(self.client, "_connection", return_value=connection):
            result = self.client._request_json("GET", path, token="token")
        self.assertEqual(result, {"_site_tag_reference_items": [
            {"tagId": "private", "name": "private"}]})
        self.assertEqual(connection.calls[0][0:2], ("GET", path))
        connection.close()

    def test_success_object_with_internal_container_key_is_rejected(self) -> None:
        path = "/openapi/v1/controller_1/sites/tags"
        payload = {"errorCode": 0,
                   "_site_tag_reference_items": [
                       {"tagId": "private-id", "name": "private-name"}]}
        connection = FakeConnection(FakeResponse(payload))
        with patch.object(self.client, "_connection", return_value=connection), \
                self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
            self.client._request_json("GET", path, token="token")
        self.assertEqual(connection.calls[0][0:2], ("GET", path))
        self.assertTrue(connection.closed)

    def test_numeric_error_object_keeps_existing_upstream_error_handling(self) -> None:
        path = "/openapi/v1/controller_1/sites/tags"
        connection = FakeConnection(FakeResponse({"errorCode": -77, "msg": "synthetic"}))
        with patch.object(self.client, "_connection", return_value=connection), \
                self.assertRaisesRegex(OpenApiError, "openapi_rejected") as caught:
            self.client._request_json("GET", path, token="token")
        self.assertEqual(caught.exception.upstream_error_code, -77)
        self.assertEqual(caught.exception.upstream_http_status, 200)
        self.assertTrue(connection.closed)

    def test_arrays_remain_invalid_for_other_reads_and_wrong_routes(self) -> None:
        with patch.object(self.client, "_connection") as connection:
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json(
                    "GET", "/openapi/v1/other/sites/tags", token="token")
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json(
                    "GET", "/openapi/v1/controller_1/sites/tags?query=1", token="token")
        connection.assert_not_called()

        allowed_site_path = "/openapi/v1/controller_1/sites?page=1&pageSize=2"
        connection = FakeConnection(FakeResponse([]))
        with patch.object(self.client, "_connection", return_value=connection):
            with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                self.client._request_json("GET", allowed_site_path, token="token")
        self.assertTrue(connection.closed)


if __name__ == "__main__":
    unittest.main()
