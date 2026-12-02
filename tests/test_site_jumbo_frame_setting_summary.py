from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from app.openapi import OmadaOpenApiClient, OpenApiConfig, OpenApiError
from app.site_jumbo_frame_setting_summary import (
    MISSING_JUMBO_RESULT, SiteJumboFrameSettingError,
    project_site_jumbo_frame_setting,
)


SITE_REF = "a" * 24


class SiteJumboFrameSettingProjectionTests(unittest.TestCase):
    def test_only_documented_in_range_int32_is_returned(self):
        for size in (1518, 9216):
            result = project_site_jumbo_frame_setting({"size": size})
            self.assertEqual(result["size_state"], "valid")
            self.assertEqual(result["size_bytes"], size)
            self.assertFalse(result["partial"])

        partial = project_site_jumbo_frame_setting({"size": 9000, "privateName": "secret"})
        self.assertEqual(partial["size_bytes"], 9000)
        self.assertEqual(partial["unknown_field_count"], 1)
        self.assertTrue(partial["partial"])
        self.assertNotIn("privateName", json.dumps(partial))
        self.assertNotIn("secret", json.dumps(partial))

    def test_missing_null_wrong_type_and_out_of_range_are_unknown(self):
        cases = (
            ({}, "missing"), ({"size": None}, "null"),
            ({"size": True}, "invalid"), ({"size": 1518.0}, "invalid"),
            ({"size": "1518"}, "invalid"), ({"size": 1517}, "out_of_range"),
            ({"size": 9217}, "out_of_range"), ({"size": 1 << 31}, "invalid"),
        )
        for source, expected in cases:
            with self.subTest(state=expected, source_type=type(source.get("size"))):
                result = project_site_jumbo_frame_setting(source)
                self.assertEqual(result["size_state"], expected)
                self.assertIsNone(result["size_bytes"])
                self.assertTrue(result["partial"])

        for source, expected in ((MISSING_JUMBO_RESULT, "result_missing"),
                                 (None, "result_null")):
            result = project_site_jumbo_frame_setting(source)
            self.assertEqual(result["source_state"], expected)
            self.assertEqual(result["size_state"], "unknown")
            self.assertIsNone(result["size_bytes"])
            self.assertTrue(result["partial"])

    def test_only_object_result_is_accepted(self):
        for value in ("private", [], 4, True):
            with self.subTest(result_type=type(value)):
                with self.assertRaisesRegex(SiteJumboFrameSettingError, "result_invalid"):
                    project_site_jumbo_frame_setting(value)


class SiteJumboFrameSettingClientTests(unittest.TestCase):
    def setUp(self):
        self.client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "client-id", "client-secret",
            cert_sha256="a" * 64))
        self.client._site_ids_by_ref[SITE_REF] = "site_1"

    def _connection(self, payload):
        class Response:
            status = 200
            def __init__(self, value): self.body = json.dumps(value).encode()
            def read(self, size=-1): return self.body if size < 0 else self.body[:size]
            def getheader(self, name, default=None):
                return {"Content-Type": "application/json",
                        "Content-Length": str(len(self.body))}.get(name, default)
        class Connection:
            _omada_tls_verified = True
            def __init__(self): self.calls = []
            def request(self, method, path, body=None, headers=None):
                self.calls.append((method, path, body, headers or {}))
            def getresponse(self): return Response(payload)
            def close(self): pass
        return Connection()

    def test_normal_request_json_uses_exact_fixed_get(self):
        connection = self._connection({"errorCode": 0, "result": {"size": 9216}})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            result = self.client.read_site_jumbo_frame_setting_summary(SITE_REF)
        self.assertEqual(connection.calls[0][:2], (
            "GET", "/openapi/v1/ctrl/sites/site_1/jumbo"))
        self.assertEqual(result["size_status"], "configured")
        self.assertEqual(result["size_bytes"], 9216)
        self.assertFalse(result["partial"])

    def test_unavailable_values_and_controller_error(self):
        for envelope, expected in (({"errorCode": 0}, "unknown"),
                                   ({"errorCode": 0, "result": None}, "unknown"),
                                   ({"errorCode": 0, "result": {"size": 9217}}, "unknown")):
            connection = self._connection(envelope)
            with patch.object(self.client, "_access_token", return_value="token"), \
                    patch.object(self.client, "_connection", return_value=connection):
                result = self.client.read_site_jumbo_frame_setting_summary(SITE_REF)
            self.assertEqual(result["size_status"], expected)
            self.assertIsNone(result["size_bytes"])
        connection = self._connection({"errorCode": -1300, "msg": "private error"})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            with self.assertRaises(OpenApiError):
                self.client.read_site_jumbo_frame_setting_summary(SITE_REF)

    def test_route_allowlist_rejects_query_wrong_controller_method_and_suffix(self):
        base = "/openapi/v1/ctrl/sites/site_1/jumbo"
        for method, path in (("GET", base + "?include=values"),
                             ("GET", base.replace("/ctrl/", "/other/")),
                             ("POST", base), ("GET", base + "/extra")):
            with self.subTest(method=method, path=path), \
                    patch.object(self.client, "_connection") as connect:
                with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                    self.client._request_json(method, path, token="token")
                connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
