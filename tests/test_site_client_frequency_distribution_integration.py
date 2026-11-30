import unittest
from unittest.mock import patch

from app.openapi import OmadaOpenApiClient, OpenApiConfig, OpenApiError


class SiteClientFrequencyDistributionIntegrationTests(unittest.TestCase):
    def test_fixed_route_and_documented_client_totals(self):
        site_ref = "a" * 24
        client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "client-id", "client-secret",
            cert_sha256="a" * 64))
        with patch.object(client, "_resolve_site_ref", return_value=site_ref), \
                patch.object(client, "_access_token", return_value="token"), \
                patch.object(client, "_request_json", return_value={
                    "result": {"total": 18, "wiredClient": 6, "wirelessClient": 12}}) as req:
            result = client.read_site_client_frequency_distribution_summary(site_ref)
        req.assert_called_once_with(
            "GET", "/openapi/v1/ctrl/sites/" + site_ref
            + "/dashboard/client-freq-distribution", token="token")
        self.assertEqual(result["data"]["total_client_count"], 18)
        self.assertEqual(result["data"]["wireless_client_count"], 12)


    def test_only_bounded_object_lists_with_strict_success_are_partial(self):
        site_ref = "a" * 24
        client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "client-id", "client-secret",
            cert_sha256="a" * 64))
        valid = {"errorCode": 0, "result": [{"fixture_field": "fixture_value"}, {}]}
        invalid = (
            {"errorCode": 0, "result": []},
            {"errorCode": 0, "result": [{}] * 17},
            {"errorCode": 0, "result": [{}, "fixture_row"]},
            {"errorCode": False, "result": [{}]},
            {"errorCode": "0", "result": [{}]},
            {"errorCode": 0.0, "result": [{}]},
            {"result": [{}]},
        )
        with patch.object(client, "_resolve_site_ref", return_value=site_ref),                 patch.object(client, "_access_token", return_value="token"),                 patch.object(client, "_request_json", side_effect=[valid, *invalid]):
            result = client.read_site_client_frequency_distribution_summary(site_ref)
            self.assertEqual(result, {
                "status": "partial",
                "resource": "site_client_frequency_distribution_summary",
                "site_ref": site_ref,
                "partial": True,
                "data": {},
                "source_shape": "unmapped_object_list",
                "observed_row_count": 2,
            })
            for envelope in invalid:
                with self.subTest(envelope=envelope):
                    with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                        client.read_site_client_frequency_distribution_summary(site_ref)


if __name__ == "__main__":
    unittest.main()
