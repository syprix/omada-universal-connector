from __future__ import annotations

import json
import unittest

from app.site_ospf_gateway_membership import project_ospf_gateway_membership


class SiteOspfGatewayMembershipProjectionTests(unittest.TestCase):
    gateway_mac = "02:00:00:00:00:01"

    def test_empty_and_valid_membership_results(self) -> None:
        self.assertEqual(project_ospf_gateway_membership([], self.gateway_mac), {
            "membership_state": "not_member", "list_state": "valid",
            "target_row_count": 0, "partial": False})
        self.assertEqual(project_ospf_gateway_membership([
            {"mac": "02:00:00:00:00:02", "deviceName": "private-device"},
            {"mac": "02-00-00-00-00-01", "supportDeadInterval": True},
        ], self.gateway_mac), {
            "membership_state": "member", "list_state": "valid",
            "target_row_count": 2, "partial": False})

    def test_nonmatch_is_only_reported_for_a_complete_valid_list(self) -> None:
        self.assertEqual(project_ospf_gateway_membership([
            {"mac": "02:00:00:00:00:02"}], self.gateway_mac)["membership_state"], "not_member")
        for result in (None, {}, "bad", [None], [{}], [{"mac": "invalid"}],
                       [{"mac": self.gateway_mac}, {"mac": self.gateway_mac}]):
            with self.subTest(result=type(result).__name__):
                self.assertEqual(project_ospf_gateway_membership(result, self.gateway_mac)[
                    "membership_state"], "unknown")

    def test_over_limit_and_bad_binding_are_unknown(self) -> None:
        self.assertEqual(project_ospf_gateway_membership(
            [{}] * 1_001, self.gateway_mac)["list_state"], "over_limit")
        self.assertEqual(project_ospf_gateway_membership([], "bad")["list_state"],
                         "invalid_binding")

    def test_no_source_values_or_identifiers_are_returned(self) -> None:
        result = project_ospf_gateway_membership([
            {"mac": self.gateway_mac, "deviceName": "private-device"}], self.gateway_mac)
        encoded = json.dumps(result)
        self.assertNotIn(self.gateway_mac, encoded)
        self.assertNotIn("private-device", encoded)
        self.assertEqual(set(result), {"membership_state", "list_state", "target_row_count", "partial"})


if __name__ == "__main__":
    unittest.main()
