import unittest
from unittest.mock import Mock, patch

from app.openapi import OmadaOpenApiClient, OpenApiConfig, OpenApiError
from app.site_usb_wan_location_isp_coverage import (
    MAX_ISP_ROWS, UsbWanLocationIspError, project_usb_wan_location_isp,
)


class UsbWanLocationIspCoverageTests(unittest.TestCase):
    def test_empty_and_unavailable_catalogs_are_distinct(self):
        complete = project_usb_wan_location_isp({"locationAndIsp": []})
        self.assertFalse(complete["partial"])
        self.assertEqual(complete["data"]["location_count"], 0)
        for result, state in (({}, "missing"), ({"locationAndIsp": None}, "null"),
                              ({"locationAndIsp": {}}, "invalid")):
            with self.subTest(state=state):
                summary = project_usb_wan_location_isp(result)
                self.assertEqual(summary["data"]["catalog_state"], state)
                self.assertIsNone(summary["data"]["location_count"])
                self.assertTrue(summary["partial"])
        with self.assertRaises(UsbWanLocationIspError):
            project_usb_wan_location_isp([])

    def test_malformed_choices_and_truncation_are_partial(self):
        marker = "PRIVATE_USB_WAN_CATALOG_VALUE"
        summary = project_usb_wan_location_isp({"locationAndIsp": [
            {"index": True, "name": marker, "ispInfo": [
                {"index": 2**31, "name": marker, "unknown": marker}]},
            {"index": 1, "name": marker, "ispInfo": marker},
        ]})
        self.assertTrue(summary["partial"])
        self.assertEqual(summary["data"]["invalid_location_count"], 1)
        self.assertEqual(summary["data"]["invalid_isp_list_count"], 1)
        self.assertEqual(summary["data"]["invalid_isp_count"], 1)
        self.assertEqual(summary["data"]["unknown_field_count"], 1)
        self.assertNotIn(marker, repr(summary))

        choice = {"index": 12345, "name": marker}
        bounded = project_usb_wan_location_isp({
            "locationAndIsp": [choice | {"ispInfo": [choice] * (MAX_ISP_ROWS + 1)}]})
        self.assertTrue(bounded["partial"])
        self.assertTrue(bounded["data"]["truncated"])
        self.assertEqual(bounded["data"]["examined_isp_count"], MAX_ISP_ROWS)
        self.assertNotIn(marker, repr(bounded))
        self.assertNotIn("12345", repr(bounded))

    def test_oc200_isp_list_alias_is_projected_without_source_values(self):
        marker = "PRIVATE_OC200_ISP_VALUE"
        location = {"index": 927417, "name": marker, "ispInLocation": [
            {"index": 276531, "name": marker},
        ]}
        summary = project_usb_wan_location_isp({"locationAndIsp": [location]})
        self.assertFalse(summary["partial"])
        self.assertEqual(summary["data"]["examined_isp_count"], 1)
        self.assertEqual(summary["data"]["unknown_field_count"], 0)
        self.assertNotIn(marker, repr(summary))
        self.assertNotIn("276531", repr(summary))

        ambiguous = project_usb_wan_location_isp({
            "locationAndIsp": [location | {"ispInfo": []}],
        })
        self.assertTrue(ambiguous["partial"])
        self.assertEqual(ambiguous["data"]["invalid_isp_list_count"], 1)
        self.assertEqual(ambiguous["data"]["examined_isp_count"], 0)

    def test_site_usb_wan_location_isp_coverage_fixed_transport(self):
        client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "client-id", "client-secret",
            cert_sha256="a" * 64))
        site_ref = "b" * 24
        client._site_ids_by_ref = {site_ref: "site-id"}
        path = "/openapi/v1/ctrl/sites/site-id/internet/location-isp"
        self.assertTrue(client._site_usb_wan_location_isp_request_valid(path))
        for bad in (path + "?search=1", path + "/", path.replace("/ctrl/", "/wrong/")):
            self.assertFalse(client._site_usb_wan_location_isp_request_valid(bad))
        connection = Mock(_omada_tls_verified=True)
        response = connection.getresponse.return_value
        response.read.return_value = (
            b'{"errorCode":0,"result":{"locationAndIsp":[{"index":1,"name":"choice"}]}}'
        )
        response.status = 200
        response.getheader.return_value = "application/json"
        with patch.object(client, "_access_token", return_value="token"), patch.object(
            client, "_connection", return_value=connection
        ):
            result = client.read_site_usb_wan_location_isp_coverage(site_ref)
            with self.assertRaisesRegex(OpenApiError, "site_ref_unknown"):
                client.read_site_usb_wan_location_isp_coverage("c" * 24)
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                client._request_json("GET", path + "?search=1", token="token")
        connection.request.assert_called_once_with(
            "GET", path, body=None,
            headers={"Accept": "application/json", "Connection": "close",
                     "Authorization": "AccessToken=token"},
        )
        self.assertEqual(result["data"]["location_count"], 1)
        self.assertFalse(result["partial"])
