import json
import unittest
from pathlib import Path
from unittest.mock import patch

from app.operation_registry import REGISTRY, RegistryError
from app.openapi import OpenApiConfig, OpenApiError, OmadaOpenApiClient
from app.site_application_control_application_catalog import (
    MISSING_APPLICATION_CATALOG_RESULT,
    SiteApplicationControlApplicationCatalogError,
    project_site_application_control_application_catalog,
    project_site_application_control_application_catalog_pages,
)


class SiteApplicationControlApplicationCatalogTests(unittest.TestCase):
    def client(self, page_size=100, max_pages=10):
        return OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "id", "secret",
            cert_sha256="a" * 64, page_size=page_size, max_pages=max_pages))

    def test_empty_missing_total_and_missing_result_are_json_serializable(self):
        empty = project_site_application_control_application_catalog({
            "totalRows": 0, "currentPage": 0, "currentSize": 0, "data": []})
        self.assertEqual(empty["page_state"], "empty")
        self.assertFalse(empty["partial"])
        missing_total = project_site_application_control_application_catalog({
            "currentPage": 1, "currentSize": 0, "data": []})
        self.assertEqual(missing_total["source_state"], "empty_total_unknown")
        self.assertIsNone(missing_total["reported_total_row_count"])
        self.assertTrue(missing_total["partial"])
        missing_rows_total = project_site_application_control_application_catalog({
            "currentPage": 1, "currentSize": 1,
            "data": [{"applicationId": 4, "applicationName": "private-name"}]})
        self.assertEqual(missing_rows_total["returned_row_count"], 1)
        self.assertIsNone(missing_rows_total["reported_total_row_count"])
        missing_result = project_site_application_control_application_catalog(
            MISSING_APPLICATION_CATALOG_RESULT)
        for projected in (empty, missing_total, missing_rows_total, missing_result):
            json.dumps(projected, allow_nan=False)
        self.assertEqual(missing_result["source_state"], "result_missing")

    def test_id_schema_coverage_only_does_not_return_ids_or_labels(self):
        projected = project_site_application_control_application_catalog({
            "totalRows": 5, "currentPage": 1, "currentSize": 5,
            "data": [
                {"applicationId": 0, "applicationName": "secret label"},
                {"applicationId": (1 << 31) - 1, "description": "secret description"},
                {"applicationId": 8}, {"applicationId": 8},
                {"applicationId": True, "family": "secret family"},
            ]})
        self.assertEqual(projected["application_id_coverage"], {
            "present": 5, "type_valid": 4, "missing": 0, "invalid": 1})
        self.assertEqual(projected["unique_application_id_count"], 3)
        self.assertEqual(projected["duplicate_application_id_count"], 1)
        self.assertTrue(projected["partial"])
        self.assertFalse(projected["application_identifiers_and_labels_returned"])
        for secret in ("secret label", "secret description", "secret family", '"applicationId": 8'):
            self.assertNotIn(secret, repr(projected))

    def test_page_coverage_missing_invalid_and_overflow_metadata(self):
        partial = project_site_application_control_application_catalog({
            "totalRows": 140, "currentPage": 1, "currentSize": 100,
            "data": [{"applicationId": n} for n in range(100)]})
        self.assertEqual(partial["page_state"], "first_page_partial")
        self.assertEqual(partial["reported_remaining_row_count"], 40)
        self.assertTrue(partial["partial"])
        for value in (True, -1, 1 << 63):
            with self.subTest(total=value), self.assertRaises(
                    SiteApplicationControlApplicationCatalogError):
                project_site_application_control_application_catalog({
                    "totalRows": value, "currentPage": 1, "currentSize": 0, "data": []})
        with self.assertRaises(SiteApplicationControlApplicationCatalogError):
            project_site_application_control_application_catalog({
                "totalRows": 101, "currentPage": 1, "currentSize": 101,
                "data": [{"applicationId": n} for n in range(101)]})
        with self.assertRaises(SiteApplicationControlApplicationCatalogError):
            project_site_application_control_application_catalog({
                "totalRows": 1, "currentPage": 2, "currentSize": 1,
                "data": [{"applicationId": 1}]})

    def test_paged_projection_reports_complete_fetched_coverage_without_ids(self):
        pages = [
            {"totalRows": 3, "currentPage": 1, "currentSize": 2,
             "data": [{"applicationId": 1}, {"applicationId": 2}]},
            {"totalRows": 3, "currentPage": 2, "currentSize": 1,
             "data": [{"applicationId": 3}]},
        ]
        projected = project_site_application_control_application_catalog_pages(
            pages, page_size=2, page_limit=2)
        self.assertEqual(projected["page_state"], "complete")
        self.assertEqual(projected["page_count"], 2)
        self.assertEqual(projected["returned_row_count"], 3)
        self.assertEqual(projected["reported_remaining_row_count"], 0)
        self.assertTrue(projected["fetched_rows_cover_reported_total"])
        self.assertFalse(projected["first_page_covers_reported_total"])
        self.assertFalse(projected["partial"])
        self.assertNotIn('"applicationId"', repr(projected))

    def test_page_projection_preserves_partial_when_configured_cap_is_reached(self):
        pages = [
            {"totalRows": 2788, "currentPage": number, "currentSize": 100,
             "data": [{"applicationId": number * 100 + offset} for offset in range(100)]}
            for number in (1, 2)
        ]
        projected = project_site_application_control_application_catalog_pages(
            pages, page_size=100, page_limit=2)
        self.assertEqual(projected["page_state"], "bounded_partial")
        self.assertEqual(projected["page_count"], 2)
        self.assertEqual(projected["returned_row_count"], 200)
        self.assertEqual(projected["reported_remaining_row_count"], 2588)
        self.assertTrue(projected["partial"])
        self.assertFalse(projected["fetched_rows_cover_reported_total"])

    def test_paged_projection_counts_missing_and_unknown_grid_fields(self):
        pages = [
            {"totalRows": 3, "currentPage": 1, "currentSize": 2,
             "data": [{"applicationId": 1}, {"applicationId": 2}]},
            {"private-extra": "private-value",
             "data": [{"applicationId": 3}]},
        ]
        projected = project_site_application_control_application_catalog_pages(
            pages, page_size=2, page_limit=2)
        self.assertTrue(projected["fetched_rows_cover_reported_total"])
        self.assertTrue(projected["partial"])
        self.assertEqual(projected["pagination_field_coverage"]["currentPage"], {
            "present": 1, "type_valid": 1, "missing": 1, "invalid": 0,
        })
        self.assertEqual(projected["pagination_field_coverage"]["currentSize"]["missing"], 1)
        self.assertEqual(projected["pagination_field_coverage"]["totalRows"]["missing"], 1)
        self.assertEqual(projected["unknown_field_count"], 1)
        self.assertNotIn("private-", repr(projected))

    def test_single_page_projection_preserves_first_page_states(self):
        projected = project_site_application_control_application_catalog_pages([
            {"totalRows": 3, "currentPage": 1, "currentSize": 1,
             "data": [{"applicationId": 1}]},
        ], page_limit=1)
        self.assertEqual(projected["page_state"], "first_page_partial")
        self.assertEqual(projected["source_state"], "first_page")
        self.assertFalse(projected["fetched_rows_cover_reported_total"])
        self.assertTrue(projected["partial"])

    def test_catalog_reader_fetches_only_needed_bounded_pages(self):
        client = self.client(max_pages=3)
        site_ref = "a" * 24
        client._site_ids_by_ref = {site_ref: "site-safe"}
        responses = [
            {"errorCode": 0, "result": {"totalRows": 150, "currentPage": 1,
             "currentSize": 100, "data": [{"applicationId": n} for n in range(100)]}},
            {"errorCode": 0, "result": {"totalRows": 150, "currentPage": 2,
             "currentSize": 50, "data": [{"applicationId": n} for n in range(100, 150)]}},
        ]
        with patch.object(client, "_access_token", return_value="test-token") as token, \
                patch.object(client, "_request_json", side_effect=responses) as request:
            result = client.read_site_application_control_application_catalog(site_ref)
        self.assertEqual(request.call_args_list, [
            unittest.mock.call(
                "GET", "/openapi/v1/ctrl/sites/site-safe/applicationControl/applications?page=1&pageSize=100",
                token="test-token"),
            unittest.mock.call(
                "GET", "/openapi/v1/ctrl/sites/site-safe/applicationControl/applications?page=2&pageSize=100",
                token="test-token"),
        ])
        token.assert_called_once_with()
        self.assertEqual(result["page_count"], 2)
        self.assertEqual(result["page_state"], "complete")
        self.assertFalse(result["partial"])
        self.assertNotIn('"applicationId"', repr(result))

    def test_page_limit_returns_partial_and_total_changes_are_rejected(self):
        client = self.client(max_pages=2)
        site_ref = "b" * 24
        client._site_ids_by_ref = {site_ref: "site-safe"}
        responses = [
            {"errorCode": 0, "result": {"totalRows": 2788, "currentPage": number,
             "currentSize": 100, "data": [{"applicationId": number * 100 + offset}
                                          for offset in range(100)]}}
            for number in (1, 2)
        ]
        with patch.object(client, "_access_token", return_value="test-token"), \
                patch.object(client, "_request_json", side_effect=responses) as request:
            result = client.read_site_application_control_application_catalog(site_ref)
        self.assertEqual(request.call_count, 2)
        self.assertEqual(result["page_state"], "bounded_partial")
        self.assertEqual(result["reported_remaining_row_count"], 2588)
        self.assertTrue(result["partial"])

        client = self.client(max_pages=2)
        client._site_ids_by_ref = {site_ref: "site-safe"}
        inconsistent = [responses[0], {"errorCode": 0, "result": {
            "totalRows": 2787, "currentPage": 2, "currentSize": 100,
            "data": [{"applicationId": n} for n in range(100, 200)]}}]
        with patch.object(client, "_access_token", return_value="test-token"), \
                patch.object(client, "_request_json", side_effect=inconsistent) as request:
            with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                client.read_site_application_control_application_catalog(site_ref)
        self.assertEqual(request.call_count, 2)

    def test_exact_fixed_first_page_site_bound_get_and_no_selector_values(self):
        client = self.client(page_size=200)
        site_ref = "a" * 24
        client._site_ids_by_ref = {site_ref: "site-safe"}
        response = {"errorCode": 0, "result": {"totalRows": 1, "currentPage": 1,
                    "currentSize": 1, "data": [{"applicationId": 24,
                    "applicationName": "private-label"}]}}
        with patch.object(client, "_access_token", return_value="test-token"), \
                patch.object(client, "_request_json", return_value=response) as request:
            result = client.read_site_application_control_application_catalog(site_ref)
        request.assert_called_once_with(
            "GET", "/openapi/v1/ctrl/sites/site-safe/applicationControl/applications?page=1&pageSize=100",
            token="test-token")
        self.assertEqual(result["application_id_coverage"]["type_valid"], 1)
        self.assertNotIn("private-label", repr(result))
        self.assertNotIn('"applicationId": 24', repr(result))

    def test_site_validation_error_code_and_fixed_path_allowlist(self):
        client = self.client()
        with patch.object(client, "_request_json") as request:
            with self.assertRaisesRegex(OpenApiError, "site_ref_unknown"):
                client.read_site_application_control_application_catalog("a" * 24)
            request.assert_not_called()
        site_ref = "b" * 24
        client._site_ids_by_ref = {site_ref: "site-safe"}
        for error in ("openapi_error_-35113", "openapi_error_generic"):
            with patch.object(client, "_access_token", return_value="test-token"), \
                    patch.object(client, "_request_json", side_effect=OpenApiError(error)) as request:
                with self.assertRaisesRegex(OpenApiError, error):
                    client.read_site_application_control_application_catalog(site_ref)
                request.assert_called_once()
        valid = "/openapi/v1/ctrl/sites/site-safe/applicationControl/applications?page=1&pageSize=100"
        self.assertTrue(client._site_application_control_applications_request_valid(valid))
        self.assertTrue(client._site_application_control_applications_request_valid(
            valid.replace("page=1", "page=2")))
        high_budget = self.client(max_pages=20)
        self.assertTrue(high_budget._site_application_control_applications_request_valid(
            valid.replace("page=1", "page=20")))
        self.assertFalse(high_budget._site_application_control_applications_request_valid(
            valid.replace("page=1", "page=21")))
        for rejected in (valid + "&searchKey=x", valid + "&filtersFamilyId=1",
                         valid.replace("page=1", "page=21"), valid.replace("pageSize=100", "pageSize=101"),
                         valid.replace("/ctrl/", "/other/")):
            self.assertFalse(client._site_application_control_applications_request_valid(rejected))
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                client._request_json("GET", rejected)

    def test_registry_is_one_fixed_get(self):
        op = REGISTRY.get("site_application_control_application_catalog")
        self.assertEqual(op.public_template,
                         "/v1/sites/{site_ref}/application-control/application-catalog")
        self.assertEqual(op.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/applicationControl/applications")
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{'a' * 24}/application-control/application-catalog")
        self.assertEqual(route.operation_id, "site_application_control_application_catalog")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})
        for method, path in (
                ("POST", f"/v1/sites/{'a' * 24}/application-control/application-catalog"),
                ("GET", f"/v1/sites/{'a' * 24}/application-control/application-catalog/extra")):
            with self.assertRaises(RegistryError):
                REGISTRY.match(method, path)

    def test_contract_matrix_describes_bounded_followup_pages(self):
        matrix_path = Path(__file__).resolve().parents[1] / "docs/CONTRACT_MATRIX.json"
        matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
        self.assertEqual(len(matrix["sources"]), 3)
        for source in matrix["sources"]:
            review = source["operations"][
                "site_application_control_application_catalog"]["contract_review"]
            self.assertEqual(review["operation_id"], "getApplications")
            self.assertIn("configured max_pages", review["query"]["page"])
            self.assertIn("bounded_partial", review["connector_projection"])
            self.assertIn("no IDs", review["connector_projection"])


if __name__ == "__main__":
    unittest.main()
