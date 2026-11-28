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

    def test_success_envelope_normalizes_only_strict_zero_code_and_list(self) -> None:
        path = "/openapi/v1/controller_1/sites/tags"
        for rows in ([], [{"tagId": "synthetic-id", "name": "synthetic-name"}]):
            with self.subTest(row_count=len(rows)):
                connection = FakeConnection(FakeResponse({"errorCode": 0, "result": rows}))
                with patch.object(self.client, "_connection", return_value=connection):
                    result = self.client._request_json("GET", path, token="token")
                self.assertEqual(result, {"_site_tag_reference_items": rows})
                self.assertEqual(connection.calls[0][0:2], ("GET", path))
                connection.close()

    def test_success_envelope_projects_empty_and_synthetic_filled_rows(self) -> None:
        path = "/openapi/v1/controller_1/sites/tags"
        for rows, expected_count in (([], 0),
                                     ([{"tagId": "synthetic-id",
                                        "name": "synthetic-name"}], 1)):
            connection = FakeConnection(FakeResponse({"errorCode": 0, "result": rows}))
            with self.subTest(row_count=len(rows)), \
                    patch.object(self.client, "_access_token", return_value="token"), \
                    patch.object(self.client, "_connection", return_value=connection):
                result = self.client.read_controller_site_tag_reference_inventory()
            self.assertEqual(result["data"]["row_count"], expected_count)
            self.assertEqual(result["data"]["source_state"], "empty" if not rows else "list")
            if rows:
                self.assertEqual(result["data"]["tag_id_coverage"]["string_type_count"], 1)
                self.assertEqual(result["data"]["name_coverage"]["string_type_count"], 1)
            self.assertNotIn("synthetic-id", repr(result))
            self.assertNotIn("synthetic-name", repr(result))

    def test_success_envelope_requires_int_zero_and_array_result(self) -> None:
        path = "/openapi/v1/controller_1/sites/tags"
        invalid_payloads = (
            {"result": []}, {"errorCode": None, "result": []},
            {"errorCode": "0", "result": []}, {"errorCode": 0.0, "result": []},
            {"errorCode": False, "result": []}, {"errorCode": 0, "result": None},
            {"errorCode": 0, "result": {}}, {"errorCode": 0, "result": "[]"},
            {"errorCode": 0},
            {"errorCode": 0, "result": [], "_site_tag_reference_items": []},
        )
        for payload in invalid_payloads:
            with self.subTest(payload_shape=tuple(payload)):
                connection = FakeConnection(FakeResponse(payload))
                with patch.object(self.client, "_connection", return_value=connection), \
                        self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                    self.client._request_json("GET", path, token="token")
                self.assertTrue(connection.closed)

    def test_success_envelope_is_not_enabled_for_other_reads(self) -> None:
        path = "/openapi/v1/controller_1/sites?page=1&pageSize=2"
        payload = {"errorCode": 0, "result": []}
        connection = FakeConnection(FakeResponse(payload))
        with patch.object(self.client, "_connection", return_value=connection):
            result = self.client._request_json("GET", path, token="token")
        self.assertEqual(result, payload)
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
        cases = ((-77, "openapi_rejected"), (-1200, "openapi_permission_denied"),
                 (-1202, "openapi_permission_denied"),
                 (-44106, "openapi_authentication_failed"))
        for code, expected_error in cases:
            connection = FakeConnection(FakeResponse({"errorCode": code,
                                                       "result": [], "msg": "synthetic"}))
            with self.subTest(error_code=code), \
                    patch.object(self.client, "_connection", return_value=connection), \
                    self.assertRaisesRegex(OpenApiError, expected_error) as caught:
                self.client._request_json("GET", path, token="token")
            self.assertEqual(caught.exception.upstream_error_code, code)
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
