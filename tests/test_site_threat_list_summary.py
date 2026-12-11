import unittest
from datetime import datetime, timezone
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from app.openapi import OmadaOpenApiClient, OpenApiConfig, OpenApiError
from app.site_threat_list_summary import SiteThreatListError, project_site_threat_list


def record(severity=4):
    return {
        "id": "SENTINEL_ID",
        "time": 1_796_694_213,
        "srcCountry": "SENTINEL_COUNTRY",
        "service": "SENTINEL_SERVICE",
        "severity": severity,
        "category": 18,
        "classification": "SENTINEL_CLASSIFICATION",
    }


class SiteThreatListSummaryTests(unittest.TestCase):
    def test_empty_and_populated_lists_project_only_redacted_counts(self):
        empty = project_site_threat_list({
            "totalRows": 0, "currentPage": 1, "currentSize": 100, "data": []})
        self.assertEqual(empty["data"]["record_count"], 0)
        self.assertFalse(empty["partial"])

        populated = project_site_threat_list({
            "totalRows": 1, "currentPage": 1, "currentSize": 100, "data": [record()]})
        self.assertEqual(populated["data"]["record_count"], 1)
        self.assertEqual(populated["data"]["severity_counts"]["4"], 1)
        self.assertFalse(populated["partial"])
        for value in ("SENTINEL_ID", "SENTINEL_COUNTRY", "SENTINEL_SERVICE",
                      "SENTINEL_CLASSIFICATION"):
            self.assertNotIn(value, repr(populated))

    def test_requested_page_size_is_not_delivered_row_count(self):
        result = project_site_threat_list({
            "totalRows": 2, "currentPage": 1, "currentSize": 100,
            "data": [record(), record(2)]})
        self.assertEqual(result["data"]["record_count"], 2)
        self.assertEqual(result["data"]["reported_total_count"], 2)
        self.assertEqual(result["data"]["omitted_record_count"], 0)
        self.assertFalse(result["partial"])

    def test_partial_and_malformed_rows_are_reported_redacted(self):
        result = project_site_threat_list({
            "totalRows": 101, "currentPage": 1, "currentSize": 100,
            "data": [record(7), {"service": "SENTINEL_UNKNOWN"}]})
        self.assertEqual(result["data"]["omitted_record_count"], 99)
        self.assertEqual(result["data"]["unknown_severity_count"], 1)
        self.assertEqual(result["data"]["invalid_record_count"], 1)
        self.assertTrue(result["partial"])
        self.assertNotIn("SENTINEL_UNKNOWN", repr(result))

    def test_grid_contract_errors_are_rejected(self):
        for grid in (
            None,
            {"totalRows": 0, "currentPage": 1, "currentSize": 10, "data": []},
            {"totalRows": 0, "currentPage": 2, "currentSize": 100, "data": []},
            {"totalRows": -1, "currentPage": 1, "currentSize": 100, "data": []},
            {"totalRows": 0, "currentPage": 1, "currentSize": 100, "data": [{}]},
        ):
            with self.subTest(grid=type(grid).__name__), self.assertRaises(SiteThreatListError):
                project_site_threat_list(grid)

    def test_client_uses_one_fixed_recent_window_request_and_preserves_upstream_error(self):
        client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "client-id", "client-secret",
            cert_sha256="a" * 64))
        site_ref = "b" * 24
        client._site_ids_by_ref = {site_ref: "site-id"}
        frozen_now = datetime(2026, 12, 11, 12, 0, 0, tzinfo=timezone.utc)
        with patch("app.openapi.datetime") as clock, \
                patch.object(client, "_access_token", return_value="token"), \
                patch.object(client, "_request_json", return_value={
                    "errorCode": 0,
                    "result": {"totalRows": 0, "currentPage": 1,
                               "currentSize": 100, "data": []},
                }) as request:
            clock.now.return_value = frozen_now
            result = client.read_site_ips_threat_list_summary(site_ref)
        self.assertEqual(request.call_count, 1)
        self.assertEqual(request.call_args.args[0], "GET")
        path = request.call_args.args[1]
        parsed = urlsplit(path)
        self.assertEqual(parsed.path,
                         "/openapi/v1/ctrl/sites/site-id/ips/grid/threat-management")
        query = parse_qs(parsed.query)
        self.assertEqual(query["archived"], ["false"])
        self.assertEqual(query["page"], ["1"])
        self.assertEqual(query["pageSize"], ["100"])
        self.assertEqual(int(query["filters.endTime"][0]) -
                         int(query["filters.startTime"][0]), 86400)
        self.assertFalse(result["partial"])

        with patch.object(client, "_access_token", return_value="token"), \
                patch.object(client, "_request_json", side_effect=OpenApiError(
                    "openapi_rejected", upstream_error_code=-1505,
                    upstream_http_status=200)), self.assertRaises(OpenApiError) as error:
            client.read_site_ips_threat_list_summary(site_ref)
        self.assertEqual(error.exception.code, "site_permission_denied")
        self.assertIsNone(error.exception.upstream_error_code)

        for error_code, expected in ((-1505, "site_permission_denied"),
                                     (-1001, "request_invalid"),
                                     (-99999, "controller_rejected")):
            with self.subTest(error_code=error_code), \
                    patch.object(client, "_access_token", return_value="token"), \
                    patch.object(client, "_request_json", return_value={
                        "errorCode": error_code, "msg": "SENTINEL_CONTROLLER_TEXT",
                    }), self.assertRaises(OpenApiError) as error:
                client.read_site_ips_threat_list_summary(site_ref)
            self.assertEqual(error.exception.code, expected)
            self.assertIsNone(error.exception.upstream_error_code)
            self.assertNotIn("SENTINEL_CONTROLLER_TEXT", str(error.exception))

        with patch.object(client, "_access_token", return_value="token"), \
                patch.object(client, "_request_json", side_effect=OpenApiError(
                    "openapi_authentication_failed", upstream_http_status=401)), \
                self.assertRaises(OpenApiError) as error:
            client.read_site_ips_threat_list_summary(site_ref)
        self.assertEqual(error.exception.code, "authentication_failed")
        self.assertIsNone(error.exception.upstream_http_status)

    def test_upstream_request_guard_rejects_modified_and_out_of_window_queries(self):
        client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "client-id", "client-secret",
            cert_sha256="a" * 64))
        now = int(datetime.now(timezone.utc).timestamp())
        start = now - 86400
        base = ("/openapi/v1/ctrl/sites/site-id/ips/grid/threat-management?"
                f"archived=false&page=1&pageSize=100&filters.startTime={start}"
                f"&filters.endTime={now}")
        self.assertTrue(client._site_ips_threat_list_request_valid(base))
        for invalid in (
            base + "&searchKey=x",
            base.replace("archived=false", "archived=true"),
            base.replace("page=1", "page=2"),
            base.replace("pageSize=100", "pageSize=1000"),
            base.replace(f"filters.startTime={start}", f"filters.startTime={start - 1}"),
            base.replace("filters.endTime=", "filters.endTime=1790000000&filters.endTime="),
        ):
            with self.subTest(invalid=invalid[-30:]):
                self.assertFalse(client._site_ips_threat_list_request_valid(invalid))


if __name__ == "__main__":
    unittest.main()
