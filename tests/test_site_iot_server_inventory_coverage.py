import unittest
from unittest.mock import patch

from app.openapi import OmadaOpenApiClient, OpenApiConfig, OpenApiError
from app.site_iot_server_inventory_coverage import (
    SiteIotServerInventoryCoverageError, project_iot_server_grid,
)


class SiteIotServerInventoryCoverageTests(unittest.TestCase):
    def setUp(self):
        self.client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "client-id", "client-secret",
            cert_sha256="a" * 64))
        self.site_ref = "b" * 24
        self.client._site_ids_by_ref = {self.site_ref: "site-id"}

    @staticmethod
    def grid(rows=(), total=None, size=100):
        rows = list(rows)
        return {"totalRows": len(rows) if total is None else total,
                "currentPage": 1, "currentSize": size, "data": rows}

    def test_empty_and_valid_row_are_value_free(self):
        self.assertFalse(project_iot_server_grid(self.grid())["partial"])
        marker = "PRIVATE_IOT_SENTINEL"
        row = {"id": marker, "name_iotServer": marker, "enable_iotServer": True,
               "serverUrl_iotServer": marker, "serverType_iotServer": 2,
               "deviceClasses_iotServer": [marker], "reportInterval_iotServer": 60,
               "authentication_iotServer": 1, "accessToken_iotServer": marker,
               "clientId_iotServer": marker, "rssiFormat_iotServer": 0,
               "filtersType_iotServer": [marker], "filters_iotServer": {marker: marker},
               "countOnly_iotServer": False, "blePeriodicTelemetry_iotServer": True,
               "rawData_iotServer": False}
        result = project_iot_server_grid(self.grid([row]))
        self.assertFalse(result["partial"])
        self.assertEqual(result["data"]["record_count"], 1)
        self.assertEqual(result["data"]["intentionally_omitted_known_field_count"], 3)
        self.assertEqual(result["data"]["field_coverage"]["deviceClasses_iotServer"]["type_valid"], 1)
        self.assertNotIn(marker, repr(result))

    def test_partial_unknown_fields_and_type_errors_are_aggregated(self):
        row = {"name_iotServer": "secret", "enable_iotServer": 1,
               "serverUrl_iotServer": "url", "unknownSentinel": "private"}
        result = project_iot_server_grid(self.grid([row], total=4))
        data = result["data"]
        self.assertTrue(result["partial"])
        self.assertEqual(data["unknown_field_count"], 1)
        self.assertEqual(data["intentionally_omitted_known_field_count"], 1)
        self.assertEqual(data["field_coverage"]["enable_iotServer"]["invalid"], 1)
        self.assertNotIn("secret", repr(result))
        self.assertNotIn("private", repr(result))

    def test_malformed_direct_grid_and_bool_as_integer_are_rejected(self):
        for value in (
            {"totalRows": True, "currentPage": 1, "currentSize": 100, "data": []},
            {"totalRows": 0, "currentPage": 2, "currentSize": 100, "data": []},
            {"totalRows": 0, "currentPage": 1, "currentSize": 100, "data": [],
             "result": {}},
            {"totalRows": 0, "currentPage": 1, "currentSize": 99, "data": []},
        ):
            with self.assertRaises(SiteIotServerInventoryCoverageError):
                project_iot_server_grid(value)

    def test_unknown_grid_keys_are_counted_without_values(self):
        result = project_iot_server_grid(self.grid() | {"unlistedSentinel": "private"})
        self.assertTrue(result["partial"])
        self.assertEqual(result["data"]["unknown_grid_field_count"], 1)
        self.assertNotIn("private", repr(result))

    def test_exact_upstream_path_query_site_and_one_request(self):
        good = "/openapi/v1/ctrl/sites/site-id/setting/iot/servers?page=1&pageSize=100"
        self.assertTrue(self.client._site_iot_server_request_valid(good))
        for bad in (good + "&searchKey=x", good.replace("page=1", "page=2"),
                    good.replace("&pageSize=100", "&pageSize=101"),
                    good.replace("page=1&pageSize=100", "pageSize=100&page=1"),
                    good.replace("/ctrl/", "/other-controller/")):
            self.assertFalse(self.client._site_iot_server_request_valid(bad), bad)
        marker = "PRIVATE_IOT_WIRE_SENTINEL"
        response = {"errorCode": 0, "result": self.grid([{
            "id": marker, "name_iotServer": marker, "enable_iotServer": True,
            "serverUrl_iotServer": marker, "serverType_iotServer": 0,
            "deviceClasses_iotServer": [marker], "authentication_iotServer": 0,
            "rssiFormat_iotServer": 0, "rawData_iotServer": False,
            "blePeriodicTelemetry_iotServer": False,
        }])}
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value=response) as request:
            result = self.client.read_site_iot_server_inventory_coverage(self.site_ref)
        request.assert_called_once_with(
            "GET", good, token="token")
        self.assertNotIn(marker, repr(result))

    def test_unknown_site_reference_stops_before_request(self):
        with patch.object(self.client, "_request_json") as request:
            with self.assertRaises(OpenApiError):
                self.client.read_site_iot_server_inventory_coverage("c" * 24)
        request.assert_not_called()

    def test_invalid_controller_envelope_is_generic(self):
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json",
                             return_value={"errorCode": 2, "msg": "private"}):
            with self.assertRaises(OpenApiError) as caught:
                self.client.read_site_iot_server_inventory_coverage(self.site_ref)
        self.assertEqual(caught.exception.code, "openapi_response_invalid")
        self.assertNotIn("private", str(caught.exception))
