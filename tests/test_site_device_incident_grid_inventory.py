from __future__ import annotations

import json
import tempfile
import unittest
from unittest.mock import patch

from app.openapi import OmadaOpenApiClient, OpenApiConfig, OpenApiError
from app.site_device_incident_grid_inventory import project_device_incident_grid


class FakeResponse:
    def __init__(self, payload: object) -> None:
        self.body = json.dumps(payload).encode()
        self.status = 200

    def read(self, limit: int = -1) -> bytes:
        return self.body if limit < 0 else self.body[:limit]

    def getheader(self, name: str, default: str = "") -> str:
        return {"Content-Type": "application/json",
                "Content-Length": str(len(self.body))}.get(name, default)


class FakeConnection:
    def __init__(self, payload: object) -> None:
        self.response = FakeResponse(payload)
        self.calls: list[tuple[str, str, object, object]] = []

    def request(self, method: str, path: str, body: object = None,
                headers: object = None) -> None:
        self.calls.append((method, path, body, headers))

    def getresponse(self) -> FakeResponse:
        return self.response

    def close(self) -> None:
        pass


class SiteDeviceIncidentGridInventoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "controller_1", "unused-id", "unused-secret",
            cert_sha256="a" * 64, page_size=100, max_pages=3,
        ))
        self.site_ref = self.client._opaque_ref("site", "private-site-id")
        self.device_mac = "02:00:00:00:00:02"
        self.device_ref = self.client._opaque_ref(
            "device", "private-site-id:private-device-id")

    @staticmethod
    def grid(rows: list[object], total: int | None = None) -> dict[str, object]:
        return {"errorCode": 0, "result": {
            "totalRows": len(rows) if total is None else total,
            "currentPage": 1, "currentSize": len(rows), "data": rows,
        }}

    def read_with_fake_transport(self, target: object,
                                 devices: list[object] | None = None,
                                 site_rows: list[object] | None = None,
                                 requested_ref: str | None = None):
        replies = [
            self.grid(site_rows if site_rows is not None else
                      [{"siteId": "private-site-id"}]),
            self.grid(devices if devices is not None else [{
                "deviceId": "private-device-id", "deviceType": "ap",
                "mac": self.device_mac, "deviceName": "private-device-name",
            }]),
            target,
        ]
        connections = [FakeConnection(item) for item in replies]
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", side_effect=connections) as connect:
            result = self.client.read_site_device_incident_grid_inventory_coverage(
                self.site_ref, requested_ref or self.device_ref)
        return result, connections, connect

    def test_projector_counts_only_schema_states_for_empty_and_filled_pages(self) -> None:
        empty = project_device_incident_grid({
            "totalRows": 0, "currentPage": 1, "currentSize": 0, "data": [],
            "statistic": {"secret_statistic": "private"},
        })
        self.assertEqual(empty["row_count"], 0)
        self.assertFalse(empty["partial"])

        filled = project_device_incident_grid({
            "totalRows": 4, "currentPage": 1, "currentSize": 1,
            "statistic": {"private_stat": "private-statistic"},
            "data": [{
                "anomalyCode": "private-code", "category": 1, "level": 2,
                "titleParams": {"name": "private-name"},
                "contentParams": {"address": "private-address"},
                "objectType": "private-type", "object": ["private-object"],
                "count": 99, "lastTime": 123456, "firstTime": 123000,
                "status": 1, "devices": {"mac": "private-mac"},
                "clients": {"ip": "private-ip"},
                "influencingDevices": [{"value": "private-device"}],
                "influencingClients": [{"value": "private-client"}],
                "causes": ["private-cause"], "futureField": "private-future",
            }],
        })
        self.assertEqual(filled["row_count"], 1)
        self.assertTrue(filled["partial"])
        self.assertEqual(filled["unknown_row_field_count"], 1)
        encoded = json.dumps(filled)
        for sentinel in ("private-code", "private-name", "private-address", "private-statistic",
                         "private-object", "private-mac", "private-ip", "private-device",
                         "private-client", "private-cause", "private-future", "123456", "99"):
            self.assertNotIn(sentinel, encoded)

    def test_projector_marks_null_wrong_types_malformed_rows_and_overcap_partial(self) -> None:
        invalid = project_device_incident_grid({
            "totalRows": None, "currentPage": 1, "currentSize": 1, "data": [
                {"status": None, "count": True}, "malformed-row",
            ],
        })
        self.assertTrue(invalid["partial"])
        self.assertEqual(invalid["malformed_row_count"], 1)
        self.assertEqual(invalid["grid_field_states"]["totalRows"]["type_state"], "null")
        self.assertEqual(invalid["row_field_coverage"]["status"]["type_invalid_count"], 1)
        self.assertEqual(invalid["row_field_coverage"]["count"]["type_invalid_count"], 1)

        overcap = project_device_incident_grid({
            "totalRows": 101, "currentPage": 1, "currentSize": 101,
            "data": [{}] * 101,
        })
        self.assertEqual(overcap["row_count"], 100)
        self.assertEqual(overcap["omitted_from_projection_count"], 1)
        self.assertTrue(overcap["partial"])
        missing = project_device_incident_grid({"currentPage": 1})
        self.assertEqual(missing["source_state"], "missing_data")
        self.assertIsNone(missing["row_count"])
        self.assertTrue(missing["partial"])

    def test_reader_refreshes_site_and_devices_then_makes_one_fixed_target_get(self) -> None:
        target = self.grid([{"anomalyCode": "private-code", "count": 1}], total=1)
        result, connections, _ = self.read_with_fake_transport(target)
        paths = [call[1] for connection in connections for call in connection.calls]
        self.assertEqual(paths, [
            "/openapi/v1/controller_1/sites?page=1&pageSize=100",
            "/openapi/v1/controller_1/sites/private-site-id/devices?page=1&pageSize=100",
            "/openapi/v1/controller_1/sites/private-site-id/incident/"
            "02:00:00:00:00:02?page=1&pageSize=100",
        ])
        self.assertEqual(result["resource"], "site_device_incident_grid_inventory_coverage")
        self.assertEqual(result["site_binding_state"], "unique")
        self.assertEqual(result["device_binding_state"], "unique")
        self.assertEqual(result["row_count"], 1)
        for sentinel in ("private-code", "private-device-id", self.device_mac,
                         "private-site-id", "private-device-name"):
            self.assertNotIn(sentinel, json.dumps(result))

    def test_explicit_device_selection_is_order_independent_and_duplicate_mac_blocks(self) -> None:
        devices = [
            {"deviceId": "gateway-id", "deviceType": "gateway",
             "mac": "02:00:00:00:00:03"},
            {"deviceId": "ap-high", "deviceType": "ap", "mac": "02:00:00:00:00:05"},
            {"deviceId": "ap-low", "deviceType": "ap", "mac": "02:00:00:00:00:01"},
        ]
        selected_ref = self.client._opaque_ref("device", "private-site-id:ap-high")
        result, connections, _ = self.read_with_fake_transport(
            self.grid([]), devices, requested_ref=selected_ref)
        paths = [call[1] for connection in connections for call in connection.calls]
        target_path = next(path for path in paths if "/incident/" in path)
        self.assertIn("/incident/02:00:00:00:00:05?page=1&pageSize=100", target_path)
        self.assertEqual(result["target_state"], "valid_grid")
        reordered, reordered_connections, _ = self.read_with_fake_transport(
            self.grid([]), list(reversed(devices)), requested_ref=selected_ref)
        reordered_path = next(call[1] for connection in reordered_connections
                              for call in connection.calls if "/incident/" in call[1])
        self.assertEqual(reordered_path, target_path)
        self.assertEqual(reordered["device_binding_state"], "unique")

        duplicate = [
            {"deviceId": "gateway-id", "deviceType": "gateway",
             "mac": "02:00:00:00:00:03"},
            {"deviceId": "ap-id", "deviceType": "ap", "mac": "02:00:00:00:00:03"},
        ]
        selected_ap = self.client._opaque_ref("device", "private-site-id:ap-id")
        stopped, stopped_connections, _ = self.read_with_fake_transport(
            self.grid([]), duplicate, requested_ref=selected_ap)
        self.assertEqual(stopped["device_binding_state"], "ambiguous")
        paths = [call[1] for connection in stopped_connections for call in connection.calls]
        self.assertEqual(len(paths), 2)

    def test_invalid_missing_foreign_and_unsupported_device_refs_never_target(self) -> None:
        with patch.object(self.client, "_connection") as connect:
            with self.assertRaisesRegex(OpenApiError, "device_ref_invalid"):
                self.client.read_site_device_incident_grid_inventory_coverage(
                    self.site_ref, "not-an-opaque-ref")
            connect.assert_not_called()

        missing_ref = "f" * 24
        missing, connections, _ = self.read_with_fake_transport(
            self.grid([]), requested_ref=missing_ref)
        self.assertEqual(missing["device_binding_state"], "missing")
        self.assertEqual(sum(len(connection.calls) for connection in connections), 2)

        switch = [{"deviceId": "private-device-id", "deviceType": "switch",
                   "mac": self.device_mac}]
        unsupported, connections, _ = self.read_with_fake_transport(self.grid([]), switch)
        self.assertEqual(unsupported["device_binding_state"], "unsupported")
        self.assertEqual(sum(len(connection.calls) for connection in connections), 2)

    def test_missing_ambiguous_or_foreign_site_has_no_target_get(self) -> None:
        missing, connections, _ = self.read_with_fake_transport(
            self.grid([]), site_rows=[{"siteId": "different-site"}])
        self.assertEqual(missing["site_binding_state"], "missing")
        self.assertEqual(sum(len(connection.calls) for connection in connections), 1)

        ambiguous, connections, _ = self.read_with_fake_transport(
            self.grid([]), site_rows=[{"siteId": "private-site-id"},
                                      {"siteId": "private-site-id"}])
        self.assertEqual(ambiguous["site_binding_state"], "ambiguous")
        self.assertEqual(sum(len(connection.calls) for connection in connections), 1)

    def test_controller_error_and_invalid_envelope_are_redacted(self) -> None:
        result, connections, _ = self.read_with_fake_transport({
            "errorCode": -123, "msg": "private-controller-message",
            "result": {"private": "do-not-return"},
        })
        self.assertEqual(result["target_state"], "controller_error")
        self.assertEqual(sum(len(connection.calls) for connection in connections), 3)
        self.assertNotIn("-123", json.dumps(result))
        self.assertNotIn("private-controller-message", json.dumps(result))

        result, _, _ = self.read_with_fake_transport({"errorCode": True, "result": []})
        self.assertEqual(result["target_state"], "invalid_envelope")
        self.assertNotIn("result", json.dumps(result))

    def test_request_allowlist_accepts_only_fixed_first_page_incident_path(self) -> None:
        site_id = "private-site-id"
        base = f"/openapi/v1/controller_1/sites/{site_id}/incident/{self.device_mac}"
        self.client._site_ids_by_ref[self.site_ref] = site_id
        self.assertTrue(self.client._device_incident_grid_request_valid(
            base + "?page=1&pageSize=100"))
        rejected = [
            base,
            base + "?page=1&pageSize=101",
            base + "?page=1&pageSize=100&filters.status=1",
            base + "?page=2&pageSize=100",
            base.replace("controller_1", "controller_2") + "?page=1&pageSize=100",
            base.replace(site_id, "other-site") + "?page=1&pageSize=100",
            base + "/extra?page=1&pageSize=100",
            base.replace("02:00:00:00:00:02", "invalid") + "?page=1&pageSize=100",
        ]
        with patch.object(self.client, "_connection") as connect:
            for path in rejected:
                with self.subTest(path=path):
                    with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                        self.client._request_json("GET", path, token="token")
        connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
