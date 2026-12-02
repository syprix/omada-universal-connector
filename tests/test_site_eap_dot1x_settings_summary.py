from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from app.openapi import OmadaOpenApiClient, OpenApiConfig, OpenApiError
from app.site_eap_dot1x_settings_summary import (
    EapDot1xSettingsError, summarize_site_eap_dot1x_settings,
)


SITE_REF = "a" * 24


class EapDot1xSettingsProjectionTests(unittest.TestCase):
    def test_enable_states_and_optional_presence_types_are_redacted(self):
        sentinels = ("private-profile-id", "private-format", "private-vlan-value")
        for enabled, expected in ((True, "enabled"), (False, "disabled")):
            result = summarize_site_eap_dot1x_settings({
                "enable": enabled, "radiusProfileId": sentinels[0],
                "macFormat": 12, "guestVlanSetting": {"nested": sentinels[2]},
            })
            self.assertEqual(result["data"]["enable"], enabled)
            self.assertEqual(result["data"]["enable_state"], expected)
            self.assertEqual(result["data"]["optional_field_states"], {
                "radiusProfileId": {"present": True, "type_state": "valid"},
                "macFormat": {"present": True, "type_state": "valid"},
                "guestVlanSetting": {"present": True, "type_state": "valid"},
            })
            self.assertFalse(result["partial"])
            for value in sentinels:
                self.assertNotIn(value, repr(result))
            self.assertNotIn("nested", repr(result))

    def test_missing_optional_fields_are_neutral_and_invalid_fields_unknown(self):
        neutral = summarize_site_eap_dot1x_settings({"enable": False})
        self.assertFalse(neutral["partial"])
        self.assertEqual(neutral["missing_field_count"], 0)
        self.assertEqual(neutral["data"]["enable"], False)

        for invalid_enable in (None, "true", 1):
            result = summarize_site_eap_dot1x_settings({"enable": invalid_enable})
            self.assertIsNone(result["data"]["enable"])
            self.assertEqual(result["data"]["enable_state"], "unknown")
            self.assertTrue(result["partial"])
            self.assertEqual(result["invalid_field_count"], 1)

        missing = summarize_site_eap_dot1x_settings({})
        self.assertIsNone(missing["data"]["enable"])
        self.assertEqual(missing["data"]["enable_state"], "unknown")
        self.assertTrue(missing["partial"])
        self.assertEqual(missing["missing_field_count"], 1)

        invalid_optional = summarize_site_eap_dot1x_settings({
            "enable": True, "radiusProfileId": None, "macFormat": True,
            "guestVlanSetting": [],
        })
        self.assertTrue(invalid_optional["partial"])
        self.assertEqual(invalid_optional["invalid_field_count"], 3)

    def test_unknown_fields_and_malformed_results_are_bounded(self):
        result = summarize_site_eap_dot1x_settings({"enable": True, "future": "secret"})
        self.assertTrue(result["partial"])
        self.assertEqual(result["unknown_field_count"], 1)
        self.assertNotIn("secret", repr(result))
        for malformed in (None, [], {str(n): n for n in range(17)}):
            with self.subTest(kind=type(malformed).__name__), self.assertRaises(EapDot1xSettingsError):
                summarize_site_eap_dot1x_settings(malformed)


class EapDot1xSettingsClientTests(unittest.TestCase):
    def setUp(self):
        self.client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "client-id", "client-secret",
            cert_sha256="a" * 64))
        self.client._site_ids_by_ref[SITE_REF] = "site_1"

    def test_fixed_query_free_read_with_fake_request_json_transport(self):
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

        sentinels = ("private-profile-id", "private-vlan-value")
        conn = Connection({"errorCode": 0, "result": {
            "enable": True, "radiusProfileId": sentinels[0],
            "macFormat": 2, "guestVlanSetting": {"id": sentinels[1]},
        }})
        with patch.object(self.client, "_access_token", return_value="synthetic-token"), \
                patch.object(self.client, "_connection", return_value=conn):
            result = self.client.read_site_eap_dot1x_settings_summary(SITE_REF)
        self.assertEqual(conn.requests, [(
            "GET", "/openapi/v1/ctrl/sites/site_1/dot1x/eap")])
        self.assertEqual(result["data"]["enable"], True)
        self.assertFalse(result["partial"])
        for sentinel in sentinels:
            self.assertNotIn(sentinel, repr(result))

    def test_missing_null_malformed_and_upstream_errors_are_rejected(self):
        for payload in ({"result": None}, {"result": []}, {}):
            with self.subTest(payload=type(payload.get("result")).__name__), \
                    patch.object(self.client, "_access_token", return_value="token"), \
                    patch.object(self.client, "_request_json", return_value=payload):
                with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                    self.client.read_site_eap_dot1x_settings_summary(SITE_REF)

        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": {"enable": "true"}}):
            invalid_enable = self.client.read_site_eap_dot1x_settings_summary(SITE_REF)
        self.assertIsNone(invalid_enable["data"]["enable"])
        self.assertEqual(invalid_enable["data"]["enable_state"], "unknown")
        self.assertTrue(invalid_enable["partial"])

        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json",
                             side_effect=OpenApiError("openapi_rejected")):
            with self.assertRaisesRegex(OpenApiError, "openapi_rejected"):
                self.client.read_site_eap_dot1x_settings_summary(SITE_REF)

    def test_fixed_path_validator_rejects_query_controller_method_and_neighbor(self):
        path = "/openapi/v1/ctrl/sites/site_1/dot1x/eap"
        self.assertTrue(self.client._site_eap_dot1x_settings_request_valid(path))
        self.assertFalse(self.client._site_eap_dot1x_settings_request_valid(path + "?page=1"))
        self.assertFalse(self.client._site_eap_dot1x_settings_request_valid(
            path.replace("/ctrl/", "/other/")))
        self.assertFalse(self.client._site_eap_dot1x_settings_request_valid(path + "/candidates"))
        with patch.object(self.client, "_connection") as connection:
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json("POST", path, token="token")
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json("GET", path + "?page=1", token="token")
        connection.assert_not_called()


if __name__ == "__main__":
    unittest.main()
