import unittest
from unittest.mock import patch

from app.openapi import OmadaOpenApiClient, OpenApiConfig, OpenApiError
from app.site_ibeacon_device_inventory import (
    SiteIbeaconDeviceInventoryError, project_site_ibeacon_device_inventory,
    unwrap_site_ibeacon_device_inventory,
)


class SiteIbeaconDeviceInventoryTests(unittest.TestCase):
    def test_direct_grid_projection_is_bounded_and_redacted(self):
        sentinels = ["private-mac", "private-name", "private-model", "private-fw"]
        grid = {"totalRows": 1, "currentPage": 1, "currentSize": 100,
                "data": [{"mac": sentinels[0], "name": sentinels[1],
                          "showModel": sentinels[2], "firmwareVersion": sentinels[3],
                          "deviceType": "private-type", "type": 2, "statusCategory": 1}]}
        projected = project_site_ibeacon_device_inventory(grid)
        rendered = repr(projected)
        for value in sentinels + ["private-type"]:
            self.assertNotIn(value, rendered)
        self.assertEqual(projected["data"]["observed_row_count"], 1)
        self.assertEqual(projected["data"]["field_valid_type_row_counts"]["mac"], 1)
        self.assertFalse(projected["partial"])

    def test_empty_and_partial_top_level_grids(self):
        empty = project_site_ibeacon_device_inventory(
            {"totalRows": 0, "currentPage": 1, "currentSize": 100, "data": []})
        self.assertFalse(empty["partial"])
        partial = project_site_ibeacon_device_inventory({"data": [{"type": None, "extra": "secret"}]})
        self.assertTrue(partial["partial"])
        self.assertEqual(partial["invalid_field_count"], 1)
        self.assertEqual(partial["unknown_field_count"], 1)
        self.assertEqual(partial["data"]["field_invalid_row_counts"]["type"], 1)

    def test_envelope_malformed_and_wrong_query_are_rejected(self):
        with self.assertRaises(SiteIbeaconDeviceInventoryError):
            project_site_ibeacon_device_inventory({"errorCode": 0, "result": {"data": []}})
        client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "client-id", "client-secret", cert_sha256="a" * 64))
        site = "a" * 24
        valid = f"/openapi/v1/ctrl/sites/{site}/setting/iot/devices?page=1&pageSize=100"
        self.assertTrue(client._site_ibeacon_device_inventory_request_valid(valid))
        self.assertFalse(client._site_ibeacon_device_inventory_request_valid(valid.replace("/ctrl/", "/other/")))
        self.assertFalse(client._site_ibeacon_device_inventory_request_valid(valid.replace("pageSize=100", "pageSize=101")))
        self.assertFalse(client._site_ibeacon_device_inventory_request_valid(valid + "&page=2"))

    def test_only_exact_observed_success_envelope_is_unwrapped(self):
        grid = {"totalRows": 0, "currentPage": 1, "currentSize": 100, "data": []}
        self.assertEqual(unwrap_site_ibeacon_device_inventory(grid), grid)
        self.assertEqual(unwrap_site_ibeacon_device_inventory(
            {"errorCode": 0, "result": grid}), grid)
        self.assertEqual(unwrap_site_ibeacon_device_inventory(
            {"errorCode": 0, "msg": "Success", "result": grid}), grid)
        rejected = [
            {"errorCode": False, "result": grid},
            {"errorCode": 0.0, "result": grid},
            {"errorCode": -1, "result": grid},
            {"errorCode": 0, "result": []},
            {"errorCode": 0, "result": {"data": []}},
            {"errorCode": 0, "result": {**grid, "extra": "secret"}},
            {"errorCode": 0, "result": grid, "extra": "secret"},
            {"errorCode": 0, "result": grid, "msg": {"text": "secret"}},
            {"result": grid},
        ]
        for payload in rejected:
            with self.subTest(payload_shape=type(payload.get("result")).__name__):
                with self.assertRaises(SiteIbeaconDeviceInventoryError):
                    unwrap_site_ibeacon_device_inventory(payload)
        for bad_grid in (
            {**grid, "currentPage": True},
            {**grid, "currentSize": None},
            {**grid, "data": [{}] * 101},
            {**grid, "data": [{"type": None}]},
        ):
            with self.subTest(grid_shape=repr(bad_grid.keys())):
                with self.assertRaises(SiteIbeaconDeviceInventoryError):
                    unwrap_site_ibeacon_device_inventory({"errorCode": 0, "result": bad_grid})

    def test_real_request_json_path_returns_only_projected_direct_and_wrapped_grids(self):
        site_ref = "a" * 24
        client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "client-id", "client-secret", cert_sha256="a" * 64))
        client._site_ids_by_ref = {site_ref: "site-internal"}

        class Response:
            status = 200

            def __init__(self, payload):
                self.payload = payload

            def read(self, _limit):
                return self.payload

            def getheader(self, _name, _default=""):
                return "application/json"

        class Connection:
            _omada_tls_verified = True

            def __init__(self, payload):
                self.payload = payload
                self.requests = []

            def request(self, method, path, body=None, headers=None):
                self.requests.append((method, path))

            def getresponse(self):
                return Response(self.payload)

            def close(self):
                pass

        conn = Connection(
            b'{"totalRows":1,"currentPage":1,"currentSize":100,"data":'
            b'[{"mac":"private-mac","name":"private-name","type":1,'
            b'"statusCategory":2,"deviceType":"private-device-type"}]}')
        with patch.object(client, "_access_token", return_value="synthetic-token"), \
                patch.object(client, "_connection", return_value=conn):
            result = client.read_site_ibeacon_device_inventory_coverage(site_ref)
        self.assertEqual(conn.requests, [("GET", "/openapi/v1/ctrl/sites/site-internal/setting/iot/devices?page=1&pageSize=100")])
        self.assertNotIn("private-mac", repr(result))
        self.assertNotIn("private-name", repr(result))
        self.assertEqual(result["data"]["observed_row_count"], 1)
        partial_conn = Connection(b'{"data":[{"type":null,"name":"private-partial-name"}]}')
        with patch.object(client, "_access_token", return_value="synthetic-token"), \
                patch.object(client, "_connection", return_value=partial_conn):
            partial = client.read_site_ibeacon_device_inventory_coverage(site_ref)
        self.assertTrue(partial["partial"])
        self.assertEqual(partial["data"]["observed_row_count"], 1)
        self.assertNotIn("private-partial-name", repr(partial))
        empty_conn = Connection(
            b'{"errorCode":0,"msg":"private-envelope-message","result":{"totalRows":0,"currentPage":1,'
            b'"currentSize":100,"data":[]}}')
        with patch.object(client, "_access_token", return_value="synthetic-token"), \
                patch.object(client, "_connection", return_value=empty_conn):
            empty = client.read_site_ibeacon_device_inventory_coverage(site_ref)
        self.assertEqual(empty["data"]["observed_row_count"], 0)
        self.assertFalse(empty["partial"])
        self.assertNotIn("private-envelope-message", repr(empty))
        wrapped = Connection(
            b'{"errorCode":0,"result":{"totalRows":1,"currentPage":1,'
            b'"currentSize":100,"data":[{"mac":"wrapped-private-mac",'
            b'"name":"wrapped-private-name","type":null}]}}')
        with patch.object(client, "_access_token", return_value="synthetic-token"), \
                patch.object(client, "_connection", return_value=wrapped):
            wrapped_result = client.read_site_ibeacon_device_inventory_coverage(site_ref)
        self.assertEqual(wrapped.requests, [(
            "GET", "/openapi/v1/ctrl/sites/site-internal/setting/iot/devices?page=1&pageSize=100")])
        self.assertEqual(wrapped_result["data"]["observed_row_count"], 1)
        self.assertTrue(wrapped_result["partial"])
        self.assertNotIn("wrapped-private-mac", repr(wrapped_result))
        self.assertNotIn("wrapped-private-name", repr(wrapped_result))
        bad = Connection(b"{}")
        with patch.object(client, "_connection", return_value=bad):
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                client._request_json("GET", "/openapi/v1/ctrl/sites/site-internal/setting/iot/devices?page=2&pageSize=100",
                                     token="synthetic-token")
        self.assertFalse(bad.requests)

    def test_real_request_json_rejects_envelope_and_upstream_error(self):
        site_ref = "a" * 24
        client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "client-id", "client-secret", cert_sha256="a" * 64))
        client._site_ids_by_ref = {site_ref: "site-internal"}

        class Response:
            status = 200

            def __init__(self, body):
                self.body = body

            def read(self, _limit):
                return self.body

            def getheader(self, _name, _default=""):
                return "application/json"

        class Connection:
            _omada_tls_verified = True

            def __init__(self, body):
                self.body = body
                self.requests = []

            def request(self, method, path, body=None, headers=None):
                self.requests.append((method, path))

            def getresponse(self):
                return Response(self.body)

            def close(self):
                pass

        envelope = Connection(b'{"errorCode":0,"result":{"data":[]}}')
        with patch.object(client, "_access_token", return_value="synthetic-token"), \
                patch.object(client, "_connection", return_value=envelope):
            with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                client.read_site_ibeacon_device_inventory_coverage(site_ref)
        self.assertEqual(len(envelope.requests), 1)
        rejected = Connection(b'{"errorCode":-1005}')
        with patch.object(client, "_access_token", return_value="synthetic-token"), \
                patch.object(client, "_connection", return_value=rejected):
            with self.assertRaisesRegex(OpenApiError, "openapi_rejected"):
                client.read_site_ibeacon_device_inventory_coverage(site_ref)
        self.assertEqual(len(rejected.requests), 1)


if __name__ == "__main__":
    unittest.main()
