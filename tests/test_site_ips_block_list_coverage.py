import unittest
from unittest.mock import patch

from app.openapi import OmadaOpenApiClient, OpenApiConfig, OpenApiError
from app.site_ips_block_list_coverage import project_block_list, SiteIpsBlockListCoverageError


class SiteIpsBlockListCoverageTests(unittest.TestCase):
    def setUp(self):
        self.client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "client-id", "client-secret",
            cert_sha256="a" * 64))
        self.site_ref = "b" * 24
        self.client._site_ids_by_ref = {self.site_ref: "site-id"}

    def test_projection_is_counts_only_and_marks_one_page_truncation(self):
        marker = "PRIVATE_IP_AND_NAME_SENTINEL"
        projected = project_block_list({
            "totalRows": 3, "currentPage": 1, "currentSize": 100,
            "data": [{"id": marker, "name": marker, "sourceIp": marker,
                      "destination": marker, "sourceLocation": marker},
                     {"id": marker}],
        })
        self.assertEqual(projected["data"]["record_count"], 2)
        self.assertTrue(projected["partial"])
        self.assertEqual(projected["data"]["field_coverage"]["id"]["type_valid"], 2)
        self.assertNotIn(marker, repr(projected))

    def test_empty_short_and_complete_pages(self):
        for rows, total, partial in (([], 0, False), ([], 2, True), ([{"name": "x"}], 1, False)):
            result = project_block_list({"totalRows": total, "currentPage": 1,
                                         "currentSize": 100, "data": rows})
            self.assertEqual(result["partial"], partial)

    def test_bad_metadata_or_row_field_shape_is_rejected_or_partial(self):
        for result in ({"totalRows": True, "currentPage": 1, "currentSize": 0, "data": []},
                       {"totalRows": 0, "currentPage": 2, "currentSize": 100, "data": []},
                       {"totalRows": 101, "currentPage": 1, "currentSize": 100,
                        "data": [{}] * 101}):
            with self.assertRaises(SiteIpsBlockListCoverageError):
                project_block_list(result)
        bad_field = project_block_list({"totalRows": 1, "currentPage": 1,
                                        "currentSize": 1, "data": [{"id": None}]})
        self.assertTrue(bad_field["partial"])

    def test_exact_upstream_path_and_query_allowlist(self):
        good = "/openapi/v1/ctrl/sites/site-id/network-security/ips/grid/block-list?page=1&pageSize=100"
        self.assertTrue(self.client._site_ips_block_list_request_valid(good))
        for bad in (good + "&searchKey=x", good.replace("page=1", "page=2"),
                    good.replace("&pageSize=100", "&pageSize=100&page=1"),
                    good.replace("page=1&pageSize=100", "pageSize=100&page=1"),
                    good.replace("/block-list?", "/block-list/extra?")):
            self.assertFalse(self.client._site_ips_block_list_request_valid(bad), bad)

    def test_normal_reader_uses_one_fixed_get_and_returns_no_values(self):
        marker = "PRIVATE_SOURCE_VALUE"
        payload = {"errorCode": 0, "result": {"totalRows": 2, "currentPage": 1,
                   "currentSize": 100, "data": [{"sourceIp": marker, "name": marker}]}}
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value=payload) as request:
            result = self.client.read_site_ips_block_list_coverage(self.site_ref)
        request.assert_called_once_with("GET",
            "/openapi/v1/ctrl/sites/site-id/network-security/ips/grid/block-list?page=1&pageSize=100",
            token="token")
        self.assertNotIn(marker, repr(result))
        self.assertTrue(result["partial"])

    def test_invalid_envelope_is_generic_and_redacted(self):
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"errorCode": 7, "msg": "secret"}):
            with self.assertRaises(OpenApiError) as caught:
                self.client.read_site_ips_block_list_coverage(self.site_ref)
        self.assertEqual(caught.exception.code, "openapi_response_invalid")
        self.assertNotIn("secret", str(caught.exception))
