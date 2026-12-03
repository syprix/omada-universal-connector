import unittest
from unittest.mock import patch

from app.openapi import OmadaOpenApiClient, OpenApiConfig, OpenApiError
from app.site_ips_signature_coverage import (
    SiteIpsSignatureCoverageError,
    accumulate_signature_rows,
    empty_field_coverage,
    project_signature_inventory,
)


FIELDS = {
    "category": 1,
    "classification": "SENTINEL_CLASSIFICATION",
    "direction": 2,
    "id": "SENTINEL_SIGNATURE_ID",
    "service": "SENTINEL_SERVICE",
    "sid": 9000000000,
    "signature": "SENTINEL_PATTERN_CONTENT",
    "trafficSource": "SENTINEL_SOURCE",
    "trafficType": 3,
    "type": 4,
}


class OpaqueString(str):
    def __repr__(self):
        raise AssertionError("signature text must not be represented")


def page(page_number, rows, total):
    return {"errorCode": 0, "result": {
        "currentPage": page_number, "currentSize": len(rows),
        "totalRows": total, "data": rows,
    }}


class SiteIpsSignatureCoverageTests(unittest.TestCase):
    def setUp(self):
        self.client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "client-id", "client-secret",
            cert_sha256="a" * 64))
        self.site_ref = "b" * 24
        self.client._site_ids_by_ref = {self.site_ref: "site-id"}

    def test_two_pages_project_only_counts_types_and_query_is_fixed(self):
        first = [dict(FIELDS) for _ in range(100)]
        first[0]["signature"] = OpaqueString(FIELDS["signature"])
        second = [dict(FIELDS) for _ in range(2)]
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json",
                             side_effect=[page(1, first, 102), page(2, second, 102)]) as request:
            result = self.client.read_site_ips_signature_coverage(self.site_ref)

        self.assertEqual(request.call_args_list[0].args, (
            "GET", "/openapi/v1/ctrl/sites/site-id/network-security/ips/signature?page=1&pageSize=100"))
        self.assertEqual(request.call_args_list[1].args, (
            "GET", "/openapi/v1/ctrl/sites/site-id/network-security/ips/signature?page=2&pageSize=100"))
        self.assertEqual(result["resource"], "site_ips_signature_coverage")
        self.assertEqual(result["data"]["record_count"], 102)
        self.assertEqual(result["data"]["page_count"], 2)
        self.assertEqual(result["data"]["field_coverage"]["signature"]["type_valid"], 102)
        self.assertNotIn("site_ref", result)
        self.assertFalse(result["partial"])
        for marker in ("SENTINEL_CLASSIFICATION", "SENTINEL_SIGNATURE_ID",
                       "SENTINEL_SERVICE", "SENTINEL_PATTERN_CONTENT", "SENTINEL_SOURCE"):
            self.assertNotIn(marker, repr(result))

    def test_page_cap_reports_partial_without_reading_an_eleventh_page(self):
        rows = [dict(FIELDS) for _ in range(100)]
        responses = [page(n, rows, 1100) for n in range(1, 11)]
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=responses) as request:
            result = self.client.read_site_ips_signature_coverage(self.site_ref)
        self.assertEqual(request.call_count, 10)
        self.assertEqual(result["data"]["record_count"], 1000)
        self.assertTrue(result["partial"])

    def test_requested_page_size_is_accepted_for_empty_or_short_pages(self):
        for rows, total, partial in (([], 0, False), ([], 3, True),
                                     ([dict(FIELDS)], 1, False), ([dict(FIELDS)], 3, True)):
            payload = page(1, rows, total)
            payload["result"]["currentSize"] = 100
            with self.subTest(rows=len(rows), total=total), \
                    patch.object(self.client, "_access_token", return_value="token"), \
                    patch.object(self.client, "_request_json", return_value=payload) as request:
                result = self.client.read_site_ips_signature_coverage(self.site_ref)
            request.assert_called_once()
            self.assertEqual(result["data"]["record_count"], len(rows))
            self.assertEqual(result["data"]["reported_total_count"], total)
            self.assertEqual(result["partial"], partial)

    def test_malformed_envelopes_and_pages_are_rejected(self):
        malformed = [
            {"errorCode": 0, "result": []},
            page(2, [], 0),
            page(1, [{"signature": "value"}] * 101, 101),
        ]
        inconsistent_size = page(1, [], 0)
        inconsistent_size["result"]["currentSize"] = 50
        malformed.append(inconsistent_size)
        for payload in malformed:
            with self.subTest(payload_type=type(payload.get("result")).__name__), \
                    patch.object(self.client, "_access_token", return_value="token"), \
                    patch.object(self.client, "_request_json", return_value=payload), \
                    self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                self.client.read_site_ips_signature_coverage(self.site_ref)

    def test_path_allowlist_requires_exact_pagination_and_controller_binding(self):
        base = "/openapi/v1/ctrl/sites/site-id/network-security/ips/signature"
        good = base + "?page=1&pageSize=100"
        self.assertTrue(self.client._site_ips_signature_request_valid(good))
        for path in (base, base + "?page=0&pageSize=100",
                     base + "?page=1&pageSize=101",
                     base + "?page=1&pageSize=100&extra=x",
                     base + "?page=01&pageSize=100",
                     base.replace("/ctrl/", "/other/") + "?page=1&pageSize=100"):
            with self.subTest(path=path):
                self.assertFalse(self.client._site_ips_signature_request_valid(path))

    def test_projection_distinguishes_missing_null_invalid_and_unknown_without_values(self):
        coverage = empty_field_coverage()
        counts = accumulate_signature_rows([
            {"signature": "SENTINEL_SECRET"},
            {"signature": None, "unexpected": "SENTINEL_OTHER"},
            {"signature": 7},
        ], coverage)
        projected = project_signature_inventory(
            coverage=coverage, record_count=counts["record_count"],
            invalid_record_count=counts["invalid_record_count"],
            unknown_field_count=counts["unknown_field_count"], page_count=1,
            reported_total_count=3, truncated=False)
        self.assertEqual(projected["data"]["field_coverage"]["signature"], {
            "present": 3, "type_valid": 1, "missing": 0, "null": 1, "invalid": 1,
        })
        self.assertEqual(projected["data"]["missing_field_count"], 27)
        self.assertEqual(projected["data"]["unknown_field_count"], 1)
        self.assertTrue(projected["partial"])
        self.assertNotIn("SENTINEL_SECRET", repr(projected))
        self.assertNotIn("SENTINEL_OTHER", repr(projected))
        with self.assertRaises(SiteIpsSignatureCoverageError):
            accumulate_signature_rows([{}] * 101, empty_field_coverage())


if __name__ == "__main__":
    unittest.main()
