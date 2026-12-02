from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from app.openapi import OmadaOpenApiClient, OpenApiConfig, OpenApiError
from app.site_mac_auth_settings_summary import (
    MacAuthSettingsError, summarize_site_mac_auth_settings,
)


SITE_REF = "a" * 24


class MacAuthSettingsProjectionTests(unittest.TestCase):
    def test_enable_values_and_all_optional_field_types_are_redacted(self):
        sentinels = ("private-ssid", "private-profile-id", "private-nas-id", "nested-secret")
        settings = {
            "ssids": [sentinels[0]], "radiusProfileId": sentinels[1],
            "mabEnable": True, "macFormat": 12, "emptyPwdEnable": False,
            "nasId": sentinels[2],
        }
        for enabled, expected in ((True, "enabled"), (False, "disabled")):
            result = summarize_site_mac_auth_settings({
                **settings, "enable": enabled,
            })
            self.assertEqual(result["data"]["enable"], enabled)
            self.assertEqual(result["data"]["enable_state"], expected)
            self.assertEqual(result["data"]["field_states"], {
                "enable": {"present": True, "type_state": "valid"},
                "ssids": {"present": True, "type_state": "valid"},
                "radiusProfileId": {"present": True, "type_state": "valid"},
                "mabEnable": {"present": True, "type_state": "valid"},
                "macFormat": {"present": True, "type_state": "valid"},
                "emptyPwdEnable": {"present": True, "type_state": "valid"},
                "nasId": {"present": True, "type_state": "valid"},
            })
            self.assertFalse(result["partial"])
            for sentinel in sentinels:
                self.assertNotIn(sentinel, repr(result))
            self.assertNotIn("nested-secret", repr(result))

    def test_absent_optional_fields_are_neutral_and_enable_is_unknown(self):
        result = summarize_site_mac_auth_settings({})
        self.assertIsNone(result["data"]["enable"])
        self.assertEqual(result["data"]["enable_state"], "unknown")
        self.assertEqual(result["missing_optional_field_count"], 7)
        self.assertFalse(result["partial"])
        self.assertTrue(all(not state["present"]
                            for state in result["data"]["field_states"].values()))

    def test_null_and_invalid_types_are_distinguished_and_partial(self):
        for value, expected_state in ((None, "null"), ("true", "invalid"), (1, "invalid")):
            result = summarize_site_mac_auth_settings({"enable": value})
            self.assertIsNone(result["data"]["enable"])
            self.assertEqual(result["data"]["enable_state"], "unknown")
            self.assertEqual(result["data"]["field_states"]["enable"]["type_state"],
                             expected_state)
            self.assertTrue(result["partial"])
        invalid = summarize_site_mac_auth_settings({
            "enable": False, "ssids": {}, "radiusProfileId": None,
            "mabEnable": 0, "macFormat": True, "emptyPwdEnable": "false",
            "nasId": [],
        })
        self.assertEqual(invalid["invalid_field_count"], 6)
        self.assertTrue(invalid["partial"])

    def test_unknown_fields_and_malformed_results_are_bounded(self):
        result = summarize_site_mac_auth_settings({"future_secret_key": "secret"})
        self.assertEqual(result["unknown_field_count"], 1)
        self.assertTrue(result["partial"])
        self.assertNotIn("future_secret_key", repr(result))
        self.assertNotIn("secret", repr(result))
        for malformed in (None, [], {str(n): n for n in range(17)}):
            with self.subTest(kind=type(malformed).__name__), \
                    self.assertRaises(MacAuthSettingsError):
                summarize_site_mac_auth_settings(malformed)


class MacAuthSettingsClientTests(unittest.TestCase):
    def setUp(self):
        self.client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "client-id", "client-secret",
            cert_sha256="a" * 64))
        self.client._site_ids_by_ref[SITE_REF] = "site_1"

    def test_real_request_json_path_is_fixed_and_query_free(self):
        class Response:
            status = 200

            def __init__(self, body):
                self.body = json.dumps(body).encode()

            def read(self, size=-1):
                return self.body if size < 0 else self.body[:size]

            def getheader(self, name, default=None):
                return {"Content-Type": "application/json",
                        "Content-Length": str(len(self.body))}.get(name, default)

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

        source = {"enable": True, "ssids": ["private-ssid"],
                  "radiusProfileId": "private-profile-id", "mabEnable": True,
                  "macFormat": 22, "emptyPwdEnable": False,
                  "nasId": "private-nas-id"}
        conn = Connection({"errorCode": 0, "result": source})
        with patch.object(self.client, "_access_token", return_value="synthetic-token"), \
                patch.object(self.client, "_connection", return_value=conn):
            result = self.client.read_site_mac_auth_settings_summary(SITE_REF)
        self.assertEqual(conn.requests, [(
            "GET", "/openapi/v1/ctrl/sites/site_1/mac-auth")])
        self.assertTrue(result["data"]["enable"])
        for sentinel in ("private-ssid", "private-profile-id", "private-nas-id", "22"):
            self.assertNotIn(sentinel, repr(result))

    def test_missing_null_malformed_result_and_upstream_errors_are_rejected(self):
        for payload in ({"result": None}, {"result": []}, {}):
            with self.subTest(kind=type(payload.get("result")).__name__), \
                    patch.object(self.client, "_access_token", return_value="token"), \
                    patch.object(self.client, "_request_json", return_value=payload):
                with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                    self.client.read_site_mac_auth_settings_summary(SITE_REF)
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json",
                             side_effect=OpenApiError("openapi_rejected")):
            with self.assertRaisesRegex(OpenApiError, "openapi_rejected"):
                self.client.read_site_mac_auth_settings_summary(SITE_REF)

    def test_allowlist_rejects_query_controller_suffix_and_non_get(self):
        path = "/openapi/v1/ctrl/sites/site_1/mac-auth"
        self.assertTrue(self.client._site_mac_auth_settings_request_valid(path))
        self.assertFalse(self.client._site_mac_auth_settings_request_valid(path + "?page=1"))
        self.assertFalse(self.client._site_mac_auth_settings_request_valid(
            path.replace("/ctrl/", "/other/")))
        self.assertFalse(self.client._site_mac_auth_settings_request_valid(path + "/allow"))
        with patch.object(self.client, "_connection") as connection:
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json("POST", path, token="token")
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json("GET", path + "?page=1", token="token")
        connection.assert_not_called()


if __name__ == "__main__":
    unittest.main()
