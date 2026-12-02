import unittest
from unittest.mock import patch

from app.openapi import OmadaOpenApiClient, OpenApiConfig, OpenApiError


class SiteAuditNotificationIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "client-id", "client-secret",
            cert_sha256="a" * 64))
        self.site_ref = "b" * 24
        self.client._site_ids_by_ref = {self.site_ref: "site-id"}

    def test_fixed_site_route_and_redacted_projection(self):
        raw = {
            "webhookConfig": {"url": "private-url", "token": "private-token"},
            "auditLogNotifications": [
                {"rule": "private-rule", "destination": "private-destination"},
            ],
        }
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json",
                             return_value={"errorCode": 0, "result": raw}) as request:
            result = self.client.read_site_audit_notification(self.site_ref)
        request.assert_called_once_with(
            "GET", "/openapi/v1/ctrl/sites/site-id/site/audit-notification", token="token")
        self.assertEqual(result["resource"], "site_audit_notification")
        self.assertEqual(result["data"]["audit_log_notification_count"], 1)
        self.assertNotIn("private-url", str(result))
        self.assertNotIn("private-token", str(result))
        self.assertNotIn("private-rule", str(result))
        self.assertFalse(result["partial"])

    def test_error_wrapper_bad_result_and_nonmatching_paths_are_rejected(self):
        for payload in ({"errorCode": 1, "result": {}},
                        {"errorCode": 0, "result": []}):
            with patch.object(self.client, "_access_token", return_value="token"), \
                    patch.object(self.client, "_request_json", return_value=payload):
                with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                    self.client.read_site_audit_notification(self.site_ref)

        good = "/openapi/v1/ctrl/sites/site-id/site/audit-notification"
        for path in (good + "?page=1", good.replace("/ctrl/", "/other/")):
            with self.subTest(path=path), self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json("GET", path, token="token")


if __name__ == "__main__":
    unittest.main()
