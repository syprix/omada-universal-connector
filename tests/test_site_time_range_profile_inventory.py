import unittest
from unittest.mock import Mock, patch

from app.openapi import OmadaOpenApiClient, OpenApiConfig, OpenApiError
from app.site_time_range_profile_inventory import (
    MAX_PROFILES, TimeRangeProfileInventoryError, project_time_range_profile_inventory,
)


class TimeRangeProfileInventoryTests(unittest.TestCase):
    def test_optional_fields_and_profile_details(self):
        marker = "PRIVATE_TIME_RANGE_ENTRY"
        summary = project_time_range_profile_inventory([
            {"profileId": marker, "name": marker, "dayMode": 3,
             "customDayMode": {"day": marker}, "timeList": [{"startTime": marker}]},
            {"dayMode": 1},
        ])
        self.assertNotIn(marker, repr(summary))
        self.assertFalse(summary["partial"])
        self.assertEqual(summary["data"]["profile_count"], 2)
        self.assertEqual(summary["data"]["day_mode_counts"]["custom"], 1)
        self.assertEqual(summary["data"]["day_mode_counts"]["weekday"], 1)
        self.assertEqual(summary["data"]["time_slot_count"], 1)
        self.assertEqual(summary["data"]["field_coverage"]["name"]["missing"], 1)
        self.assertFalse(project_time_range_profile_inventory([])["partial"])

    def test_invalid_profiles_fields_and_bounds(self):
        with self.assertRaises(TimeRangeProfileInventoryError):
            project_time_range_profile_inventory({})
        result = project_time_range_profile_inventory(
            [None, {"dayMode": True, "timeList": None, "unknown": "PRIVATE"},
             {"customDayMode": []}, *([{}] * MAX_PROFILES)])
        self.assertTrue(result["partial"])
        data = result["data"]
        self.assertTrue(data["truncated"])
        self.assertEqual(data["examined_profile_count"], MAX_PROFILES)
        self.assertEqual(data["invalid_profile_count"], 1)
        self.assertEqual(data["unknown_field_count"], 1)
        self.assertEqual(data["field_coverage"]["dayMode"]["invalid"], 1)
        self.assertEqual(data["field_coverage"]["timeList"]["null"], 1)
        self.assertNotIn("PRIVATE", repr(result))

    def test_site_time_range_profile_inventory_fixed_transport(self):
        client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "client-id", "client-secret",
            cert_sha256="a" * 64))
        site_ref = "b" * 24
        client._site_ids_by_ref = {site_ref: "site-id"}
        path = "/openapi/v1/ctrl/sites/site-id/time-range-profiles"
        connection = Mock(_omada_tls_verified=True)
        response = connection.getresponse.return_value
        response.read.return_value = b'{"errorCode":0,"result":[{"dayMode":2}]}'
        response.status = 200
        response.getheader.return_value = "application/json"
        with patch.object(client, "_access_token", return_value="token"), patch.object(
            client, "_connection", return_value=connection
        ):
            result = client.read_site_time_range_profile_inventory(site_ref)
            with self.assertRaisesRegex(OpenApiError, "site_ref_unknown"):
                client.read_site_time_range_profile_inventory("c" * 24)
            for wrong_path in (path + "?page=1", path.replace("/ctrl/", "/wrong/")):
                with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                    client._request_json("GET", wrong_path, token="token")
        connection.request.assert_called_once_with(
            "GET", path, body=None,
            headers={"Accept": "application/json", "Connection": "close",
                     "Authorization": "AccessToken=token"},
        )
        self.assertEqual(result["data"]["day_mode_counts"]["weekend"], 1)
