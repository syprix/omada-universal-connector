from __future__ import annotations

import json
import hashlib
import importlib.util
import os
import sys
import tempfile
import unittest
from dataclasses import replace
from unittest.mock import patch

from app.openapi import OmadaOpenApiClient, OpenApiConfig, OpenApiError


class FakeResponse:
    def __init__(self, payload: object, status: int = 200,
                 content_type: str = "application/json") -> None:
        self.body = json.dumps(payload).encode()
        self.status = status
        self.content_type = content_type

    def read(self, _limit: int = -1) -> bytes:
        return self.body

    def getheader(self, _name: str, default: str = "") -> str:
        return self.content_type or default


class FakeConnection:
    def __init__(self, response: FakeResponse) -> None:
        self.response = response
        self.calls: list[tuple[str, str, bytes | None, dict[str, str]]] = []
        self.closed = False

    def request(self, method: str, path: str, body: bytes | None = None,
                headers: dict[str, str] | None = None) -> None:
        self.calls.append((method, path, body, headers or {}))

    def getresponse(self) -> FakeResponse:
        return self.response

    def close(self) -> None:
        self.closed = True


class OpenApiClientTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.client_id = self._secret("client-id", "client-id-value")
        self.client_secret = self._secret("client-secret", "client-secret-value")
        self.config = OpenApiConfig(
            "https://controller.example", "controller_1", self.client_id,
            self.client_secret, cert_sha256="a" * 64, page_size=2,
            max_pages=3,
        )
        self.client = OmadaOpenApiClient(self.config)
        self.connections: list[FakeConnection] = []

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_bridge_device_summary_reads_both_bounded_grids(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=[
                    {"result": {"totalRows": 1, "currentPage": 1, "currentSize": 1,
                                "data": [{"mac": "00:11:22:33:44:55", "name": "secret",
                                          "type": "bridge", "status": 2, "detailStatus": 1}],
                                "stackData": [{"stackId": "secret-stack", "stackStatus": 2}]}},
                    {"result": {"totalRows": 1, "currentPage": 1, "currentSize": 1,
                                "data": [{"mac": "00:11:22:33:44:66", "type": "bridge",
                                          "status": 0, "detailStatus": 1}]}}
                ]) as request:
            result = self.client.read_site_bridge_device_summary(site_ref)
        self.assertEqual(result["adopted"]["by_source_status_code"], {"2": 1})
        self.assertEqual(result["pending"]["by_source_status_code"], {"0": 1})
        for secret in ("00:11:22:33:44:55", "00:11:22:33:44:66", "secret-stack"):
            self.assertNotIn(secret, json.dumps(result))
        self.assertIn("bridge-devices/adopted?page=1&pageSize=2", request.call_args_list[0].args[1])
        self.assertIn("bridge-devices/pending?page=1&pageSize=2", request.call_args_list[1].args[1])

    def test_topology_snapshot_summary_uses_documented_v2_site_path(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={
                    "errorCode": 0,
                    "result": {"topologyNodes": [{"mac": "private"}],
                               "topologyEdges": [{"upLinkMac": "private",
                                                  "downLinkMac": "missing",
                                                  "blocked": True}]},
                }) as request:
            result = self.client.read_site_topology_snapshot_summary(site_ref)
        self.assertEqual(result["node_count"], 1)
        self.assertEqual(result["edge_count"], 1)
        self.assertEqual(result["blocked_edge_count"], 1)
        self.assertEqual(result["missing_endpoint_reference_count"], 1)
        self.assertNotIn("private", json.dumps(result))
        self.assertEqual(request.call_args.args[1],
                         "/openapi/v2/controller_1/sites/site-1/topology")

    def test_qos_service_profile_summary_bounds_pages_and_redacts_rows(self) -> None:
        site_ref = "b" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={
                    "errorCode": 0,
                    "result": {"totalRows": 1, "currentPage": 1, "currentSize": 1,
                               "data": [{"id": "private", "defaultProfile": True,
                                         "name": "private", "protocol": 2,
                                         "destStartPort": 443}]},
                }) as request:
            result = self.client.read_site_gateway_qos_service_profiles_summary(site_ref)
        self.assertEqual(result["profile_count"], 1)
        self.assertEqual(result["default_profile_count"], 1)
        self.assertEqual(result["protocol_profile_counts"]["tcp_udp"], 1)
        self.assertNotIn("private", json.dumps(result))
        self.assertEqual(request.call_args.args[1],
                         "/openapi/v1/controller_1/sites/site-1/profiles/service-type"
                         "?page=1&pageSize=1000")
        self.assertTrue(self.client._site_gateway_qos_service_types_request_valid(
            "/openapi/v1/controller_1/sites/site-1/profiles/service-type?page=10&pageSize=1000"))
        for invalid in (
            "/openapi/v1/other/sites/site-1/profiles/service-type?page=1&pageSize=1000",
            "/openapi/v1/controller_1/sites/site-1/profiles/service-type?page=11&pageSize=1000",
            "/openapi/v1/controller_1/sites/site-1/profiles/service-type?page=1&pageSize=1001",
        ):
            self.assertFalse(self.client._site_gateway_qos_service_types_request_valid(invalid))

    def test_qos_service_profile_summary_accepts_documented_empty_grid_example(self) -> None:
        site_ref = "c" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={
                    "errorCode": 0,
                    "result": {"totalRows": 0, "currentPage": 0, "currentSize": 0,
                               "data": []},
                }):
            result = self.client.read_site_gateway_qos_service_profiles_summary(site_ref)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["profile_count"], 0)

    def test_qos_service_reference_inventory_uses_separate_fixed_get(self) -> None:
        site_ref = "d" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={
                    "errorCode": 0,
                    "result": {"data": [
                        {"id": "private-id", "name": "private-name"},
                        {"id": "duplicate", "name": "private-name-2"},
                        {"id": "duplicate", "name": "private-name-3",
                         "futureField": "private-value"},
                    ]},
                }) as request:
            result = self.client.read_site_gateway_qos_service_reference_inventory(site_ref)
        self.assertEqual(result["resource"], "site_gateway_qos_service_reference_inventory")
        self.assertEqual(result["row_count"], 3)
        self.assertEqual(result["id_valid_count"], 3)
        self.assertEqual(result["id_unique_count"], 2)
        self.assertEqual(result["duplicate_reference_count"], 1)
        self.assertEqual(result["name_valid_count"], 3)
        self.assertEqual(result["unknown_field_count"], 1)
        for secret in ("private-id", "private-name", "private-value"):
            self.assertNotIn(secret, json.dumps(result))
        self.assertNotIn(site_ref, json.dumps(result))
        request.assert_called_once_with(
            "GET", "/openapi/v1/controller_1/sites/site-1/profiles/service-type-summary",
            token="token")
        self.assertEqual(
            dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
                "site_gateway_qos_service_reference_inventory"],
            "GET /v1/sites/{site_ref}/gateway-qos/service-references/summary")

    def test_qos_service_reference_inventory_fails_closed_on_bad_data_shape(self) -> None:
        site_ref = "e" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        for payload in (
                {"errorCode": 0, "result": {}},
                {"errorCode": 0, "result": {"data": None}},
                {"errorCode": -1, "result": {"data": []}},
        ):
            with self.subTest(payload=payload), \
                    patch.object(self.client, "_access_token", return_value="token"), \
                    patch.object(self.client, "_request_json", return_value=payload), \
                    self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                self.client.read_site_gateway_qos_service_reference_inventory(site_ref)
        self.assertTrue(self.client._site_gateway_qos_service_reference_inventory_request_valid(
            "/openapi/v1/controller_1/sites/site-1/profiles/service-type-summary"))
        for path in (
                "/openapi/v1/other/sites/site-1/profiles/service-type-summary",
                "/openapi/v1/controller_1/sites/site-1/profiles/service-type-summary?x=1"):
            self.assertFalse(
                self.client._site_gateway_qos_service_reference_inventory_request_valid(path))

    def test_site_upnp_template_comparison_uses_selected_inventories(self) -> None:
        site_ref, template_ref = "a" * 24, "b" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        self.client._site_template_ids_by_ref[template_ref] = "template-1"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=[
                    {"result": {"enable": True, "wanPortIds": ["wan-a", "wan-b"],
                                "networkIds": ["network-a"], "supportByDsLiteAndMapE": True}},
                    {"result": {"enable": True, "wanPortIds": ["wan-a"],
                                "networkIds": ["network-a"], "supportByDsLiteAndMapE": False}},
                ]) as request:
            result = self.client.compare_site_upnp_with_template(site_ref, template_ref)
        self.assertEqual(result["by_field"], {"enabled": "same", "wan_port_count": "different",
                                              "network_count": "same",
                                              "supports_ds_lite_or_map_e": "different"})
        self.assertEqual(request.call_count, 2)
        self.assertIn("sites/site-1/upnp", request.call_args_list[0].args[1])
        self.assertIn("sitetemplates/template-1/upnp", request.call_args_list[1].args[1])

    def test_wan_qos_summary_reads_wans_and_paginated_rules(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=[
                    {"result": {"data": [{"id": "wan-id", "name": "Private WAN",
                                            "configured": True}]}},
                    {"result": {"totalRows": 1, "currentPage": 1, "currentSize": 1,
                                "data": [{"id": "rule-id", "wan": "wan-id", "status": True,
                                          "direction": 2, "inBandwidth": 1000,
                                          "outBandwidth": 2000}]}}
                ]) as request:
            result = self.client.read_site_wan_qos_summary(site_ref)
        self.assertEqual(result["rules_with_exact_wan_match"], 1)
        for secret in ("wan-id", "rule-id", "Private WAN", "1000", "2000"):
            self.assertNotIn(secret, json.dumps(result))
        self.assertIn("/qos/gateway/wans", request.call_args_list[0].args[1])
        self.assertIn("/qos/gateway/bwcs?page=1&pageSize=2", request.call_args_list[1].args[1])

    def test_vpn_server_status_read_binds_selected_protocol_and_redacts_rows(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": {
                    "totalRows": 2, "currentPage": 1, "currentSize": 2,
                    "data": [{"vpnType": 5, "status": 2, "userName": "private",
                              "loginIp": "192.0.2.1"},
                             {"vpnType": 5, "status": 2, "virtualIp": "198.51.100.1"}]}}) as request:
            result = self.client.read_site_vpn_server_status_summary(site_ref, 5)
        self.assertEqual(result["by_source_status_code"], {"2": 2})
        for secret in ("private", "192.0.2.1", "198.51.100.1"):
            self.assertNotIn(secret, json.dumps(result))
        self.assertIn("filters.vpnType=5", request.call_args.args[1])
        self.assertIn("page=1", request.call_args.args[1])
        self.assertIn("pageSize=2", request.call_args.args[1])

    def test_vpn_client_status_read_binds_documented_protocol_and_redacts_rows(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": {
                    "totalRows": 2, "currentPage": 1, "currentSize": 2,
                    "data": [{"vpnType": 4, "status": 9, "userName": "private",
                              "remotePeerIp": "192.0.2.1"},
                             {"vpnType": 4, "status": 9, "virtualIp": "198.51.100.1"}]}}) as request:
            result = self.client.read_site_vpn_client_status_summary(site_ref, 4)
        self.assertEqual(result["by_source_status_code"], {"9": 2})
        for secret in ("private", "192.0.2.1", "198.51.100.1"):
            self.assertNotIn(secret, json.dumps(result))
        self.assertIn("filters.vpnType=4", request.call_args.args[1])
        self.assertIn("page=1", request.call_args.args[1])
        self.assertIn("pageSize=2", request.call_args.args[1])
        with self.assertRaises(OpenApiError):
            self.client.read_site_vpn_client_status_summary(site_ref, 2)

    def test_s2s_status_read_counts_raw_codes_and_redacts_peers(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": {
                    "totalRows": 1, "currentPage": 1, "currentSize": 1,
                    "supportWireguardStatus": True,
                    "data": [{"status": 8, "remotePeerIp": "192.0.2.1",
                              "name": "private", "vpnType": 2}]}}) as request:
            result = self.client.read_site_vpn_s2s_status_summary(site_ref, 2)
        self.assertEqual(result["status_code_counts"], {"8": 1})
        self.assertEqual(result["vpn_type_name"], "ipsec")
        for secret in ("192.0.2.1", "private"):
            self.assertNotIn(secret, json.dumps(result))
        self.assertIn("filters.vpnType=2&page=1&pageSize=2", request.call_args.args[1])
        with self.assertRaises(OpenApiError):
            self.client.read_site_vpn_s2s_status_summary(site_ref, 0)

    def test_ssid_topology_read_joins_same_site_inventory_and_redacts_macs(self) -> None:
        site_ref, ssid_ref = "a" * 24, "b" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        mac = "00:11:22:33:44:55"

        def refresh_ssids(ref: str) -> dict[str, object]:
            self.assertEqual(ref, site_ref)
            self.client._ssid_ids_by_site_ref[site_ref] = {ssid_ref: "ssid-1"}
            return {"status": "ok", "resource": "ssids", "items": []}

        def list_devices(ref: str) -> dict[str, object]:
            self.assertEqual(ref, site_ref)
            device_ref = "c" * 24
            self.client._inventory_macs_by_site_ref[site_ref] = {device_ref: mac}
            return {"items": [{"device_ref": device_ref, "device_type": "ap"}]}

        with patch.object(self.client, "list_ssids", side_effect=refresh_ssids) as ssids, \
                patch.object(self.client, "list_devices", side_effect=list_devices) as devices, \
                patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={
                    "result": {"deviceMacs": [mac]}}) as request:
            result = self.client.read_site_ssid_topology_device_summary(site_ref, ssid_ref)
        self.assertEqual(result["device_class_counts"]["ap"], 1)
        self.assertNotIn(mac, json.dumps(result))
        self.assertEqual((ssids.call_count, devices.call_count), (1, 1))
        self.assertIn("/openapi/v3/controller_1/sites/site-1/topology/ssids/ssid-1/devices",
                      request.call_args.args[1])

    def test_v2_ssid_topology_counts_only_freshly_bound_opaque_strings(self):
        site_ref, ssid_ref = "a" * 24, "b" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        def inventory(ref):
            self.assertEqual(ref, site_ref)
            self.client._ssid_ids_by_site_ref[site_ref] = {ssid_ref: "ssid-1"}
            return {"items": [{"ssid_ref": ssid_ref}]}
        with patch.object(self.client, "list_ssids", side_effect=inventory), \
                patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={
                    "errorCode": 0, "msg": "", "result": ["raw-ref", "not-a-mac"]}) as request:
            result = self.client.read_site_ssid_topology_reference_count(site_ref, ssid_ref)
        self.assertEqual(result["reference_count"], 2)
        self.assertNotIn("raw-ref", json.dumps(result))
        self.assertIn("/openapi/v2/controller_1/sites/site-1/topology/ssids/ssid-1/devices",
                      request.call_args.args[1])

    def test_v2_ssid_topology_rejects_ambiguous_fresh_inventory_binding(self):
        site_ref, ssid_ref = "a" * 24, "b" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        def inventory(_ref):
            self.client._ssid_ids_by_site_ref[site_ref] = {ssid_ref: "ssid-1"}
            return {"items": [{"ssid_ref": ssid_ref}, {"ssid_ref": ssid_ref}]}
        with patch.object(self.client, "list_ssids", side_effect=inventory), \
                patch.object(self.client, "_request_json") as request:
            with self.assertRaises(OpenApiError):
                self.client.read_site_ssid_topology_reference_count(site_ref, ssid_ref)
        request.assert_not_called()

    def test_ipsec_failover_summary_paginates_and_redacts_reference_values(self):
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        self.client.config = replace(self.config, page_size=2, max_pages=20)
        page1 = {"errorCode": 0, "msg": "", "result": {
            "totalRows": 3, "currentPage": 1, "currentSize": 2,
            "data": [
                {"id": "secret-rule", "name": "private-name",
                 "primary": {"id": "secret-primary", "name": "secret-ipsec", "status": 0},
                 "candidates": [{"id": "secret-candidate", "name": "secret-candidate-name", "status": 1}],
                 "failBack": True, "failBackTime": 17},
                {"primary": None, "candidates": [], "failBack": False},
            ]}}
        page2 = {"errorCode": 0, "msg": "", "result": {
            "totalRows": 3, "currentPage": 2, "currentSize": 1,
            "data": [{"candidates": None, "failBackTime": -2}]}}
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=[page1, page2]) as request:
            result = self.client.read_site_ipsec_failover_summary(site_ref)
        self.assertEqual(result["rule_count"], 3)
        self.assertEqual(result["reported_rule_count"], 3)
        self.assertEqual(result["primary_reference_count"], 1)
        self.assertEqual(result["candidate_reference_count"], 1)
        self.assertEqual(result["failback_enabled_count"], 1)
        self.assertEqual(result["failback_disabled_count"], 1)
        self.assertEqual(result["failback_unknown_count"], 1)
        self.assertEqual(result["failback_time_field_present_count"], 2)
        self.assertEqual(result["failback_time_field_missing_count"], 1)
        self.assertTrue(result["partial"])
        self.assertFalse(result["tunnel_status_returned"])
        self.assertFalse(result["failback_time_values_returned"])
        self.assertNotIn("secret", json.dumps(result))
        self.assertEqual(request.call_count, 2)
        self.assertIn("pageSize=2", request.call_args_list[0].args[1])
        self.assertIn("pageSize=2", request.call_args_list[1].args[1])

    def test_gateway_sim_support_uses_fresh_site_inventory_and_redacts_dual_sim_code(self):
        site_ref, gateway_ref = "a" * 24, "b" * 24
        gateway_mac = "00:11:22:33:44:55"
        self.client._site_ids_by_ref[site_ref] = "site-1"
        def refresh(ref):
            self.assertEqual(ref, site_ref)
            self.client._gateway_macs_by_site_ref[site_ref] = {gateway_ref: gateway_mac}
            return {"items": [{"device_ref": gateway_ref, "device_type": "gateway"}]}
        with patch.object(self.client, "list_devices", side_effect=refresh) as inventory, \
                patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={
                    "errorCode": 0, "msg": "", "result": {
                        "supportSms": True, "supportLte": False,
                        "supportDualSms": 2, "supportDualSim": 0}}) as request:
            result = self.client.read_site_gateway_sim_sms_support_summary(site_ref, gateway_ref)
        self.assertEqual(inventory.call_count, 1)
        self.assertTrue(result["sim_sms_supported"])
        self.assertFalse(result["lte_supported"])
        self.assertEqual(result["dual_sms_supported_sim_count"], 1)
        self.assertEqual(result["dual_sim_capability"], "unknown")
        self.assertTrue(result["dual_sim_source_value_present"])
        self.assertNotIn(gateway_mac, json.dumps(result))
        self.assertIn("/gateways/00:11:22:33:44:55/sim/sms/support",
                      request.call_args.args[1])

    def test_gateway_sim_support_rejects_ambiguous_or_non_gateway_inventory(self):
        site_ref, gateway_ref = "a" * 24, "b" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        inventories = (
            {"items": [{"device_ref": gateway_ref, "device_type": "gateway"},
                       {"device_ref": gateway_ref, "device_type": "gateway"}]},
            {"items": [{"device_ref": gateway_ref, "device_type": "ap"}]},
        )
        for inventory in inventories:
            with self.subTest(inventory=inventory):
                with patch.object(self.client, "list_devices", return_value=inventory), \
                        patch.object(self.client, "_request_json") as request:
                    with self.assertRaises(OpenApiError):
                        self.client.read_site_gateway_sim_sms_support_summary(site_ref, gateway_ref)
                request.assert_not_called()

    def test_v2_vlan_topology_counts_opaque_values_after_fresh_network_vlan_binding(self):
        site_ref, network_ref = "a" * 24, "b" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        def networks(ref):
            self.assertEqual(ref, site_ref)
            self.client._network_ids_by_site_ref[site_ref] = {network_ref: "network-1"}
            return {"items": [{"network_ref": network_ref, "purpose": 0, "vlan": 42}]}
        with patch.object(self.client, "list_networks", side_effect=networks), \
                patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={
                    "errorCode": 0, "msg": "", "result": ["opaque-device-ref"]}) as request:
            result = self.client.read_site_vlan_topology_reference_count(site_ref, network_ref, 42)
        self.assertEqual(result["reference_count"], 1)
        self.assertNotIn("opaque-device-ref", json.dumps(result))
        self.assertIn("/openapi/v2/controller_1/sites/site-1/topology/network-1/vlan/42/devices",
                      request.call_args.args[1])

    def test_v2_vlan_topology_rejects_vlan_mismatch_before_upstream_call(self):
        site_ref, network_ref = "a" * 24, "b" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        def networks(_ref):
            self.client._network_ids_by_site_ref[site_ref] = {network_ref: "network-1"}
            return {"items": [{"network_ref": network_ref, "purpose": 0, "vlan": 43}]}
        with patch.object(self.client, "list_networks", side_effect=networks), \
                patch.object(self.client, "_request_json") as request:
            with self.assertRaises(OpenApiError):
                self.client.read_site_vlan_topology_reference_count(site_ref, network_ref, 42)
        request.assert_not_called()

    def test_lan_switch_profile_assignments_read_direct_grid_and_marks_missing_data(self):
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=[
                    {"totalRows": 3, "currentPage": 1, "currentSize": 2,
                     "data": [{"name": "secret", "mac": "private-mac",
                               "profiles": {"port1": "secret-profile", "port2": "vlan"}},
                              {"name": "switch-2", "mac": "private-mac-2", "profiles": {}}]},
                    {"totalRows": 3, "currentPage": 2, "currentSize": 1,
                     "data": [{"name": "switch-3", "mac": "private-mac-3"}]},
                ]) as request:
            result = self.client.read_site_lan_switch_profile_assignments_summary(site_ref)
        self.assertEqual(result["device_rows"], 3)
        self.assertEqual(result["profile_assignment_count"], 2)
        self.assertEqual(result["rows_without_profile_data"], 1)
        self.assertTrue(result["partial"])
        self.assertNotIn("private-mac", json.dumps(result))
        self.assertIn("/lan-switch-setting?page=1&pageSize=2", request.call_args_list[0].args[1])
        self.assertIn("/lan-switch-setting?page=2&pageSize=2", request.call_args_list[1].args[1])

    def test_lan_switch_profile_assignments_unwraps_controller_grid_result(self):
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        self.client.config = replace(self.config, page_size=100)
        response = {"errorCode": 0, "msg": "", "result": {
            "totalRows": 0, "currentPage": 1, "currentSize": 100, "data": []}}
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value=response):
            result = self.client.read_site_lan_switch_profile_assignments_summary(site_ref)
        self.assertEqual(result["device_rows"], 0)
        self.assertEqual(result["profile_assignment_count"], 0)
        self.assertFalse(result["partial"])

    def test_paged_reader_accepts_zero_based_page_only_for_reported_empty_result(self):
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        empty = {"errorCode": 0, "msg": "", "result": {
            "totalRows": 0, "currentPage": 0, "currentSize": 2, "data": []}}
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value=empty):
            result = self.client.read_site_static_route_summary(site_ref)
        self.assertEqual(result["count"], 0)
        nonempty = {"errorCode": 0, "msg": "", "result": {
            "totalRows": 0, "currentPage": 0, "currentSize": 2, "data": [{}]}}
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value=nonempty):
            with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                self.client.read_site_static_route_summary(site_ref)

    def test_lan_switch_profile_assignments_caps_non_dividing_pages_at_1000(self):
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        page_size = 128
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=[
                    *[{"totalRows": 1_100, "currentPage": page, "currentSize": page_size,
                       "data": [{"profiles": {f"profile-{(page - 1) * page_size + offset}": "v"}}
                                for offset in range(page_size - (1 if page == 8 else 0))] +
                               ([{"profiles": {f"extra-{n}": "v" for n in range(10)}}]
                                if page == 8 else [])} for page in range(1, 9)],
                ]) as request:
            self.client.config = replace(self.config, page_size=page_size, max_pages=20)
            result = self.client.read_site_lan_switch_profile_assignments_summary(site_ref)
        self.assertEqual(result["device_rows"], 1_000)
        self.assertEqual(result["reported_device_rows"], 1_100)
        self.assertEqual(result["profile_assignment_count"], 1_000)
        self.assertTrue(result["partial"])
        self.assertEqual(request.call_count, 8)
        self.assertTrue(all("pageSize=128" in call.args[1] for call in request.call_args_list))

    def test_ap_topology_clients_binds_inventory_ap_and_redacts_client_rows(self) -> None:
        site_ref, device_ref = "a" * 24, "b" * 24
        mac = "00:11:22:33:44:55"
        self.client._site_ids_by_ref[site_ref] = "site-1"

        def refresh_inventory(ref: str) -> dict[str, object]:
            self.assertEqual(ref, site_ref)
            self.client._device_macs_by_site_ref[site_ref] = {device_ref: mac}
            return {"items": [{"device_ref": device_ref, "device_type": "ap"}]}

        with patch.object(self.client, "list_devices", side_effect=refresh_inventory), \
                patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": [
                    {"mac": "02:00:00:00:00:01", "name": "private", "wireless": True,
                     "guest": False, "type": "phone"},
                    {"mac": "02:00:00:00:00:02", "wireless": False, "guest": True,
                     "type": "computer"}]}) as request:
            result = self.client.read_site_ap_topology_clients_summary(site_ref, device_ref)
        self.assertEqual(result["by_connection"],
                         {"wireless": 1, "wired": 1, "unknown": 0})
        for secret in (mac, "02:00:00:00:00:01", "private", "phone"):
            self.assertNotIn(secret, json.dumps(result))
        self.assertIn("/openapi/v2/controller_1/sites/site-1/topology/devices/"
                      "00:11:22:33:44:55/clients", request.call_args.args[1])
        with self.assertRaises(OpenApiError):
            self.client.read_site_ap_topology_clients_summary(site_ref, "c" * 24)

    def test_ap_topology_client_path_guard_accepts_only_controller_inventory_mac(self):
        good = ("/openapi/v2/controller_1/sites/site-1/topology/devices/"
                "00:11:22:33:44:55/clients")
        self.assertTrue(self.client._site_ap_topology_clients_request_valid(good))
        self.assertFalse(self.client._site_ap_topology_clients_request_valid(
            good.replace("controller_1", "other")))
        self.assertFalse(self.client._site_ap_topology_clients_request_valid(
            good.replace("00:11:22:33:44:55", "not-a-mac")))

    def test_device_topology_client_inventory_binds_adopted_ap_or_gateway(self) -> None:
        site_ref, ap_ref, gateway_ref, switch_ref = "a" * 24, "b" * 24, "c" * 24, "d" * 24
        ap_mac, gateway_mac, switch_mac = "00:11:22:33:44:55", "00:11:22:33:44:66", "00:11:22:33:44:77"
        self.client._site_ids_by_ref[site_ref] = "site-1"
        self.client._inventory_macs_by_site_ref[site_ref] = {
            ap_ref: ap_mac, gateway_ref: gateway_mac, switch_ref: switch_mac}
        self.client._device_macs_by_site_ref[site_ref] = {ap_ref: ap_mac}
        self.client._gateway_macs_by_site_ref[site_ref] = {gateway_ref: gateway_mac}
        rows = [{"mac": "private-client", "name": "private name", "ip": "192.0.2.3",
                 "wireless": True, "guest": False, "type": "phone", "vendor": "Acme-Lab",
                 "model": "Model-Z", "devTxRate": 1, "devRxRate": 2, "healthScore": 3,
                 "wiredUpInfo": {}, "wirelessUpInfo": {}, "connectedNetwork": {},
                 "connectedSsid": {}}]
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"errorCode": 0,
                    "result": rows}) as request:
            ap_result = self.client.read_device_topology_client_inventory_coverage(site_ref, ap_ref)
            gateway_result = self.client.read_device_topology_client_inventory_coverage(site_ref, gateway_ref)
        self.assertEqual(ap_result["device_class"], "ap")
        self.assertEqual(gateway_result["device_class"], "gateway")
        self.assertEqual(ap_result["topology_client_count"], 1)
        for secret in (ap_mac, gateway_mac, "private-client", "private name", "phone",
                       "192.0.2.3", "Acme-Lab", "Model-Z"):
            self.assertNotIn(secret, json.dumps(ap_result) + json.dumps(gateway_result))
        self.assertEqual(request.call_count, 2)
        self.assertTrue(all(call.args[1].endswith("?filters.type=0,1") for call in request.call_args_list))
        self.assertIn("/topology/devices/00:11:22:33:44:55/all-clients?filters.type=0,1",
                      request.call_args_list[0].args[1])
        self.assertIn("/topology/devices/00:11:22:33:44:66/all-clients?filters.type=0,1",
                      request.call_args_list[1].args[1])
        with patch.object(self.client, "_request_json") as request:
            with self.assertRaisesRegex(OpenApiError, "device_type_unsupported"):
                self.client.read_device_topology_client_inventory_coverage(site_ref, switch_ref)
            with self.assertRaises(OpenApiError):
                self.client.read_device_topology_client_inventory_coverage(site_ref, "e" * 24)
            request.assert_not_called()

    def test_device_topology_client_inventory_path_guard_fixes_both_client_types(self) -> None:
        good = ("/openapi/v2/controller_1/sites/site-1/topology/devices/"
                "00:11:22:33:44:55/all-clients?filters.type=0,1")
        self.assertTrue(self.client._device_topology_clients_request_valid(good))
        self.assertFalse(self.client._device_topology_clients_request_valid(
            good.replace("controller_1", "other")))
        self.assertFalse(self.client._device_topology_clients_request_valid(
            good.replace("filters.type=0,1", "filters.type=0")))

    def test_device_remember_policy_binds_one_ap_or_gateway_and_redacts(self) -> None:
        site_ref, ap_ref, gateway_ref, switch_ref = (
            "a" * 24, "b" * 24, "c" * 24, "d" * 24)
        ap_mac, gateway_mac, switch_mac = (
            "00:11:22:33:44:55", "00:11:22:33:44:66", "00:11:22:33:44:77")
        self.client._site_ids_by_ref[site_ref] = "site-1"
        self.client._inventory_macs_by_site_ref[site_ref] = {
            ap_ref: ap_mac, gateway_ref: gateway_mac, switch_ref: switch_mac}
        self.client._device_macs_by_site_ref[site_ref] = {ap_ref: ap_mac}
        self.client._gateway_macs_by_site_ref[site_ref] = {gateway_ref: gateway_mac}
        responses = [{"errorCode": 0, "result": {"remember": 0}},
                     {"errorCode": 0, "result": {"remember": 2}}]
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=responses) as request:
            ap = self.client.read_device_remember_policy(site_ref, ap_ref)
            gateway = self.client.read_device_remember_policy(site_ref, gateway_ref)
        self.assertEqual(ap["remember_policy"], "disabled")
        self.assertEqual(gateway["remember_policy"], "follow_site")
        self.assertEqual((ap["device_class"], gateway["device_class"]), ("ap", "gateway"))
        self.assertEqual(request.call_count, 2)
        self.assertEqual(request.call_args_list[0].args[1],
                         "/openapi/v1/controller_1/sites/site-1/devices/"
                         "00:11:22:33:44:55/remember")
        self.assertEqual(request.call_args_list[1].args[1],
                         "/openapi/v1/controller_1/sites/site-1/devices/"
                         "00:11:22:33:44:66/remember")
        for secret in (site_ref, ap_ref, gateway_ref, ap_mac, gateway_mac, '"remember": 0'):
            self.assertNotIn(secret, json.dumps(ap) + json.dumps(gateway))
        with patch.object(self.client, "_request_json") as request:
            with self.assertRaisesRegex(OpenApiError, "device_type_unsupported"):
                self.client.read_device_remember_policy(site_ref, switch_ref)
            with self.assertRaises(OpenApiError):
                self.client.read_device_remember_policy("e" * 24, ap_ref)
            with self.assertRaises(OpenApiError):
                self.client.read_device_remember_policy(site_ref, "f" * 24)
            request.assert_not_called()

    def test_device_remember_policy_rejects_missing_or_invalid_source_value(self) -> None:
        site_ref, device_ref = "a" * 24, "b" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        self.client._inventory_macs_by_site_ref[site_ref] = {device_ref: "00:11:22:33:44:55"}
        self.client._device_macs_by_site_ref[site_ref] = {device_ref: "00:11:22:33:44:55"}
        for result in ({}, {"remember": None}, {"remember": True},
                       {"remember": -1}, {"remember": 3}, {"remember": "1"}):
            with self.subTest(result=result), \
                    patch.object(self.client, "_access_token", return_value="token"), \
                    patch.object(self.client, "_request_json", return_value={
                        "errorCode": 0, "result": result}):
                with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                    self.client.read_device_remember_policy(site_ref, device_ref)

    def test_device_remember_policy_path_guard_binds_site_and_inventory_device(self) -> None:
        site_ref, device_ref, switch_ref = "a" * 24, "b" * 24, "c" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        self.client._inventory_macs_by_site_ref[site_ref] = {
            device_ref: "00:11:22:33:44:55", switch_ref: "00:11:22:33:44:77"}
        self.client._device_macs_by_site_ref[site_ref] = {device_ref: "00:11:22:33:44:55"}
        good = "/openapi/v1/controller_1/sites/site-1/devices/00:11:22:33:44:55/remember"
        self.assertTrue(self.client._device_remember_policy_request_valid(good))
        for bad in (good.replace("controller_1", "other"),
                    good.replace("site-1", "other-site"),
                    good.replace("00:11:22:33:44:55", "00:11:22:33:44:66"),
                    good.replace("00:11:22:33:44:55", "00:11:22:33:44:77"),
                    good.replace("/remember", "/remember-device")):
            self.assertFalse(self.client._device_remember_policy_request_valid(bad))

    def test_network_delivery_read_binds_selected_site_network_and_redacts_ids(self):
        site_ref, network_ref = "a" * 24, "b" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"

        def refresh_networks(ref: str) -> dict[str, object]:
            self.assertEqual(ref, site_ref)
            self.client._network_ids_by_site_ref[site_ref] = {network_ref: "network-1"}
            return {"items": [{"network_ref": network_ref}]}

        with patch.object(self.client, "list_networks", side_effect=refresh_networks), \
                patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": {
                    "successDevices": ["private-device"], "successStacks": [],
                    "failDevices": [], "failStacks": [],
                    "deliveringDevices": ["working-device"], "deliveringStacks": [],
                    "doneDevicesNum": 1, "totalDevicesNum": 2, "state": 1}}) as request:
            result = self.client.read_site_network_delivery_summary(site_ref, network_ref)
        self.assertEqual(result["state"], "delivering")
        self.assertNotIn("private-device", json.dumps(result))
        self.assertNotIn("network-1", json.dumps(result))
        self.assertIn("/networks/network-1/brief-process", request.call_args.args[1])
        with self.assertRaises(OpenApiError):
            self.client.read_site_network_delivery_summary(site_ref, "c" * 24)

    def test_site_lan_port_profiles_read_paginates_and_redacts_profile_values(self):
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        row = {"id": "private-id", "name": "Private Profile", "type": 2,
               "flag": 2, "networkTagsSetting": 1, "poe": 1, "dot1x": 2,
               "bandWidthCtrlType": 1, "vlanConfigEnable": True,
               "portIsolationEnable": False, "lldpMedEnable": True,
               "loopbackDetectEnable": True, "spanningTreeEnable": False,
               "nativeNetworkId": "private-network", "nativeBridgeVlan": 100}
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": {
                    "totalRows": 1, "currentPage": 1, "currentSize": 1,
                    "data": [row]}}) as request:
            result = self.client.read_site_lan_port_profiles_summary(site_ref)
        self.assertEqual(result["profile_enum_counts"]["type"], {"2": 1})
        for secret in ("private-id", "Private Profile", "private-network", "100"):
            self.assertNotIn(secret, json.dumps(result))
        self.assertIn("/lan-profiles?page=1&pageSize=2", request.call_args.args[1])

    def test_controller_upgrade_plans_read_counts_and_redacts_plan(self):
        row = {"id": "secret-id", "modelTypeInfo": {"showModel": "Secret Model",
                                                       "compoundModel": "Private Model"},
               "siteNames": ["Secret Site"], "siteNum": 2,
               "currentVersion": ["1.0"], "targetVersion": "2.0",
               "scheduledUpgradeTime": "2026-01-01T00:00:00Z", "operator": "secret-user",
               "fromRollback": False}
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": {
                    "totalRows": 1, "currentPage": 1, "currentSize": 1,
                    "data": [row]}}) as request:
            result = self.client.read_controller_upgrade_plans_summary()
        self.assertEqual(result["site_association_count"], 2)
        for secret in ("secret-id", "Secret Model", "Private Model", "Secret Site",
                       "1.0", "2.0", "2026-01-01", "secret-user"):
            self.assertNotIn(secret, json.dumps(result))
        self.assertIn("/upgrade/overview/plans?page=1&pageSize=2",
                      request.call_args.args[1])

    def test_controller_try_beta_settings_reads_two_sources_and_marks_missing_fields(self):
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=[
                    {"result": {"enable": True}}, {"result": {"channel": 1}}]) as request:
            result = self.client.read_controller_try_beta_settings_summary()
        self.assertTrue(result["preview_firmware_enabled"])
        self.assertEqual(result["preview_firmware_channel"], "release_candidate")
        self.assertFalse(result["partial"])
        self.assertEqual([call.args[1] for call in request.call_args_list], [
            "/openapi/v1/controller_1/upgrade/overview/try-beta",
            "/openapi/v1/controller_1/upgrade/overview/try-beta/channel",
        ])
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=[
                    {"result": {}}, {"result": {"channel": 9}}]):
            incomplete = self.client.read_controller_try_beta_settings_summary()
        self.assertIsNone(incomplete["preview_firmware_enabled"])
        self.assertEqual(incomplete["preview_firmware_channel"], "unknown")
        self.assertTrue(incomplete["partial"])

    def test_controller_auto_check_upgrade_summary_bounds_pages_and_redacts_details(self):
        rows = [
            {"id": "private-plan", "modelTypeInfos": [{"showModel": "Private model"}],
             "siteNames": ["Private site"], "siteNum": 2, "autoCheckTime": "private-time",
             "channel": 2, "occurrence": {"hour": 2, "minute": 15}},
            {"siteNum": 1, "channel": 0},
            {"siteNum": 4, "channel": 8},
        ]
        pages = [
            {"result": {"totalRows": 3, "currentPage": 1, "currentSize": 2,
                        "data": rows[:2]}},
            {"result": {"totalRows": 3, "currentPage": 2, "currentSize": 1,
                        "data": rows[2:]}},
        ]
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=pages) as request:
            result = self.client.read_controller_auto_check_upgrade_summary()
        self.assertEqual(result["channel_counts"], {
            "stable": 1, "release_candidate": 0, "beta": 1, "unknown": 1})
        self.assertEqual(result["site_association_count"], 7)
        self.assertEqual(result["pages_fetched"], 2)
        self.assertTrue(result["partial"])
        self.assertEqual([call.args[1] for call in request.call_args_list], [
            "/openapi/v1/controller_1/upgrade/autoCheck?page=1&pageSize=2",
            "/openapi/v1/controller_1/upgrade/autoCheck?page=2&pageSize=2",
        ])
        for secret in ("private-plan", "Private model", "Private site", "private-time"):
            self.assertNotIn(secret, json.dumps(result))

    def test_controller_auto_check_upgrade_marks_missing_fields_and_rejects_bad_page(self):
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": {
                    "totalRows": 1, "currentPage": 1, "currentSize": 1,
                    "data": [{}]}}):
            result = self.client.read_controller_auto_check_upgrade_summary()
        self.assertTrue(result["partial"])
        self.assertEqual(result["channel_counts"]["unknown"], 1)
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": {
                    "totalRows": 1, "currentPage": 2, "currentSize": 1,
                    "data": [{"siteNum": 1, "channel": 0}]}}):
            with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                self.client.read_controller_auto_check_upgrade_summary()

    def test_controller_auto_check_upgrade_accepts_zero_page_only_for_empty_first_page(self):
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": {
                    "totalRows": 0, "currentPage": 0, "currentSize": 0, "data": []}}):
            result = self.client.read_controller_auto_check_upgrade_summary()
        self.assertEqual(result["plan_count"], 0)
        self.assertTrue(result["coverage_complete"])
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": {
                    "totalRows": 0, "currentPage": 0, "currentSize": 1, "data": [{}]}}):
            with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                self.client.read_controller_auto_check_upgrade_summary()

    def test_site_lan_multicast_read_paginates_and_redacts_configuration(self):
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        row = {"id": "private-id", "name": "Private Multicast",
               "networks": [{"networkId": "private-network", "networkName": "Private LAN"}],
               "protocol": 0, "unknownMulticastRule": 2,
               "unknownMulticastExceptDevice": {"enable": True, "deviceList": []},
               "floodKnownEnable": True, "querierEnable": False,
               "routerPortEnable": True,
               "snoopConfig": {"reportSuppressionEnable": True,
                               "reportSuppressionExceptDevice": {"enable": False,
                                                                  "deviceList": []}}}
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": {
                    "totalRows": 1, "currentPage": 1, "currentSize": 1,
                    "data": [row]}}) as request:
            result = self.client.read_site_lan_multicast_summary(site_ref)
        self.assertEqual(result["protocol_counts"]["igmp"], 1)
        self.assertEqual(result["unknown_multicast_rule_counts"]["router_port_first"], 1)
        for secret in ("private-id", "Private Multicast", "private-network", "Private LAN"):
            self.assertNotIn(secret, json.dumps(result))
        self.assertIn("/lan-multicasts?page=1&pageSize=2", request.call_args.args[1])

    def test_site_bandwidth_rules_read_paginates_and_redacts_policy_details(self):
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        row = {"id": "private-id", "name": "Private rule", "index": 9,
               "status": True, "sourceType": 0, "sourceIds": ["private-network"],
               "wanPortIds": ["private-wan"], "upstreamBandwidth": 1000,
               "upstreamBandwidthUnit": 1, "downstreamBandwidth": 2500,
               "downstreamBandwidthUnit": 2, "mode": 1}
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": {
                    "totalRows": 1, "currentPage": 1, "currentSize": 1,
                    "data": [row]}}) as request:
            result = self.client.read_site_bandwidth_rules_summary(site_ref)
        self.assertEqual(result["activation_counts"]["enabled"], 1)
        self.assertEqual(result["bandwidth_unit_counts"]["downstream"]["mbps"], 1)
        for secret in ("private-id", "Private rule", "private-network", "private-wan", "1000", "2500"):
            self.assertNotIn(secret, json.dumps(result))
        self.assertIn("/bandwidth-control/rules?page=1&pageSize=2", request.call_args.args[1])

    def test_site_log_notification_read_redacts_categories_and_destination_ids(self):
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        result = {"webhookConfig": {"webhookEnable": True, "webhookId": "private-webhook"},
                  "logNotifications": [{"key": "LOGIN_OK", "shortMsg": "Private text",
                                        "alert": False, "event": True,
                                        "email": True, "webhook": False}],
                  "alertEmailSetting": {"alertEmailEnable": True, "delayEnable": False,
                                        "delay": 30}}
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": result}) as request:
            projected = self.client.read_site_log_notification_summary(site_ref)
        self.assertEqual(projected["notification_category_count"], 1)
        self.assertEqual(projected["channel_enablement_counts"]["event"]["enabled"], 1)
        for secret in ("private-webhook", "LOGIN_OK", "Private text", "30"):
            self.assertNotIn(secret, json.dumps(projected))
        self.assertIn("/site/log-notification", request.call_args.args[1])

    def test_site_voucher_all_time_summary_reports_independent_values_and_redacts_money(self):
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        result = {category: {"count": index + 1, "amount": "120.50",
                             "duration": index * 60, "currency": "USD"}
                  for index, category in enumerate(("current", "inuse", "expired", "unused", "created"))}
        result["supportVoucherTrafficStat"] = False
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={
                    "errorCode": 0, "msg": "", "result": result}) as request:
            projected = self.client.read_site_voucher_all_time_summary(site_ref)
        self.assertEqual(projected["voucher_counts"]["unused"], 4)
        self.assertEqual(projected["voucher_durations_minutes"]["unused"], 180)
        self.assertEqual(projected["voucher_traffic_statistics_supported"], False)
        self.assertEqual(projected["missing_fields"], [])
        for secret in ("120.50", "USD"):
            self.assertNotIn(secret, json.dumps(projected))
        self.assertTrue(request.call_args.args[1].endswith(
            "/sites/site-1/hotspot/vouchers/statistics/summary"))

    def test_voucher_history_statistics_uses_fixed_seconds_and_redacts_usage_values(self):
        from unittest.mock import patch

        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        payload = {"errorCode": 0, "result": {
            "summary": {"count": 7, "duration": 90, "amount": "private-money",
                        "currency": "private-currency"},
            "usage": [{"count": 2, "timeInterval": 60,
                       "time": 1_700_000_000_000, "amount": "private-row-money",
                       "currency": "private-row-currency"}]}}
        connection = self.respond(payload)
        with patch("time.time", return_value=1_700_086_400), \
                patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            projected = self.client.read_site_hotspot_voucher_history_statistics_summary(site_ref)
        self.assertEqual(projected["voucher_count"], 7)
        self.assertEqual(projected["voucher_duration_minutes"], 90)
        self.assertEqual(projected["usage_coverage"]["row_count"], 1)
        sent_path = connection.calls[0][1]
        self.assertEqual(sent_path,
                         "/openapi/v1/controller_1/sites/site-1/hotspot/vouchers/statistics/"
                         "history?filters.timeStart=1700000000&filters.timeEnd=1700086400")
        for secret in ("private-money", "private-currency", "1700000000000", "60"):
            self.assertNotIn(secret, json.dumps(projected))
        self.assertTrue(self.client._site_voucher_history_statistics_request_valid(sent_path))
        self.assertFalse(self.client._site_voucher_history_statistics_request_valid(
            sent_path + "&page=1"))
        self.assertFalse(self.client._site_voucher_history_statistics_request_valid(
            sent_path.replace("1700086400", "1700086401")))
        self.assertFalse(self.client._site_voucher_history_statistics_request_valid(
            sent_path.replace("1700000000", "0")))
        self.assertFalse(self.client._site_voucher_history_statistics_request_valid(
            sent_path.replace("1700086400", str(2**63))))

    def test_voucher_history_statistics_rejects_boolean_controller_status(self):
        site_ref = "b" * 24
        self.client._site_ids_by_ref[site_ref] = "site-2"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={
                    "errorCode": False, "result": {"summary": {}, "usage": []}}):
            with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                self.client.read_site_hotspot_voucher_history_statistics_summary(site_ref)

    def test_voucher_duration_distribution_uses_fixed_seconds_and_only_coverage(self):
        site_ref = "c" * 24
        self.client._site_ids_by_ref[site_ref] = "site-duration"
        payload = {"errorCode": 0, "result": {
            "totalRows": 80, "currentPage": 9, "currentSize": 1,
            "data": [{"duration": 30, "durationType": 0,
                      "totalDuration": 90, "usedCount": 3}]}}
        connection = self.respond(payload)
        with patch("time.time", return_value=1_700_086_400), \
                patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            projected = self.client.read_site_hotspot_voucher_history_duration_distribution_coverage(
                site_ref)
        sent_path = connection.calls[0][1]
        self.assertEqual(sent_path,
                         "/openapi/v1/controller_1/sites/site-duration/hotspot/vouchers/"
                         "statistics/history/distribution/duration?filters.timeStart="
                         "1700000000&filters.timeEnd=1700086400")
        self.assertEqual(projected["window_seconds"], 86400)
        self.assertEqual(projected["row_count"], 1)
        self.assertEqual(projected["server_completeness"], "not_asserted")
        self.assertFalse(projected["partial"])
        serialized = json.dumps(projected)
        for secret in ('"duration": 30', '"durationType": 0',
                       '"totalDuration": 90', '"usedCount": 3',
                       '"totalRows": 80', '"currentPage": 9'):
            self.assertNotIn(secret, serialized)
        self.assertTrue(
            self.client._site_voucher_history_duration_distribution_request_valid(sent_path))
        for rejected in (sent_path + "&page=1",
                         sent_path.replace("1700086400", "1700086401"),
                         sent_path.replace("1700000000", "0"),
                         sent_path.replace("1700086400", str(2**63))):
            self.assertFalse(
                self.client._site_voucher_history_duration_distribution_request_valid(rejected))

    def test_voucher_unit_price_distribution_uses_fixed_seconds_and_only_coverage(self):
        site_ref = "e" * 24
        self.client._site_ids_by_ref[site_ref] = "site-price"
        payload = {"errorCode": 0, "result": {"totalRows": 1, "currentPage": 1,
                   "currentSize": 1, "data": [{"unitPrice": "private", "totalAmount": "private",
                   "currency": "private", "usedCount": 2}]}}
        connection = self.respond(payload)
        with patch("time.time", return_value=1_700_086_400), \
                patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            result = self.client.read_site_hotspot_voucher_history_unit_price_distribution_coverage(site_ref)
        sent = connection.calls[0][1]
        self.assertEqual(sent, "/openapi/v1/controller_1/sites/site-price/hotspot/vouchers/statistics/history/distribution/unit-price?filters.timeStart=1700000000&filters.timeEnd=1700086400")
        self.assertEqual(result["window_seconds"], 86400)
        self.assertEqual(result["row_count"], 1)
        self.assertNotIn("private", json.dumps(result))
        for bad in (sent + "&page=1", sent.replace("1700086400", "1700086401")):
            self.assertFalse(self.client._site_voucher_history_unit_price_distribution_request_valid(bad))

    def test_voucher_group_config_limit_uses_fixed_site_get_and_redacts_rows(self):
        site_ref = "f" * 24
        self.client._site_ids_by_ref[site_ref] = "site-config-limit"
        payload = {"errorCode": 0, "result": [
            {"amountLimit": 25, "privateGroupId": "group-secret"},
            {"amountLimit": 2**31, "unknownSecret": "private-value"},
        ]}
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value=payload) as request:
            result = self.client.read_site_hotspot_voucher_group_config_limit(site_ref)
        self.assertEqual(request.call_args.args[:2], (
            "GET", "/openapi/v1/controller_1/sites/site-config-limit/"
            "hotspot/voucher-groups/config-limit"))
        self.assertEqual(result["source_state"], "list")
        self.assertEqual(result["amount_limit_values"], [25])
        self.assertEqual(result["amount_limit_invalid_count"], 1)
        self.assertEqual(result["unknown_field_count"], 2)
        self.assertTrue(result["partial"])
        self.assertNotIn("group-secret", json.dumps(result))
        self.assertNotIn("private-value", json.dumps(result))
        self.assertTrue(self.client._site_hotspot_voucher_group_config_limit_request_valid(
            request.call_args.args[1]))
        self.assertFalse(self.client._site_hotspot_voucher_group_config_limit_request_valid(
            request.call_args.args[1] + "?page=1"))

    def test_voucher_group_config_limit_accepts_only_observed_single_object_form(self):
        site_ref = "e" * 24
        self.client._site_ids_by_ref[site_ref] = "site-config-limit"
        for value in (-(2**31), 2**31 - 1):
            with self.subTest(value=value), \
                    patch.object(self.client, "_access_token", return_value="token"), \
                    patch.object(self.client, "_request_json", return_value={
                        "errorCode": 0, "result": {"amountLimit": value}}) as request:
                result = self.client.read_site_hotspot_voucher_group_config_limit(site_ref)
            self.assertEqual(request.call_args.args[:2], (
                "GET", "/openapi/v1/controller_1/sites/site-config-limit/"
                "hotspot/voucher-groups/config-limit"))
            self.assertEqual(result["source_state"], "single_object")
            self.assertEqual(result["reported_entry_count"], 1)
            self.assertEqual(result["amount_limit_values"], [value])
            self.assertEqual(result["status"], "ok")

        for malformed in (
                {"amountLimit": True}, {"amountLimit": None}, {},
                {"amountLimit": 25, "extra": "private"},
                {"amountLimit": {"nested": 25}}):
            with self.subTest(malformed=malformed), \
                    patch.object(self.client, "_access_token", return_value="token"), \
                    patch.object(self.client, "_request_json", return_value={
                        "errorCode": 0, "result": malformed}) as request:
                result = self.client.read_site_hotspot_voucher_group_config_limit(site_ref)
            self.assertEqual(request.call_args.args[0], "GET")
            self.assertEqual(result["status"], "partial")
            self.assertEqual(result["source_state"], "result_invalid")
            self.assertEqual(result["amount_limit_values"], [])
            self.assertEqual(result["invalid_container_count"], 1)

    def test_voucher_group_config_limit_preserves_missing_null_and_controller_errors(self):
        site_ref = "8" * 24
        self.client._site_ids_by_ref[site_ref] = "site-config-limit"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"errorCode": 0}):
            missing = self.client.read_site_hotspot_voucher_group_config_limit(site_ref)
        self.assertEqual(missing["source_state"], "result_missing")
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={
                    "errorCode": 0, "result": None}):
            null = self.client.read_site_hotspot_voucher_group_config_limit(site_ref)
        self.assertEqual(null["source_state"], "result_null")
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={
                    "errorCode": -33000, "result": []}):
            with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                self.client.read_site_hotspot_voucher_group_config_limit(site_ref)
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={
                    "errorCode": False, "result": []}):
            with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                self.client.read_site_hotspot_voucher_group_config_limit(site_ref)

    def test_voucher_duration_distribution_preserves_missing_and_null_result_states(self):
        site_ref = "d" * 24
        self.client._site_ids_by_ref[site_ref] = "site-duration"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"errorCode": 0}):
            missing = self.client.read_site_hotspot_voucher_history_duration_distribution_coverage(
                site_ref)
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={
                    "errorCode": 0, "result": None}):
            null = self.client.read_site_hotspot_voucher_history_duration_distribution_coverage(
                site_ref)
        self.assertEqual(missing["source_state"], "result_missing")
        self.assertEqual(null["source_state"], "result_null")

    def test_site_lan_network_interface_read_redacts_values_and_allows_type_zero(self):
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        row = {"id": "private-id", "name": "Private network", "purpose": 1,
               "interfaceIds": ["private-port"], "vlanType": 0, "vlan": 120,
               "application": 0, "gatewaySubnet": "192.0.2.1/24",
               "igmpSnoopEnable": True}
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": {
                    "data": [row]}}) as request:
            result = self.client.read_site_lan_network_interface_summary(site_ref, 0)
        self.assertEqual(result["interface_vlan_type_counts"]["single"], 1)
        for secret in ("private-id", "Private network", "private-port", "192.0.2.1", "120"):
            self.assertNotIn(secret, json.dumps(result))
        self.assertIn("/lan-networks/interface?type=0", request.call_args.args[1])
        with self.assertRaises(OpenApiError):
            self.client.read_site_lan_network_interface_summary(site_ref, 1)

    def test_ssid_client_count_binds_selected_site_and_uses_flat_query_fields(self) -> None:
        site_ref, ssid_ref = "a" * 24, "b" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        self.client._ssid_ids_by_site_ref[site_ref] = {ssid_ref: "ssid-1"}
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": {
                    "totalRows": 2, "currentPage": 1, "currentSize": 2,
                    "data": [{"mac": "00:11:22:33:44:55", "name": "private"},
                             {"id": "secret"}]}}) as request:
            result = self.client.read_site_ssid_client_count_summary(site_ref, ssid_ref)
        self.assertEqual(result["client_count"], 2)
        self.assertTrue(result["coverage_complete"])
        self.assertNotIn("private", json.dumps(result))
        url = request.call_args.args[1]
        self.assertIn("/clientList/ssid-1?page=1&pageSize=100", url)
        self.client._site_ids_by_ref["c" * 24] = "site-2"
        with patch.object(self.client, "list_ssids", return_value={"items": []}):
            with self.assertRaises(OpenApiError):
                self.client.read_site_ssid_client_count_summary("c" * 24, ssid_ref)

    def test_site_remote_logging_read_redacts_destination_values(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": {
                    "remoteLog": {"enable": True, "host": "logs.example.invalid",
                                  "port": 6514, "moreClientLog": True, "resource": 2}}}) as request:
            result = self.client.read_site_remote_logging_summary(site_ref)
        self.assertTrue(result["enabled"])
        self.assertTrue(result["client_logs_enabled"])
        self.assertEqual(result["resource_source"], "override")
        self.assertTrue(result["destination_host_configured"])
        self.assertTrue(result["destination_port_configured"])
        self.assertNotIn("logs.example.invalid", json.dumps(result))
        self.assertNotIn("6514", json.dumps(result))
        self.assertIn("/sites/site-1/remote-logging", request.call_args.args[1])

    def test_controller_upgrade_log_summary_reads_one_redacted_page(self) -> None:
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": {
                    "totalRows": 1, "currentPage": 1, "currentSize": 1,
                    "data": [{"id": "private", "siteNames": ["private-site"],
                              "operator": "operator", "currentVersion": ["1.0"],
                              "targetVersion": "2.0", "upgradeTime": "2026-01-01",
                              "rollbacked": False, "failedDeviceNum": 0}]}}) as request:
            result = self.client.read_controller_upgrade_log_summary()
        self.assertEqual(result["rollbacked_counts"], {"true": 0, "false": 1})
        self.assertTrue(result["coverage_complete"])
        for secret in ("private", "private-site", "operator", "1.0", "2.0", "2026-01-01"):
            self.assertNotIn(secret, json.dumps(result))
        self.assertTrue(request.call_args.args[1].endswith("/upgrade/overview/logs?page=1&pageSize=100"))

    def test_controller_upgrade_log_inventory_returns_only_opaque_refs(self) -> None:
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"errorCode": 0,
                    "msg": "", "result": {"totalRows": 1, "currentPage": 1,
                    "currentSize": 1, "data": [{"id": "upgrade-secret",
                    "targetVersion": "private-version"}]}}) as request:
            result = self.client.read_controller_upgrade_log_inventory(1, 100)
        self.assertEqual(result["selectable_log_count"], 1)
        self.assertEqual(len(result["upgrade_log_refs"][0]), 24)
        self.assertNotIn("upgrade-secret", json.dumps(result))
        self.assertNotIn("private-version", json.dumps(result))
        self.assertIn("page=1&pageSize=100", request.call_args.args[1])

    def test_controller_upgrade_log_paths_allow_only_bound_paged_gets(self) -> None:
        allowed_paths = [
            "/openapi/v1/controller_1/upgrade/overview/logs?page=1&pageSize=100",
            ("/openapi/v1/controller_1/logs/upgrade-log-1/upgrade/overview/"
             "failed-devices?page=10&pageSize=100"),
        ]
        rejected_paths = [
            "/openapi/v1/other-controller/upgrade/overview/logs?page=1&pageSize=100",
            "/openapi/v1/controller_1/upgrade/overview/logs?page=11&pageSize=100",
            "/openapi/v1/controller_1/upgrade/overview/logs?page=1&pageSize=101",
            ("/openapi/v1/other-controller/logs/upgrade-log-1/upgrade/overview/"
             "failed-devices?page=1&pageSize=100"),
            ("/openapi/v1/controller_1/logs/upgrade-log-1/upgrade/overview/"
             "failed-devices?page=11&pageSize=100"),
            ("/openapi/v1/controller_1/logs/upgrade-log-1/upgrade/overview/"
             "failed-devices?page=1&pageSize=101"),
            ("/openapi/v1/controller_1/logs/../upgrade/overview/failed-devices"
             "?page=1&pageSize=100"),
        ]
        with patch.object(self.client, "_connection",
                          side_effect=OpenApiError("connection_reached")):
            for path in allowed_paths:
                with self.subTest(path_kind="allowed"), self.assertRaisesRegex(
                        OpenApiError, "connection_reached"):
                    self.client._request_json("GET", path, token="token")
            for path in rejected_paths:
                with self.subTest(path_kind="rejected"), self.assertRaisesRegex(
                        OpenApiError, "openapi_path_rejected"):
                    self.client._request_json("GET", path, token="token")

    def test_documented_read_path_guards_bind_paths_and_queries(self) -> None:
        allowed_paths = [
            ("/openapi/v1/controller_1/sites/site-1/routing/static-routings"
             "?page=1&pageSize=100"),
            ("/openapi/v1/controller_1/sites/site-1/setting/vpn/stats/server"
             "?page=1&pageSize=2&filters.vpnType=5"),
            ("/openapi/v2/controller_1/sites/site-1/lan-networks/interface?type=0"),
            ("/openapi/v1/controller_1/sites/site-1/grid/bridge-devices/pending"
             "?page=1&pageSize=100"),
            ("/openapi/v1/controller_1/sites/site-1/qos/gateway/bwcs"
             "?page=10&pageSize=200"),
            "/openapi/v1/controller_1/sites/site-1/qos/gateway/wans",
            ("/openapi/v1/controller_1/sites/site-1/aps/00:11:22:33:44:55/"
             "full-channel-detect/grid/interference?page=1&pageSize=100"),
            "/openapi/v1/controller_1/upgrade/overview/try-beta/channel",
        ]
        rejected_paths = [
            ("/openapi/v1/other-controller/sites/site-1/routing/static-routings"
             "?page=1&pageSize=100"),
            ("/openapi/v1/controller_1/sites/../routing/static-routings"
             "?page=1&pageSize=100"),
            ("/openapi/v1/controller_1/sites/site-1/setting/vpn/stats/server"
             "?page=1&pageSize=100&filters.vpnType=6"),
            ("/openapi/v1/controller_1/sites/site-1/routing/static-routings"
             "?page=21&pageSize=100"),
            ("/openapi/v1/controller_1/sites/site-1/routing/static-routings"
             "?page=1&pageSize=201"),
            ("/openapi/v1/controller_1/sites/site-1/routing/static-routings"
             "?page=1&page=2&pageSize=100"),
            ("/openapi/v1/controller_1/sites/site-1/beacon-control?unexpected=1"),
        ]
        with patch.object(self.client, "_connection",
                          side_effect=OpenApiError("connection_reached")):
            for path in allowed_paths:
                with self.subTest(path_kind="allowed"), self.assertRaisesRegex(
                        OpenApiError, "connection_reached"):
                    self.client._request_json("GET", path, token="token")
            for path in rejected_paths:
                with self.subTest(path_kind="rejected"), self.assertRaisesRegex(
                        OpenApiError, "openapi_path_rejected"):
                    self.client._request_json("GET", path, token="token")

    def test_controller_upgrade_failed_devices_refreshes_selector_and_redacts_rows(self) -> None:
        ref = self.client._opaque_ref("firmware-upgrade-log", "upgrade-secret")
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=[
                    {"errorCode": 0, "msg": "", "result": {
                        "totalRows": 1, "currentPage": 1, "currentSize": 1,
                        "data": [{"id": "upgrade-secret"}]}},
                    {"errorCode": 0, "msg": "", "result": {
                        "totalRows": 2, "currentPage": 1, "currentSize": 2,
                        "data": [{"type": "gateway", "mac": "00:11:22:33:44:55",
                                  "deviceName": "private-device", "siteName": "private-site",
                                  "currentVersion": "private-version"},
                                 {"type": "switch"}]}}]) as request:
            result = self.client.read_controller_upgrade_failed_devices_summary(ref)
        self.assertEqual(result["device_type_counts"],
                         {"gateway": 1, "switch": 1, "ap": 0, "unknown": 0})
        self.assertEqual(result["failed_device_count"], 2)
        for secret in ("upgrade-secret", "00:11:22:33:44:55", "private-device",
                       "private-site", "private-version"):
            self.assertNotIn(secret, json.dumps(result))
        self.assertEqual(request.call_count, 2)
        self.assertIn("upgrade-secret", request.call_args_list[1].args[1])

    def test_controller_upgrade_failed_devices_rejects_ambiguous_fresh_selector(self) -> None:
        ref = self.client._opaque_ref("firmware-upgrade-log", "upgrade-secret")
        rows = [{"id": "upgrade-secret"}, {"id": "upgrade-secret"}]
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"errorCode": 0,
                    "msg": "", "result": {"totalRows": 2, "currentPage": 1,
                    "currentSize": 2, "data": rows}}) as request:
            with self.assertRaisesRegex(OpenApiError, "upgrade_log_ref_unknown"):
                self.client.read_controller_upgrade_failed_devices_summary(ref)
        self.assertEqual(request.call_count, 1)

    def test_stack_cable_test_logs_refresh_stack_binding_and_redact_ports_and_time(self) -> None:
        site_ref, stack_id = "a" * 24, "stack-one"
        self.client._site_ids_by_ref[site_ref] = "site-1"
        stack_ref = self.client._opaque_ref("stack", "site-1:" + stack_id)
        logs = [{"type": 1, "timeStamp": 123456789,
                 "testPortList": [], "completePortList": [{"port": 7,
                 "standardPort": 107}], "cancelPortList": [], "timeoutPortList": []}]
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=[
                    {"errorCode": 0, "result": {"totalRows": 1, "currentPage": 1,
                     "currentSize": 1, "data": [{"id": stack_id}]}},
                    {"errorCode": 0, "result": logs}]) as request:
            result = self.client.read_site_stack_cable_test_log_summary(site_ref, stack_ref)
        self.assertEqual(result["port_entry_counts"]["completed_port_entries"], 1)
        self.assertEqual(result["log_type_counts"]["completed"], 1)
        for secret in ("stack-one", "123456789", '"port":', "107"):
            self.assertNotIn(secret, json.dumps(result))
        self.assertIn("/sites/site-1/stacks", request.call_args_list[0].args[1])
        self.assertIn("/cable-test/stacks/stack-one/logs", request.call_args_list[1].args[1])

    def test_site_poe_schedule_summary_reads_each_fixed_site_feed(self) -> None:
        site_ref = "a" * 24
        switch_ref = "b" * 24
        mac = "aa:bb:cc:dd:ee:ff"
        self.client._site_ids_by_ref[site_ref] = "site-1"
        self.client._switch_macs_by_site_ref[site_ref] = {switch_ref: mac}
        with (patch.object(self.client, "list_devices", return_value={
                  "items": [{"device_ref": switch_ref, "device_type": "switch"}]}),
              patch.object(self.client, "_access_token", return_value="token"),
              patch.object(self.client, "_request_json", side_effect=[
                  {"result": [{"mac": mac, "poePort": {"poePortIds": [1]}}]},
                  {"result": [{"mac": mac, "totalPowerUsed": 1, "totalPower": 10}]},
                  {"result": [{"profileId": "profile"}]},
              ]) as request,
              patch.object(self.client, "_read_pages", side_effect=[
                  [{"status": True, "turnOnTime": "profile", "poePortsMap": {mac: [1]}}],
                  [{"switchMac": mac, "port": 1, "supportPoe": True,
                    "poeDisplayType": 1, "poe": 1, "poeStatus": 1,
                    "power": 1, "voltage": 52, "current": 0.1}],
              ]) as pages):
            result = self.client.read_site_poe_schedule_summary(site_ref)
        self.assertEqual(result["data"]["switches"][0]["power_budget"]["available_watts"], 9)
        self.assertEqual(request.call_count, 3)
        paths = [call.args[1] for call in request.call_args_list]
        self.assertEqual(paths, [
            "/openapi/v1/controller_1/sites/site-1/poe-ports",
            "/openapi/v1/controller_1/sites/site-1/dashboard/poe-usage",
            "/openapi/v1/controller_1/sites/site-1/time-range-profiles",
        ])
        self.assertEqual(pages.call_count, 2)

    def test_site_reboot_schedule_summary_refreshes_inventory_and_uses_fixed_route(self) -> None:
        site_ref = "a" * 24
        device_ref = "b" * 24
        mac = "aa:bb:cc:dd:ee:ff"
        self.client._site_ids_by_ref[site_ref] = "site-1"
        self.client._device_macs_by_site_ref[site_ref] = {device_ref: mac}
        payload = {"result": [{"status": True, "deviceMacs": [mac],
                              "time": {"timingType": 1, "hour": 4, "minute": 0}}]}
        with (patch.object(self.client, "list_devices", return_value={"items": []}) as inventory,
              patch.object(self.client, "_access_token", return_value="token"),
              patch.object(self.client, "_request_json", return_value=payload) as request):
            result = self.client.read_site_reboot_schedule_summary(site_ref)
        inventory.assert_called_once_with(site_ref)
        request.assert_called_once_with(
            "GET", "/openapi/v1/controller_1/sites/site-1/reboot-schedules", token="token")
        self.assertEqual(result["resource"], "site_reboot_schedule_summary")
        self.assertEqual(result["schedule_rows"][0][6], [device_ref])

    def test_site_upgrade_schedule_inventory_uses_fixed_site_route_without_inventory(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        payload = {"result": [{"name": "private-name", "status": True,
                               "deviceMacs": ["private-mac"], "type": 1}]}
        with (patch.object(self.client, "_access_token", return_value="token"),
              patch.object(self.client, "_request_json", return_value=payload) as request):
            result = self.client.read_site_upgrade_schedule_inventory_coverage(site_ref)
        request.assert_called_once_with(
            "GET", "/openapi/v1/controller_1/sites/site-1/upgrade-schedules", token="token")
        self.assertEqual(result["resource"], "site_upgrade_schedule_inventory_coverage")
        self.assertEqual(result["row_count"], 1)
        self.assertFalse(result["partial"])
        self.assertNotIn("private-name", repr(result))
        self.assertNotIn("private-mac", repr(result))

    def test_site_upgrade_schedule_inventory_distinguishes_missing_null_and_empty(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        path = "/openapi/v1/controller_1/sites/site-1/upgrade-schedules"
        for payload in ({"errorCode": 0}, {"errorCode": 0, "result": None},
                        {"errorCode": 0, "result": []}):
            with self.subTest(payload=payload):
                connection = self.respond(payload)
                with (patch.object(self.client, "_access_token", return_value="token"),
                      patch.object(self.client, "_connection", return_value=connection)):
                    if "result" not in payload:
                        result = self.client.read_site_upgrade_schedule_inventory_coverage(site_ref)
                        self.assertEqual(result["status"], "partial")
                        self.assertEqual(result["result_state"], "missing")
                        self.assertIsNone(result["row_count"])
                        self.assertTrue(result["partial"])
                    elif payload["result"] is None:
                        with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                            self.client.read_site_upgrade_schedule_inventory_coverage(site_ref)
                    else:
                        result = self.client.read_site_upgrade_schedule_inventory_coverage(site_ref)
                        self.assertEqual(result["status"], "ok")
                        self.assertEqual(result["row_count"], 0)
                        self.assertFalse(result["partial"])
                self.assertEqual([call[:2] for call in connection.calls], [("GET", path)])

    def test_site_upgrade_schedule_inventory_passes_real_request_json_allowlist(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        self.respond({"errorCode": 0, "result": [
            {"name": "private-name", "status": True,
             "deviceMacs": ["private-mac"], "type": 1},
        ]})
        with (patch.object(self.client, "_access_token", return_value="token"),
              patch.object(self.client, "_connection",
                           return_value=self.connections[-1]) as connection):
            result = self.client.read_site_upgrade_schedule_inventory_coverage(site_ref)

        connection.assert_called_once_with()
        self.assertEqual(self.connections[-1].calls[0][:2], (
            "GET", "/openapi/v1/controller_1/sites/site-1/upgrade-schedules"))
        self.assertEqual(result["row_count"], 1)
        self.assertFalse(result["partial"])
        self.assertNotIn("private-name", json.dumps(result))
        self.assertNotIn("private-mac", json.dumps(result))

    def test_site_ip_mac_binding_general_uses_fixed_site_path_and_redacts_values(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        connection = self.respond({"errorCode": 0, "result": {
            "enable": True, "lanIds": ["private-lan-id"],
            "wanIds": ["private-wan-id"], "imbPass": False,
            "garp": True, "interval": 9876,
        }})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection) as connect:
            result = self.client.read_site_ip_mac_binding_general_summary(site_ref)
        connect.assert_called_once_with()
        self.assertEqual(connection.calls[0][:2], (
            "GET", "/openapi/v1/controller_1/sites/site-1/ip-mac-bind"))
        self.assertEqual(result["data"], {"binding_enabled": True})
        self.assertFalse(result["partial"])
        self.assertNotIn("private-lan-id", json.dumps(result))
        self.assertNotIn("private-wan-id", json.dumps(result))
        self.assertNotIn("9876", json.dumps(result))

    def test_site_ip_mac_binding_general_requires_fresh_site_binding(self) -> None:
        with patch.object(self.client, "_access_token") as token, \
                patch.object(self.client, "_request_json") as request:
            with self.assertRaisesRegex(OpenApiError, "site_ref_unknown"):
                self.client.read_site_ip_mac_binding_general_summary("b" * 24)
        token.assert_not_called()
        request.assert_not_called()

    def test_site_ip_mac_binding_general_rejects_nonexact_paths(self) -> None:
        base = "/openapi/v1/controller_1/sites/site-1/ip-mac-bind"
        rejected = (
            ("GET", base + "?page=1"),
            ("GET", base.replace("controller_1", "controller_2")),
            ("POST", base),
            ("GET", base + "s"),
            ("GET", base + "/extra"),
        )
        with patch.object(self.client, "_connection") as connect:
            for method, path in rejected:
                with self.subTest(method=method, path=path):
                    with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                        self.client._request_json(method, path, token="token")
        connect.assert_not_called()

    def test_site_ip_mac_binding_inventory_uses_fixed_first_page_and_redacts_rows(self) -> None:
        site_ref = "c" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        connection = self.respond({"errorCode": 0, "result": {
            "totalRows": 9999, "currentPage": 1, "currentSize": 1,
            "data": [{
                "description": "private-description", "mac": "private-mac",
                "ip": "private-ip", "status": True, "interfaceType": 1,
                "interfaceId": "private-interface", "exportToDhcpReservation": False,
                "supportExport": True, "enableExportToDhcpReservation": False,
            }],
        }})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection) as connect:
            result = self.client.read_site_ip_mac_binding_inventory_coverage(site_ref)
        connect.assert_called_once_with()
        self.assertEqual(connection.calls[0][:2], (
            "GET", "/openapi/v1/controller_1/sites/site-1/ip-mac-binds?page=1&pageSize=100"))
        self.assertEqual(result["row_count"], 1)
        self.assertFalse(result["partial"])
        self.assertFalse(result["row_values_returned"])
        encoded = json.dumps(result, sort_keys=True)
        for value in ("private-description", "private-mac", "private-ip", "private-interface", "9999"):
            self.assertNotIn(value, encoded)

    def test_site_ip_mac_binding_inventory_requires_fresh_site_and_exact_paging_path(self) -> None:
        with patch.object(self.client, "_access_token") as token, \
                patch.object(self.client, "_request_json") as request:
            with self.assertRaisesRegex(OpenApiError, "site_ref_unknown"):
                self.client.read_site_ip_mac_binding_inventory_coverage("d" * 24)
        token.assert_not_called()
        request.assert_not_called()
        base = "/openapi/v1/controller_1/sites/site-1/ip-mac-binds"
        rejected = (
            ("GET", base),
            ("GET", base + "?page=2&pageSize=100"),
            ("GET", base + "?page=1&pageSize=1000"),
            ("GET", base + "?pageSize=100&page=1"),
            ("GET", base + "?page=1&pageSize=100&filter=x"),
            ("GET", base.replace("controller_1", "controller_2") + "?page=1&pageSize=100"),
            ("POST", base + "?page=1&pageSize=100"),
            ("GET", base + "s?page=1&pageSize=100"),
            ("GET", base + "/extra?page=1&pageSize=100"),
        )
        with patch.object(self.client, "_connection") as connect:
            for method, path in rejected:
                with self.subTest(method=method, path=path):
                    with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                        self.client._request_json(method, path, token="token")
        connect.assert_not_called()

    def test_site_ip_mac_binding_inventory_distinguishes_missing_result_and_bad_code(self) -> None:
        site_ref = "e" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"errorCode": 0}):
            missing = self.client.read_site_ip_mac_binding_inventory_coverage(site_ref)
        self.assertEqual(missing["source_state"], "result_missing")
        self.assertIsNone(missing["row_count"])
        self.assertTrue(missing["partial"])
        for payload in (
                {"errorCode": True, "result": {"data": []}},
                {"errorCode": "0", "result": {"data": []}},
                {"result": {"data": []}}):
            with self.subTest(error_code_type=type(payload.get("errorCode"))):
                with patch.object(self.client, "_access_token", return_value="token"), \
                        patch.object(self.client, "_request_json", return_value=payload):
                    with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                        self.client.read_site_ip_mac_binding_inventory_coverage(site_ref)

    def test_site_mac_filter_allow_and_deny_use_distinct_fixed_first_pages_and_redact(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        for kind, method in (
                ("allow", self.client.read_site_mac_filter_allow_inventory_coverage),
                ("deny", self.client.read_site_mac_filter_deny_inventory_coverage)):
            path = (f"/openapi/v1/controller_1/sites/site-1/mac-filters/{kind}"
                    "?page=1&pageSize=100")
            for shape, payload, expected_partial in (
                    ("empty", {"data": []}, False),
                    ("filled", {"totalRows": 1, "currentPage": 1, "currentSize": 1,
                     "data": [{"id": "marker-id", "name": "marker-name",
                               "filterMode": 0, "type": 0,
                               "macAddresses": [{"macAddress": "marker-mac",
                                                 "name": "marker-address-name"}],
                               "macGroupIds": ["marker-group-id"]}]}, False),
                    ("partial", {"data": [{"name": "marker-name", "filterMode": None,
                                             "macAddresses": "marker-invalid-container"}]}, True),
                    ("malformed_row", {"data": [None]}, True)):
                with self.subTest(kind=kind, shape=shape):
                    connection = self.respond({"errorCode": 0, "result": payload})
                    with patch.object(self.client, "_access_token", return_value="token"), \
                            patch.object(self.client, "_connection", return_value=connection):
                        result = method(site_ref)
                    self.assertEqual(connection.calls[0][:2], ("GET", path))
                    self.assertEqual(result["resource"],
                                     f"site_mac_filter_{kind}_inventory_coverage")
                    self.assertNotIn("site_ref", result)
                    self.assertEqual(result["row_count"], len(payload.get("data", [])))
                    self.assertEqual(result["partial"], expected_partial)
                    self.assertFalse(result["row_values_returned"])
                    encoded = json.dumps(result, sort_keys=True)
                    for private in ("marker-id", "marker-name", "marker-mac",
                                    "marker-address-name", "marker-group-id",
                                    "marker-invalid-container"):
                        self.assertNotIn(private, encoded)

            bad = self.respond({"errorCode": 0, "result": {"data": "marker"}})
            with patch.object(self.client, "_access_token", return_value="token"), \
                    patch.object(self.client, "_connection", return_value=bad):
                with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                    method(site_ref)

    def test_site_mac_filter_allow_and_deny_reject_nonfixed_paths(self) -> None:
        base = "/openapi/v1/controller_1/sites/site-1/mac-filters/{}"
        with patch.object(self.client, "_connection") as connect:
            for kind in ("allow", "deny"):
                fixed = base.format(kind) + "?page=1&pageSize=100"
                invalid = (
                    base.format(kind),
                    base.format(kind) + "?page=2&pageSize=100",
                    base.format(kind) + "?page=1&pageSize=101",
                    base.format(kind) + "?pageSize=100&page=1",
                    fixed + "&filter=private",
                    fixed.replace("controller_1", "controller_2"),
                    fixed + "/extra",
                )
                for path in invalid:
                    with self.subTest(kind=kind, path=path):
                        with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                            self.client._request_json("GET", path, token="token")
                with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                    self.client._request_json("POST", fixed, token="token")
        connect.assert_not_called()

        with patch.object(self.client, "_access_token") as token, \
                patch.object(self.client, "_request_json") as request:
            with self.assertRaisesRegex(OpenApiError, "site_ref_unknown"):
                self.client.read_site_mac_filter_allow_inventory_coverage("b" * 24)
        token.assert_not_called()
        request.assert_not_called()

    def test_site_one_to_one_nat_inventory_is_fixed_first_page_and_redacted(self) -> None:
        site_ref = "f" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        row = {"id": "marker-id", "name": "marker-name", "status": True,
               "interfaceIds": ["marker-interface"], "internalIp": "marker-internal-ip",
               "externalIp": "marker-external-ip", "dmz": False,
               "description": "marker-description"}
        path = ("/openapi/v1/controller_1/sites/site-1/nat/one-to-one-nat"
                "?page=1&pageSize=100")
        for result, expected_partial in (({"data": []}, False),
                ({"totalRows": 1, "currentPage": 1, "currentSize": 1,
                  "supportGeneralDialingTypeWan": True, "data": [row]}, False),
                ({"data": [{"name": "marker-name", "status": None,
                            "interfaceIds": "marker-invalid-interfaces"}]}, True)):
            connection = self.respond({"errorCode": 0, "result": result})
            with patch.object(self.client, "_access_token", return_value="token"), \
                    patch.object(self.client, "_connection", return_value=connection):
                output = self.client.read_site_one_to_one_nat_inventory_coverage(site_ref)
            self.assertEqual(connection.calls[0][:2], ("GET", path))
            self.assertEqual(output["resource"], "site_one_to_one_nat_inventory_coverage")
            self.assertNotIn("site_ref", output)
            self.assertEqual(output["partial"], expected_partial)
            self.assertFalse(output["row_values_returned"])
            encoded = json.dumps(output, sort_keys=True)
            for marker in ("marker-id", "marker-name", "marker-interface", "marker-internal-ip",
                           "marker-external-ip", "marker-description", "marker-invalid-interfaces"):
                self.assertNotIn(marker, encoded)

        invalid_envelopes = (
            ({"errorCode": 0, "result": {"data": "marker"}}, "openapi_response_invalid"),
            ({"errorCode": True, "result": {"data": []}}, "openapi_rejected"),
            ({"errorCode": -1, "result": {"data": []}}, "openapi_rejected"),
        )
        for payload, expected_error in invalid_envelopes:
            connection = self.respond(payload)
            with patch.object(self.client, "_access_token", return_value="token"), \
                    patch.object(self.client, "_connection", return_value=connection):
                with self.assertRaisesRegex(OpenApiError, expected_error):
                    self.client.read_site_one_to_one_nat_inventory_coverage(site_ref)

    def test_site_one_to_one_nat_inventory_rejects_nonfixed_paths(self) -> None:
        base = "/openapi/v1/controller_1/sites/site-1/nat/one-to-one-nat"
        fixed = base + "?page=1&pageSize=100"
        invalid = (base, base + "?page=2&pageSize=100", base + "?page=1&pageSize=101",
                   base + "?pageSize=100&page=1", fixed + "&filter=x",
                   fixed.replace("controller_1", "controller_2"), fixed + "/extra")
        with patch.object(self.client, "_connection") as connect:
            for path in invalid:
                with self.subTest(path=path):
                    with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                        self.client._request_json("GET", path, token="token")
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json("POST", fixed, token="token")
        connect.assert_not_called()

    def test_site_past_connection_inventory_uses_one_fixed_first_page_and_redacts_values(self) -> None:
        site_ref = "f" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        row = {
            "id": "marker-id", "mac": "marker-mac", "download": 5,
            "upload": 6, "duration": 7, "firstSeen": 8, "lastSeen": 9,
            "name": "marker-name", "ssid": "marker-ssid", "port": 1,
            "guest": True, "deviceName": "marker-device", "associationTime": 2,
            "ip": "marker-ip", "ipv6List": ["marker-ipv6"],
            "authInfo": [{"info": "marker-auth"}],
        }
        connection = self.respond({"errorCode": 0, "result": {
            "totalRows": 999, "currentPage": 1, "currentSize": 1, "data": [row]}})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection) as connect:
            result = self.client.read_site_past_connection_inventory_coverage(site_ref)
        connect.assert_called_once_with()
        self.assertEqual(connection.calls[0][:2], (
            "GET", "/openapi/v1/controller_1/sites/site-1/insight/past-connection?page=1&pageSize=100"))
        self.assertEqual(result["row_count"], 1)
        self.assertFalse(result["partial"])
        encoded = json.dumps(result, sort_keys=True)
        for marker in ("marker-id", "marker-mac", "marker-name", "marker-ssid",
                       "marker-device", "marker-ip", "marker-ipv6", "marker-auth", '"download": 5'):
            self.assertNotIn(marker, encoded)

    def test_site_past_connection_inventory_rejects_nonfixed_paths_and_preserves_partial_shapes(self) -> None:
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={
                    "errorCode": 0, "result": {"data": [{"guest": None}]}}) as request:
            site_ref = "a" * 24
            self.client._site_ids_by_ref[site_ref] = "site-1"
            projected = self.client.read_site_past_connection_inventory_coverage(site_ref)
        self.assertTrue(projected["partial"])
        self.assertEqual(projected["row_field_coverage"]["guest"]["null"], 1)
        self.assertIn("page=1&pageSize=100", request.call_args.args[1])
        base = "/openapi/v1/controller_1/sites/site-1/insight/past-connection"
        rejected = (
            ("GET", base),
            ("GET", base + "?page=2&pageSize=100"),
            ("GET", base + "?page=1&pageSize=100&searchKey=x"),
            ("GET", base + "?pageSize=100&page=1"),
            ("GET", base.replace("controller_1", "controller_2") + "?page=1&pageSize=100"),
            ("POST", base + "?page=1&pageSize=100"),
            ("GET", base + "/extra?page=1&pageSize=100"),
        )
        with patch.object(self.client, "_connection") as connect:
            for method, path in rejected:
                with self.subTest(method=method, path=path):
                    with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                        self.client._request_json(method, path, token="token")
        connect.assert_not_called()

    def test_site_past_connection_inventory_requires_strict_success_code_and_valid_grid(self) -> None:
        site_ref = "b" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        for payload in (
                {"errorCode": True, "result": {"data": []}},
                {"errorCode": "0", "result": {"data": []}},
                {"errorCode": 0, "result": {"data": [{}] * 101}},
                {"errorCode": 0, "result": {"data": {"hidden": "value"}}}):
            with self.subTest(payload_shape=type(payload.get("errorCode"))):
                with patch.object(self.client, "_access_token", return_value="token"), \
                        patch.object(self.client, "_request_json", return_value=payload):
                    with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                        self.client.read_site_past_connection_inventory_coverage(site_ref)

    def test_site_network_report_tab_inventory_uses_fixed_get_and_redacts_metadata(self) -> None:
        site_ref = "c" * 24
        self.client._site_ids_by_ref[site_ref] = "site-report"
        row = {
            "tabId": "private-tab-id", "name": "private-tab-name",
            "cards": ["private-card"], "cardGroupList": [{"id": "private-group-id"}],
            "type": 1, "status": 1, "rank": 8,
            "defaultKey": "private-default-key", "defaultTab": "private-default-tab",
            "cancelCards": ["private-cancel-card"],
        }
        connection = self.respond({"errorCode": 0, "result": [row]})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection) as connect:
            result = self.client.read_site_network_report_tab_inventory_coverage(site_ref)
        connect.assert_called_once_with()
        self.assertEqual(connection.calls[0][:2], (
            "GET", "/openapi/v1/controller_1/sites/site-report/report/allTabs"))
        self.assertEqual(result["resource"], "site_network_report_tab_inventory_coverage")
        self.assertEqual(result["row_count"], 1)
        self.assertFalse(result["partial"])
        self.assertEqual(result["field_coverage"]["cardGroupList"]["type_valid"], 1)
        encoded = json.dumps(result, sort_keys=True)
        for marker in ("private-tab-id", "private-tab-name", "private-card",
                       "private-group-id", "private-default-key", "private-default-tab",
                       "private-cancel-card", '"status": 1', '"rank": 8'):
            self.assertNotIn(marker, encoded)

    def test_site_network_report_tab_inventory_handles_empty_partial_and_bad_shapes(self) -> None:
        site_ref = "d" * 24
        self.client._site_ids_by_ref[site_ref] = "site-report"
        payloads = (
            ({"errorCode": 0}, "result_missing", None, True),
            ({"errorCode": 0, "result": None}, "result_null", None, True),
            ({"errorCode": 0, "result": []}, "list", 0, False),
            ({"errorCode": 0, "result": [{"type": None, "name": "private-name"}]},
             "list", 1, True),
            ({"errorCode": 0, "result": {"private-object-key": "private-object-value"}},
             "unmapped_result_object", None, True),
            ({"errorCode": 0, "result": {}}, "unmapped_result_object", None, True),
        )
        for payload, state, count, partial in payloads:
            with self.subTest(state=state, count=count):
                connection = self.respond(payload)
                with patch.object(self.client, "_access_token", return_value="token"), \
                        patch.object(self.client, "_connection", return_value=connection):
                    result = self.client.read_site_network_report_tab_inventory_coverage(site_ref)
                self.assertEqual(result["source_state"], state)
                self.assertEqual(result["row_count"], count)
                self.assertEqual(result["partial"], partial)
                self.assertEqual(connection.calls[0][:2], (
                    "GET", "/openapi/v1/controller_1/sites/site-report/report/allTabs"))
                self.assertNotIn("private-name", json.dumps(result))
        for payload in ({"errorCode": True, "result": []},
                        {"errorCode": 0, "result": "private-string"},
                        {"errorCode": 0, "result": [{}] * 101}):
            with self.subTest(payload_shape=type(payload.get("result"))):
                with patch.object(self.client, "_access_token", return_value="token"), \
                        patch.object(self.client, "_request_json", return_value=payload):
                    with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                        self.client.read_site_network_report_tab_inventory_coverage(site_ref)

    def test_site_network_wizard_default_network_uses_fixed_get_and_redacts_values(self) -> None:
        site_ref = "1" * 24
        self.client._site_ids_by_ref[site_ref] = "site-wizard-default"
        connection = self.respond({"errorCode": 0, "result": {
            "name": "private-network-name", "purpose": 1,
            "igmpSnoopEnable": True, "gatewaySubnet": "private-subnet",
            "dhcpSettingsVO": {"priDns": "private-dns"}}})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection) as connect:
            result = self.client.read_site_network_wizard_default_network_coverage(site_ref)
        connect.assert_called_once_with()
        self.assertEqual(connection.calls[0][:2], (
            "GET", "/openapi/v1/controller_1/sites/site-wizard-default/"
            "quick-action/network-wizard/default-network"))
        self.assertEqual(result["source_state"], "object")
        self.assertFalse(result["partial"])
        self.assertEqual(result["field_coverage"]["igmpSnoopEnable"]["type_valid"], 1)
        encoded = json.dumps(result, sort_keys=True)
        for marker in ("private-network-name", '"purpose": 1',
                       '"igmpSnoopEnable": true', "private-subnet", "private-dns",
                       "gatewaySubnet", "dhcpSettingsVO"):
            self.assertNotIn(marker, encoded)

    def test_site_network_wizard_default_network_partial_and_invalid_shapes(self) -> None:
        site_ref = "2" * 24
        self.client._site_ids_by_ref[site_ref] = "site-wizard-default"
        payloads = (
            ({"errorCode": 0}, "result_missing", True),
            ({"errorCode": 0, "result": None}, "result_null", True),
            ({"errorCode": 0, "result": {"name": "private"}}, "object", True),
            ({"errorCode": 0, "result": {"name": None, "purpose": True,
                                          "igmpSnoopEnable": 1}}, "object", True),
        )
        for payload, state, partial in payloads:
            with self.subTest(state=state):
                connection = self.respond(payload)
                with patch.object(self.client, "_access_token", return_value="token"), \
                        patch.object(self.client, "_connection", return_value=connection):
                    result = self.client.read_site_network_wizard_default_network_coverage(site_ref)
                self.assertEqual(result["source_state"], state)
                self.assertTrue(result["partial"] is partial)
                self.assertNotIn("private", json.dumps(result))
        for payload in ({"errorCode": True, "result": {}},
                        {"errorCode": 0, "result": []},
                        {"errorCode": 0, "result": "private"},
                        {"errorCode": -1, "result": {}}):
            with self.subTest(payload_shape=type(payload.get("result"))):
                with patch.object(self.client, "_access_token", return_value="token"), \
                        patch.object(self.client, "_request_json", return_value=payload):
                    with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                        self.client.read_site_network_wizard_default_network_coverage(site_ref)

    def test_site_network_wizard_default_network_allowlist_is_exact(self) -> None:
        base = ("/openapi/v1/controller_1/sites/site-wizard-default/"
                "quick-action/network-wizard/default-network")
        rejected = (("GET", base + "?page=1"),
                    ("GET", base.replace("controller_1", "controller_2")),
                    ("POST", base), ("GET", base + "/extra"))
        with patch.object(self.client, "_connection") as connect:
            for method, path in rejected:
                with self.subTest(method=method, path=path):
                    with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                        self.client._request_json(method, path, token="token")
        connect.assert_not_called()

    def test_site_network_report_tab_allowlist_rejects_nonexact_requests(self) -> None:
        base = "/openapi/v1/controller_1/sites/site-report/report/allTabs"
        rejected = (("GET", base + "?page=1"),
                    ("GET", base.replace("controller_1", "controller_2")),
                    ("POST", base), ("GET", base + "/extra"))
        with patch.object(self.client, "_connection") as connect:
            for method, path in rejected:
                with self.subTest(method=method, path=path):
                    with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                        self.client._request_json(method, path, token="token")
        connect.assert_not_called()

    def test_site_eligible_client_recovery_inventory_uses_fixed_page_and_redacts_values(self) -> None:
        site_ref = "e" * 24
        self.client._site_ids_by_ref[site_ref] = "site-eligible"
        row = {
            "id": "marker-id", "customId": "marker-custom-id", "name": "marker-name",
            "mac": "marker-mac", "ip": "marker-ip", "deviceType": 1,
            "type": "marker-type", "showModel": "marker-show-model",
            "specialModel": "marker-special-model", "model": "marker-model",
            "modelVersion": "marker-model-version", "modelModelVersion": "marker-model-model-version",
            "clientFlag": True, "statusCategory": 2, "monitoringStatus": 3,
            "recoveryCycles": 4, "ClientUplinkDevice": {"mac": "marker-uplink-mac"},
            "eligibleFlag": True, "notEligibleReason": "marker-reason",
        }
        connection = self.respond({"errorCode": 0, "result": {
            "totalRows": 800, "currentPage": 1, "currentSize": 1, "data": [row]}})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection) as connect:
            result = self.client.read_site_eligible_client_recovery_inventory_coverage(site_ref)
        connect.assert_called_once_with()
        self.assertEqual(connection.calls[0][:2], (
            "GET", "/openapi/v1/controller_1/sites/site-eligible/monitor-client/eligible-client-grids?page=1&pageSize=100"))
        self.assertEqual(result["eligible_true_count"], 1)
        self.assertFalse(result["partial"])
        encoded = json.dumps(result, sort_keys=True)
        for marker in ("marker-id", "marker-custom-id", "marker-name", "marker-mac",
                       "marker-ip", "marker-type", "marker-model", "marker-reason",
                       "marker-uplink"):
            self.assertNotIn(marker, encoded)

    def test_site_eligible_client_recovery_rejects_nonfixed_paths_and_counts_shape_deviations(self) -> None:
        base = "/openapi/v1/controller_1/sites/site-eligible/monitor-client/eligible-client-grids"
        rejected = (
            ("GET", base),
            ("GET", base + "?page=2&pageSize=100"),
            ("GET", base + "?page=1&pageSize=100&searchKey=x"),
            ("GET", base + "?pageSize=100&page=1"),
            ("GET", base.replace("controller_1", "controller_2") + "?page=1&pageSize=100"),
            ("POST", base + "?page=1&pageSize=100"),
            ("GET", base + "/extra?page=1&pageSize=100"),
        )
        with patch.object(self.client, "_connection") as connect:
            for method, path in rejected:
                with self.subTest(method=method, path=path):
                    with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                        self.client._request_json(method, path, token="token")
        connect.assert_not_called()

        site_ref = "f" * 24
        self.client._site_ids_by_ref[site_ref] = "site-eligible"
        for payload in (
                {"errorCode": True, "result": {"data": []}},
                {"errorCode": "0", "result": {"data": []}},
                {"errorCode": 0, "result": {"data": [{}] * 101}},
                {"errorCode": 0, "result": {"data": {"private": "value"}}},
        ):
            with self.subTest(error_code_type=type(payload.get("errorCode"))):
                with patch.object(self.client, "_access_token", return_value="token"), \
                        patch.object(self.client, "_request_json", return_value=payload):
                    with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                        self.client.read_site_eligible_client_recovery_inventory_coverage(site_ref)
        for result in ({"data": [None]}, {"data": [{"mac": None}]}):
            with patch.object(self.client, "_access_token", return_value="token"), \
                    patch.object(self.client, "_request_json", return_value={"errorCode": 0,
                                                                                "result": result}):
                projected = self.client.read_site_eligible_client_recovery_inventory_coverage(site_ref)
            self.assertTrue(projected["partial"])

    def test_site_eligible_device_recovery_uses_fixed_page_and_redacts_values(self) -> None:
        site_ref = "b" * 24
        self.client._site_ids_by_ref[site_ref] = "site-eligible-device"
        row = {
            "id": "marker-id", "customId": "marker-custom-id", "name": "marker-name",
            "mac": "marker-mac", "ip": "marker-ip", "deviceType": 1,
            "type": "marker-type", "showModel": "marker-show-model",
            "specialModel": "marker-special-model", "model": "marker-model",
            "modelVersion": "marker-model-version", "modelModelVersion": "marker-model-model-version",
            "clientFlag": False, "statusCategory": 2, "clientType": "marker-client-type",
            "monitoringStatus": 3, "recoveryCycles": 4,
            "uplinkDevice": {"mac": "marker-uplink-mac", "name": "marker-uplink-name"},
            "eligibleFlag": True, "notEligibleReason": "marker-reason",
        }
        connection = self.respond({"errorCode": 0, "result": {
            "totalRows": 800, "currentPage": 1, "currentSize": 1, "data": [row]}})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection) as connect:
            result = self.client.read_site_eligible_device_recovery_inventory_coverage(site_ref)
        connect.assert_called_once_with()
        self.assertEqual(connection.calls[0][:2], (
            "GET", "/openapi/v1/controller_1/sites/site-eligible-device/monitor-device/eligible-device-grids?page=1&pageSize=100"))
        self.assertEqual(result["eligible_true_count"], 1)
        self.assertFalse(result["partial"])
        encoded = json.dumps(result, sort_keys=True)
        for marker in ("marker-id", "marker-custom-id", "marker-name", "marker-mac",
                       "marker-ip", "marker-type", "marker-model", "marker-client-type",
                       "marker-reason", "marker-uplink"):
            self.assertNotIn(marker, encoded)

    def test_site_eligible_device_recovery_rejects_nonfixed_paths_and_counts_shape_deviations(self) -> None:
        base = "/openapi/v1/controller_1/sites/site-eligible/monitor-device/eligible-device-grids"
        rejected = (
            ("GET", base),
            ("GET", base + "?page=2&pageSize=100"),
            ("GET", base + "?page=1&pageSize=100&searchKey=x"),
            ("GET", base + "?pageSize=100&page=1"),
            ("GET", base.replace("controller_1", "controller_2") + "?page=1&pageSize=100"),
            ("POST", base + "?page=1&pageSize=100"),
            ("GET", base + "/extra?page=1&pageSize=100"),
        )
        with patch.object(self.client, "_connection") as connect:
            for method, path in rejected:
                with self.subTest(method=method, path=path):
                    with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                        self.client._request_json(method, path, token="token")
        connect.assert_not_called()

        site_ref = "c" * 24
        self.client._site_ids_by_ref[site_ref] = "site-eligible-device"
        for payload in (
                {"errorCode": True, "result": {"data": []}},
                {"errorCode": "0", "result": {"data": []}},
                {"errorCode": 0, "result": {"data": [{}] * 101}},
                {"errorCode": 0, "result": {"data": {"private": "value"}}},
        ):
            with self.subTest(error_code_type=type(payload.get("errorCode"))):
                with patch.object(self.client, "_access_token", return_value="token"), \
                        patch.object(self.client, "_request_json", return_value=payload):
                    with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                        self.client.read_site_eligible_device_recovery_inventory_coverage(site_ref)
        for result in ({"data": [None]}, {"data": [{"mac": None}]}):
            with patch.object(self.client, "_access_token", return_value="token"), \
                    patch.object(self.client, "_request_json", return_value={"errorCode": 0,
                                                                                "result": result}):
                projected = self.client.read_site_eligible_device_recovery_inventory_coverage(site_ref)
            self.assertTrue(projected["partial"])

    def test_site_monitored_recovery_reads_use_distinct_fixed_first_pages(self) -> None:
        site_ref = "d" * 24
        self.client._site_ids_by_ref[site_ref] = "site-monitored"
        cases = (
            ("device", "monitor-device", "read_site_monitor_device_inventory_coverage",
             "site_monitor_device_inventory_coverage", "device", {
                 "mac": "marker-mac", "name": "marker-device-name", "ip": "marker-ip",
                 "monitoringStatus": 2, "recoveryCycles": 1,
                 "eligibleFlag": True, "notEligibleReason": "marker-reason",
                 "uplinkDevice": {"name": "marker-uplink"},
             }),
            ("client", "monitor-client", "read_site_monitor_client_inventory_coverage",
             "site_monitor_client_inventory_coverage", "client", {
                 "mac": "marker-mac", "name": "marker-client-name", "ip": "marker-ip",
                 "monitoringStatus": 3, "recoveryCycles": 2,
                 "eligibleFlag": False, "notEligibleReason": "marker-reason",
                 "ClientUplinkDevice": {"name": "marker-uplink"},
             }),
        )
        for _, segment, method_name, resource, path_kind, row in cases:
            with self.subTest(path_kind=path_kind):
                path = (f"/openapi/v1/controller_1/sites/site-monitored/{segment}/grids"
                        "?page=1&pageSize=100")
                connection = self.respond({"errorCode": 0, "result": {
                    "totalRows": 90, "currentPage": 1, "currentSize": 1, "data": [row]}})
                with patch.object(self.client, "_access_token", return_value="token"), \
                        patch.object(self.client, "_connection", return_value=connection) as connect:
                    result = getattr(self.client, method_name)(site_ref)
                connect.assert_called_once_with()
                self.assertEqual(connection.calls[0][:2], ("GET", path))
                self.assertEqual(result["resource"], resource)
                self.assertEqual(result["row_count"], 1)
                self.assertFalse(result["partial"])
                self.assertNotIn("eligible_true_count", result)
                encoded = json.dumps(result, sort_keys=True)
                for marker in ("marker-mac", "marker-device-name", "marker-client-name",
                               "marker-ip", "marker-reason", "marker-uplink"):
                    self.assertNotIn(marker, encoded)

    def test_site_monitored_recovery_allowlist_rejects_route_and_query_variants(self) -> None:
        bases = (
            "/openapi/v1/controller_1/sites/site-1/monitor-device/grids?page=1&pageSize=100",
            "/openapi/v1/controller_1/sites/site-1/monitor-client/grids?page=1&pageSize=100",
        )
        rejected = []
        for base in bases:
            rejected.extend((
                ("GET", base.replace("?page=1&pageSize=100", "")),
                ("GET", base.replace("page=1&pageSize=100", "page=2&pageSize=100")),
                ("GET", base + "&searchKey=x"),
                ("GET", base.replace("controller_1", "controller_2")),
                ("POST", base),
                ("GET", base + "/extra"),
            ))
        with patch.object(self.client, "_connection") as connect:
            for method, path in rejected:
                with self.subTest(method=method, path=path):
                    with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                        self.client._request_json(method, path, token="token")
        connect.assert_not_called()

    def test_site_monitored_recovery_rejects_invalid_envelopes(self) -> None:
        site_ref = "e" * 24
        self.client._site_ids_by_ref[site_ref] = "site-monitored"
        for method_name in ("read_site_monitor_device_inventory_coverage",
                            "read_site_monitor_client_inventory_coverage"):
            for payload in (
                    {"errorCode": True, "result": {"data": []}},
                    {"errorCode": 0, "result": {"data": {}}},
                    {"errorCode": 0, "result": {"data": [{}] * 101}},
            ):
                with self.subTest(method=method_name, error_code=payload.get("errorCode")):
                    with patch.object(self.client, "_access_token", return_value="token"), \
                            patch.object(self.client, "_request_json", return_value=payload):
                        with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                            getattr(self.client, method_name)(site_ref)

    def test_upgrade_schedule_allowlist_rejects_nonexact_requests_before_connecting(self) -> None:
        base = "/openapi/v1/controller_1/sites/site-1/upgrade-schedules"
        rejected = (
            ("GET", base + "?page=1"),
            ("GET", base.replace("controller_1", "controller_2")),
            ("POST", base),
            ("GET", base + "/extra"),
            ("GET", base.removesuffix("upgrade-schedules") + "upgrade-schedule"),
            ("GET", base + "-extra"),
        )
        with patch.object(self.client, "_connection") as connection:
            for method, path in rejected:
                with self.subTest(method=method, path=path):
                    with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                        self.client._request_json(method, path, token="token")
        connection.assert_not_called()

    def test_reboot_schedule_source_path_is_controller_bound(self) -> None:
        path = "/openapi/v1/controller_1/sites/site-1/reboot-schedules"
        with patch.object(self.client, "_connection",
                          side_effect=OpenApiError("connection_reached")):
            with self.assertRaisesRegex(OpenApiError, "connection_reached"):
                self.client._request_json("GET", path, token="token")
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json(
                    "GET", path.replace("controller_1", "other-controller"), token="token")

    def test_ospf_gateway_membership_uses_fresh_site_device_and_fixed_target_get(self) -> None:
        site_ref = self.client._opaque_ref("site", "private-site-id")
        gateway_mac = "02:00:00:00:00:01"
        self.queue_responses([
            self.grid([{"siteId": "private-site-id"}], 1, 1),
            self.grid([{"deviceId": "private-device-id", "deviceType": "gateway",
                        "mac": gateway_mac, "deviceName": "private-device"}], 1, 1),
            {"errorCode": 0, "result": [
                {"mac": gateway_mac, "deviceName": "private-device",
                 "routerId": "private-router-id"}]},
        ])
        with patch.object(self.client, "_access_token", return_value="token"):
            result = self.client.read_site_ospf_gateway_device_membership(site_ref)
        self.assertEqual(result["membership_state"], "member")
        self.assertEqual(result["gateway_binding_state"], "unique")
        self.assertEqual(result["target_row_count"], 1)
        self.assertEqual([c.calls[0][:2] for c in self.connections], [
            ("GET", "/openapi/v1/controller_1/sites?page=1&pageSize=2"),
            ("GET", "/openapi/v1/controller_1/sites/private-site-id/devices?page=1&pageSize=2"),
            ("GET", "/openapi/v1/controller_1/sites/private-site-id/ospf/device"),
        ])
        encoded = json.dumps(result)
        for secret in (gateway_mac, "private-device", "private-router-id", "private-device-id"):
            self.assertNotIn(secret, encoded)

    def test_ospf_gateway_membership_refuses_ambiguous_gateway_before_target_get(self) -> None:
        site_ref = self.client._opaque_ref("site", "private-site-id")
        self.queue_responses([
            self.grid([{"siteId": "private-site-id"}], 1, 1),
            self.grid([
                {"deviceId": "gateway-1", "deviceType": "gateway",
                 "mac": "02:00:00:00:00:01"},
                {"deviceId": "gateway-2", "deviceType": "router",
                 "mac": "02:00:00:00:00:02"}], 1, 2),
        ])
        with patch.object(self.client, "_access_token", return_value="token"):
            result = self.client.read_site_ospf_gateway_device_membership(site_ref)
        self.assertEqual(result["membership_state"], "unknown")
        self.assertEqual(result["gateway_binding_state"], "ambiguous")
        self.assertEqual(len(self.connections), 2)
        self.assertTrue(all("/ospf/device" not in c.calls[0][1] for c in self.connections))

    def test_ospf_gateway_membership_refuses_stale_site_binding_before_target_get(self) -> None:
        requested_ref = self.client._opaque_ref("site", "requested-site")
        self.queue_responses([self.grid([{"siteId": "different-site"}], 1, 1)])
        with patch.object(self.client, "_access_token", return_value="token"):
            result = self.client.read_site_ospf_gateway_device_membership(requested_ref)
        self.assertEqual(result["membership_state"], "unknown")
        self.assertEqual(result["site_binding_state"], "missing")
        self.assertEqual(len(self.connections), 1)
        self.assertNotIn("/ospf/device", self.connections[0].calls[0][1])

    def test_ospf_gateway_membership_refuses_gateway_mac_shared_with_ap(self) -> None:
        site_ref = self.client._opaque_ref("site", "private-site-id")
        self.queue_responses([
            self.grid([{"siteId": "private-site-id"}], 1, 1),
            self.grid([
                {"deviceId": "gateway-1", "deviceType": "gateway",
                 "mac": "02:00:00:00:00:ab"},
                {"deviceId": "ap-1", "deviceType": "ap",
                 "mac": "02-00-00-00-00-AB"}], 1, 2),
        ])
        with patch.object(self.client, "_access_token", return_value="token"):
            result = self.client.read_site_ospf_gateway_device_membership(site_ref)
        self.assertEqual(result["gateway_binding_state"], "ambiguous")
        self.assertEqual(result["membership_state"], "unknown")
        self.assertEqual(len(self.connections), 2)
        self.assertTrue(all("/ospf/device" not in c.calls[0][1] for c in self.connections))

    def test_ospf_device_allowlist_is_exact_site_bound_and_query_free(self) -> None:
        self.client._site_ids_by_ref["a" * 24] = "site-1"
        allowed = "/openapi/v1/controller_1/sites/site-1/ospf/device"
        rejected = [
            allowed + "?page=1",
            allowed + "/extra",
            allowed.replace("controller_1", "other-controller"),
            allowed.replace("site-1", "other-site"),
            allowed.replace("ospf/device", "ospf/process"),
        ]
        with patch.object(self.client, "_connection",
                          side_effect=OpenApiError("connection_reached")):
            with self.assertRaisesRegex(OpenApiError, "connection_reached"):
                self.client._request_json("GET", allowed, token="token")
            for path in rejected:
                with self.subTest(path=path), self.assertRaisesRegex(
                        OpenApiError, "openapi_path_rejected"):
                    self.client._request_json("GET", path, token="token")

    def _secret(self, name: str, value: str) -> str:
        path = os.path.join(self.tempdir.name, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(value)
        os.chmod(path, 0o600)
        return path

    def respond(self, payload: object, status: int = 200,
                content_type: str = "application/json") -> FakeConnection:
        connection = FakeConnection(FakeResponse(payload, status, content_type))
        self.connections.append(connection)
        return connection

    def queue_responses(self, payloads: list[object]) -> None:
        queued = iter(payloads)

        def connect() -> FakeConnection:
            return self.respond(next(queued))

        self.connection_patch = patch.object(self.client, "_connection", side_effect=connect)
        self.connection_patch.start()
        self.addCleanup(self.connection_patch.stop)

    @staticmethod
    def token_payload() -> dict[str, object]:
        return {"errorCode": 0, "result": {"accessToken": "token-value"}}

    @staticmethod
    def grid(rows: list[object], page: int, total: int) -> dict[str, object]:
        return {"errorCode": 0, "result": {
            "totalRows": total, "currentPage": page,
            "currentSize": len(rows), "data": rows,
        }}

    def test_site_audit_summary_uses_fixed_site_path_and_projects_safe_fields(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        payload = self.grid([{
            "time": 1_700_000_000_100, "auditType": "Log", "level": "Warning",
            "result": "Succeed", "operator": "private-user", "content": "private text",
            "oldValue": {"secret": "value"},
        }], 1, 1)
        with patch.object(self.client, "_access_token", return_value="token"), \
             patch.object(self.client, "_request_json", return_value=payload) as request:
            result = self.client.read_site_audit_log_window_summary(
                site_ref, 1_700_000_000_000, 1_700_000_001_000)
        self.assertEqual(request.call_count, 1)
        self.assertEqual(result["resource"], "site_audit_log_window_summary")
        method, path = request.call_args.args[:2]
        self.assertEqual(method, "GET")
        self.assertTrue(path.startswith(
            "/openapi/v1/controller_1/sites/site-1/audit-logs?page=1&pageSize=2&sorts.time=asc&filters.times="))
        from urllib.parse import parse_qs
        query = parse_qs(path.split("?", 1)[1])
        self.assertEqual(json.loads(query["filters.times"][0]), [{
            "timeStart": 1_700_000_000_000, "timeEnd": 1_700_000_001_000}])
        rendered = json.dumps(result)
        self.assertIn("Warning", rendered)
        for private in ("private-user", "private text", "secret", "value"):
            self.assertNotIn(private, rendered)

    def test_controller_audit_route_is_fixed_and_controller_bound(self) -> None:
        allowed = ("/openapi/v1/controller_1/audit-logs?page=1&pageSize=10&sorts.time=asc&"
                   "filters.times=%5B%7B%22timeStart%22%3A1700000000000%2C%22timeEnd%22%3A1700000001000%7D%5D")
        self.assertTrue(self.client._audit_log_request_valid(allowed))
        self.assertFalse(self.client._audit_log_request_valid(allowed.replace("controller_1", "other")))
        self.assertFalse(self.client._audit_log_request_valid(allowed + "&searchKey=private"))
        self.assertFalse(self.client._audit_log_request_valid(allowed.replace("page=1", "page=11")))
        with patch.object(self.client, "_access_token", return_value="token"), \
             patch.object(self.client, "_request_json", return_value=self.grid([], 1, 0)) as request:
            result = self.client.read_controller_audit_log_window_summary(
                1_700_000_000_000, 1_700_000_001_000)
        self.assertEqual(result["total_count"], 0)
        self.assertEqual(result["resource"], "controller_audit_log_window_summary")
        self.assertIn("/openapi/v1/controller_1/audit-logs?", request.call_args.args[1])

    def test_controller_adopt_tip_uses_exact_fixed_controller_route(self) -> None:
        path = "/openapi/v1/controller_1/adopt-tip"
        connection = self.respond({"errorCode": 0, "result": {
            "adoptDeviceNum": 0, "recommendDeviceNum": 2,
        }})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            result = self.client.read_controller_device_adoption_tip_summary()
        self.assertEqual(result["data"], {
            "adopted_device_count": 0, "recommended_device_count": 2,
        })
        self.assertEqual(connection.calls[0][0:2], ("GET", path))
        with patch.object(self.client, "_connection") as connect:
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json(
                    "GET", "/openapi/v1/other-controller/adopt-tip", token="token")
        connect.assert_not_called()

    def test_controller_placed_site_position_coverage_uses_fixed_route_and_redacts(self) -> None:
        path = "/openapi/v1/controller_1/placed-site-position"
        connection = self.respond({"errorCode": 0, "result": [{
            "id": "private-id", "region": "private-region", "name": "private-name",
            "longitude": 12.5, "latitude": -7.0, "address": "private-address",
        }]})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            result = self.client.read_controller_placed_site_position_coverage()
        self.assertEqual(result["resource"], "controller_placed_site_position_coverage")
        self.assertEqual(result["placed_site_row_count"], 1)
        self.assertEqual(result["documented_field_observed_count"], 6)
        self.assertEqual(result["coordinate_number_value_count"], 2)
        self.assertFalse(result["server_completeness_established"])
        self.assertEqual(connection.calls[0][0:2], ("GET", path))
        for private in ("private-id", "private-region", "private-name", "private-address"):
            self.assertNotIn(private, json.dumps(result))
        with patch.object(self.client, "_connection") as connect:
            for invalid in (
                "/openapi/v1/other-controller/placed-site-position",
                path + "?page=1",
                path + "/extra",
            ):
                with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                    self.client._request_json("GET", invalid, token="token")
        connect.assert_not_called()

    def test_controller_unplaced_site_position_uses_exact_first_page_and_redacts(self) -> None:
        path = "/openapi/v1/controller_1/unplaced-site-position?page=1&pageSize=100"
        row = {"id": "private-id", "region": "private-region",
               "name": "private-name", "type": 17}
        connection = self.respond({"errorCode": 0, "result": {
            "totalRows": 3, "currentPage": 1, "currentSize": 100,
            "data": [row], "unplacedNum": 8,
        }})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            result = self.client.read_controller_unplaced_site_position_coverage()
        self.assertEqual(result["resource"], "controller_unplaced_site_position_coverage")
        self.assertEqual(result["returned_count"], 1)
        self.assertEqual(result["reported_total_rows"], 3)
        self.assertEqual(result["reported_unplaced_num"], 8)
        self.assertEqual(result["omitted_count"], 2)
        self.assertTrue(result["page_truncated"])
        self.assertEqual(connection.calls[0][0:2], ("GET", path))
        for private in row.values():
            self.assertNotIn(str(private), json.dumps(result))
        with patch.object(self.client, "_connection") as connect:
            for invalid in (
                "/openapi/v1/controller_1/unplaced-site-position",
                path + "&searchKey=private",
                path.replace("pageSize=100", "pageSize=101"),
                path.replace("controller_1", "other-controller"),
            ):
                with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                    self.client._request_json("GET", invalid, token="token")
        connect.assert_not_called()

    def test_controller_client_correction_options_uses_exact_fixed_route(self) -> None:
        path = "/openapi/v1/controller_1/correction-list"
        connection = self.respond({"errorCode": 0, "result": {
            "typeList": [{"key": "type-a", "name": "Type A", "icon": "private-icon"}],
            "vendorList": [],
        }})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            result = self.client.read_controller_client_correction_options_summary()
        self.assertEqual(result["resource"], "controller_client_correction_options_summary")
        self.assertEqual(result["data"]["type_options"],
                         [{"key": "type-a", "label": "Type A"}])
        self.assertNotIn("private-icon", repr(result))
        self.assertEqual(connection.calls[0][0:2], ("GET", path))
        with patch.object(self.client, "_connection") as connect:
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json(
                    "GET", "/openapi/v1/other-controller/correction-list", token="token")
        connect.assert_not_called()

    def test_controller_client_correction_options_preserves_sanitized_upstream_error(self) -> None:
        self.respond({"errorCode": -1, "msg": "private controller detail"},
                     200, "application/json")
        connection = self.connections[-1]
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            with self.assertRaises(OpenApiError) as ctx:
                self.client.read_controller_client_correction_options_summary()
        self.assertEqual(ctx.exception.code, "openapi_rejected")
        self.assertEqual(ctx.exception.upstream_error_code, -1)
        self.assertNotIn("private controller detail", str(ctx.exception))

    def test_controller_adoption_and_client_options_capabilities_match_registry(self) -> None:
        capability_routes = dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)
        self.assertEqual(
            capability_routes["controller_device_adoption_tip_summary"],
            "GET /v1/controller/device-adoption-tip/summary")
        self.assertEqual(
            capability_routes["controller_client_correction_options_summary"],
            "GET /v1/controller/client-correction-options/summary")
        self.assertEqual(
            capability_routes["controller_placed_site_position_coverage"],
            "GET /v1/controller/placed-site-position-coverage")
        self.assertEqual(
            capability_routes["controller_unplaced_site_position_coverage"],
            "GET /v1/controller/unplaced-site-position-coverage")

    def test_site_session_limit_enable_state_uses_inventory_bound_fixed_get(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        path = "/openapi/v1/controller_1/sites/site_1/session-limit"
        connection = self.respond({"errorCode": 0, "result": {"enable": False}})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            result = self.client.read_site_session_limit_enable_state(site_ref)
        self.assertEqual(result["resource"], "site_session_limit_enable_state")
        self.assertEqual(result["data"], {"enabled": False})
        self.assertEqual(connection.calls[0][0:2], ("GET", path))

        with patch.object(self.client, "_connection") as connect:
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json(
                    "GET", "/openapi/v1/other-controller/sites/site_1/session-limit",
                    token="token")
        connect.assert_not_called()

        with patch.object(self.client, "_access_token") as token, \
                patch.object(self.client, "_request_json") as request:
            with self.assertRaisesRegex(OpenApiError, "site_ref_unknown"):
                self.client.read_site_session_limit_enable_state("b" * 24)
        token.assert_not_called()
        request.assert_not_called()

    def test_site_session_limit_preserves_upstream_error_without_body_details(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        upstream_error = OpenApiError("openapi_rejected", upstream_error_code=-7)
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=upstream_error):
            with self.assertRaises(OpenApiError) as ctx:
                self.client.read_site_session_limit_enable_state(site_ref)
        self.assertEqual(ctx.exception.code, "openapi_rejected")
        self.assertEqual(ctx.exception.upstream_error_code, -7)

    def test_site_mac_filtering_general_state_uses_fixed_site_get_and_redacts_selectors(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        self.assertEqual(
            dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
                "site_mac_filtering_general_state"],
            "GET /v1/sites/{site_ref}/mac-filtering/general-state")
        path = "/openapi/v1/controller_1/sites/site_1/mac-filter"
        connection = self.respond({"errorCode": 0, "result": {
            "enable": False, "filterMode": 1,
            "direction": {"lanToWan": True, "wanInIds": ["private-wan"]},
            "future": "private-value",
        }})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            result = self.client.read_site_mac_filtering_general_state(site_ref)
        self.assertEqual(result["resource"], "site_mac_filtering_general_state")
        self.assertEqual(result["data"], {
            "direction_present": True,
            "enabled": False,
            "filter_mode": "deny",
            "direction": {"lan_to_wan": True, "wan_selector_count": 1},
        })
        self.assertEqual(connection.calls[0][0:2], ("GET", path))
        self.assertNotIn("private-wan", repr(result))
        self.assertNotIn("private-value", repr(result))

        with patch.object(self.client, "_connection") as connect:
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json(
                    "GET", "/openapi/v1/other-controller/sites/site_1/mac-filter",
                    token="token")
        connect.assert_not_called()

        with patch.object(self.client, "_access_token") as token, \
                patch.object(self.client, "_request_json") as request:
            with self.assertRaisesRegex(OpenApiError, "site_ref_unknown"):
                self.client.read_site_mac_filtering_general_state("b" * 24)
        token.assert_not_called()
        request.assert_not_called()

    def test_site_mac_filtering_general_state_preserves_sanitized_controller_error(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        error = OpenApiError("openapi_rejected", upstream_error_code=-7)
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=error):
            with self.assertRaises(OpenApiError) as ctx:
                self.client.read_site_mac_filtering_general_state(site_ref)
        self.assertEqual(ctx.exception.code, "openapi_rejected")
        self.assertEqual(ctx.exception.upstream_error_code, -7)

    def test_site_access_control_policy_coverage_uses_fixed_site_get_and_omits_policy_entries(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        self.assertEqual(
            dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
                "site_access_control_policy_coverage"],
            "GET /v1/sites/{site_ref}/access-control/policy-coverage")
        path = "/openapi/v1/controller_1/sites/site_1/setting/access-control"
        connection = self.respond({"errorCode": 0, "result": {
            "preAuthAccessEnable": False, "freeAuthClientEnable": True,
            "preAuthAccessPolicies": [{"identity": "private-policy-id",
                                       "value": "private-network-value"}],
            "freeAuthClientPolicies": [],
        }})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            result = self.client.read_site_access_control_policy_coverage(site_ref)
        self.assertEqual(result["resource"], "site_access_control_policy_coverage")
        self.assertEqual(result["data"], {
            "pre_auth_access_enabled": False, "free_auth_client_enabled": True,
        })
        self.assertEqual(
            result["policy_list_coverage"]["pre_auth_access_policies"]["entry_count"], 1)
        self.assertEqual(
            result["policy_list_coverage"]["free_auth_client_policies"]["state"], "empty")
        self.assertNotIn("site_ref", result)
        for private in ("private-policy-id", "private-network-value"):
            self.assertNotIn(private, repr(result))

        with patch.object(self.client, "_connection") as connect:
            for invalid_path in (
                path + "?type=1",
                path + "/policies",
                "/openapi/v1/other-controller/sites/site_1/setting/access-control",
            ):
                with self.subTest(path=invalid_path):
                    with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                        self.client._request_json("GET", invalid_path, token="token")
        connect.assert_not_called()

        with patch.object(self.client, "_access_token") as token, \
                patch.object(self.client, "_request_json") as request:
            with self.assertRaisesRegex(OpenApiError, "site_ref_unknown"):
                self.client.read_site_access_control_policy_coverage("b" * 24)
        token.assert_not_called()
        request.assert_not_called()

    def test_site_session_limit_rule_coverage_uses_one_fixed_first_page(self) -> None:
        site_ref = "c" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        path = "/openapi/v1/controller_1/sites/site_1/session-limit/rules?page=1&pageSize=2"
        connection = self.respond({"errorCode": 0, "result": {
            "totalRows": 3, "currentPage": 1, "currentSize": 1,
            "data": [{"id": "synthetic-id", "name": "synthetic-name",
                      "status": True, "sourceType": 2, "sourceIds": ["synthetic-ref"],
                      "ip": "synthetic-address", "maxSession": 14,
                      "existIpAddress": False,
                      "featureDescription": [{"feature": "synthetic-feature"}]}],
            "supportIpAddress": True,
        }})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            result = self.client.read_site_session_limit_rule_coverage(site_ref)
        self.assertEqual(connection.calls[0][0:2], ("GET", path))
        self.assertEqual(len(connection.calls), 1)
        self.assertEqual(result["page_state"], "first_page_partial")
        self.assertEqual(result["reported_remaining_row_count"], 2)
        self.assertEqual(result["support_ip_address_coverage"]["type_valid"], 1)
        for private in ("synthetic-id", "synthetic-name", "synthetic-ref",
                        "synthetic-address", "synthetic-feature", '"maxSession": 14'):
            self.assertNotIn(private, json.dumps(result))
        self.assertNotIn("site_ref", result)

        with patch.object(self.client, "_connection") as connect:
            for bad_path in (
                path.replace("page=1", "page=2"),
                path.replace("pageSize=2", "pageSize=3"),
                path + "&sourceType=2",
                path.replace("page=1&pageSize=2", "pageSize=2&page=1"),
            ):
                with self.subTest(path=bad_path):
                    with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                        self.client._request_json("GET", bad_path, token="token")
        connect.assert_not_called()

    def test_site_device_model_whitelist_coverage_is_site_bound_and_redacted(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        self.assertEqual(
            dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
                "site_device_model_whitelist_coverage"],
            "GET /v1/sites/{site_ref}/devices/model-whitelist-coverage")
        path = "/openapi/v1/controller_1/sites/site_1/device-white-list"
        connection = self.respond({"errorCode": 0, "result": [
            {"model": "MODEL-PRIVATE", "hwVersion": "VERSION-PRIVATE",
             "mac": "IDENTIFIER-PRIVATE"},
            {"model": "MODEL-PRIVATE"},
        ]})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            result = self.client.read_site_device_model_whitelist_coverage(site_ref)
        self.assertEqual(result["resource"], "site_device_model_whitelist_coverage")
        self.assertEqual(connection.calls[0][0:2], ("GET", path))
        self.assertEqual(result["data"]["record_count"], 2)
        self.assertEqual(result["data"]["known_fields_complete_count"], 1)
        self.assertEqual(result["data"]["model_coverage"]["valid_count"], 2)
        self.assertEqual(result["data"]["hardware_version_coverage"]["missing_count"], 1)
        self.assertEqual(result["data"]["unknown_field_count"], 1)
        for private in ("MODEL-PRIVATE", "VERSION-PRIVATE", "IDENTIFIER-PRIVATE"):
            self.assertNotIn(private, repr(result))

        with patch.object(self.client, "_connection") as connect:
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json(
                    "GET", "/openapi/v1/other-controller/sites/site_1/device-white-list",
                    token="token")
        connect.assert_not_called()
        with patch.object(self.client, "_access_token") as token, \
                patch.object(self.client, "_request_json") as request:
            with self.assertRaisesRegex(OpenApiError, "site_ref_unknown"):
                self.client.read_site_device_model_whitelist_coverage("b" * 24)
        token.assert_not_called()
        request.assert_not_called()

    def test_site_device_model_whitelist_empty_and_malformed_are_distinct(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": []}):
            result = self.client.read_site_device_model_whitelist_coverage(site_ref)
        self.assertTrue(result["data"]["empty"])
        self.assertEqual(result["data"]["record_count"], 0)
        self.assertFalse(result["partial"])

        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": None}):
            with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                self.client.read_site_device_model_whitelist_coverage(site_ref)

    def test_site_device_model_whitelist_preserves_controller_errors(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        error = OpenApiError("openapi_rejected", upstream_error_code=-7)
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=error):
            with self.assertRaises(OpenApiError) as ctx:
                self.client.read_site_device_model_whitelist_coverage(site_ref)
        self.assertEqual(ctx.exception.code, "openapi_rejected")
        self.assertEqual(ctx.exception.upstream_error_code, -7)

    def test_site_portal_inventory_coverage_is_site_bound_and_redacted(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        self.assertEqual(
            dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
                "site_portal_inventory_coverage"],
            "GET /v1/sites/{site_ref}/portals/coverage")
        path = "/openapi/v1/controller_1/sites/site_1/portals"
        connection = self.respond({"errorCode": 0, "result": [{
            "id": "PORTAL-ID-PRIVATE", "name": "PORTAL-NAME-PRIVATE",
            "enable": False, "ssidList": ["SSID-ID-PRIVATE"],
            "networkList": [], "authType": 7,
            "radius": "RADIUS-PRIVATE", "url": "URL-PRIVATE",
        }]})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            result = self.client.read_site_portal_inventory_coverage(site_ref)
        self.assertEqual(result["resource"], "site_portal_inventory_coverage")
        self.assertEqual(connection.calls[0][0:2], ("GET", path))
        self.assertEqual(result["data"]["portal_count"], 1)
        self.assertEqual(result["data"]["activation_coverage"]["false_count"], 1)
        self.assertEqual(result["data"]["ssid_list_coverage"]["entry_count"], 1)
        self.assertEqual(result["data"]["network_list_coverage"]["empty_count"], 1)
        for private in ("PORTAL-ID-PRIVATE", "PORTAL-NAME-PRIVATE", "SSID-ID-PRIVATE",
                        "RADIUS-PRIVATE", "URL-PRIVATE"):
            self.assertNotIn(private, repr(result))

        with patch.object(self.client, "_connection") as connect:
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json(
                    "GET", "/openapi/v1/other-controller/sites/site_1/portals",
                    token="token")
        connect.assert_not_called()
        with patch.object(self.client, "_access_token") as token, \
                patch.object(self.client, "_request_json") as request:
            with self.assertRaisesRegex(OpenApiError, "site_ref_unknown"):
                self.client.read_site_portal_inventory_coverage("b" * 24)
        token.assert_not_called()
        request.assert_not_called()

    def test_site_portal_logout_enabled_coverage_is_fixed_and_redacted(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        path = "/openapi/v1/controller_1/sites/site_1/portals/logout-enabled"
        connection = self.respond({"errorCode": 0,
                                   "result": ["private-portal-id", "another-id"]})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            result = self.client.read_site_portal_logout_enabled_coverage(site_ref)
        self.assertEqual(connection.calls[0][0:2], ("GET", path))
        self.assertEqual(result["resource"], "site_portal_logout_enabled_coverage")
        self.assertEqual(result["data"], {
            "source_state": "present", "row_count": 2,
            "string_count": 2, "non_string_count": 0,
        })
        self.assertFalse(result["partial"])
        self.assertNotIn("site_ref", result)
        self.assertNotIn("private-portal-id", repr(result))
        self.assertNotIn("another-id", repr(result))

    def test_site_portal_logout_enabled_coverage_distinguishes_empty_missing_invalid_and_limit(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=[
                    {"result": []}, {}, {"result": None}, {"result": ["private", 3]},
                    {"result": ["private"] * 257},
                ]):
            empty = self.client.read_site_portal_logout_enabled_coverage(site_ref)
            missing = self.client.read_site_portal_logout_enabled_coverage(site_ref)
            malformed = self.client.read_site_portal_logout_enabled_coverage(site_ref)
            invalid = self.client.read_site_portal_logout_enabled_coverage(site_ref)
            over_limit = self.client.read_site_portal_logout_enabled_coverage(site_ref)
        self.assertEqual(empty["data"]["source_state"], "empty")
        self.assertFalse(empty["partial"])
        self.assertEqual(missing["data"]["source_state"], "missing")
        self.assertEqual(malformed["data"]["source_state"], "malformed")
        self.assertEqual(invalid["data"]["non_string_count"], 1)
        self.assertTrue(invalid["partial"])
        self.assertEqual(over_limit["data"]["source_state"], "over_limit")
        self.assertEqual(over_limit["data"]["row_count"], 257)
        self.assertTrue(over_limit["partial"])
        for result in (empty, missing, malformed, invalid, over_limit):
            self.assertNotIn("private", repr(result))

    def test_site_portal_logout_enabled_coverage_rejects_unbound_site_and_paths(self) -> None:
        with patch.object(self.client, "_access_token") as token, \
                patch.object(self.client, "_request_json") as request:
            with self.assertRaisesRegex(OpenApiError, "site_ref_unknown"):
                self.client.read_site_portal_logout_enabled_coverage("b" * 24)
        token.assert_not_called()
        request.assert_not_called()
        self.assertTrue(self.client._site_portal_logout_enabled_request_valid(
            "/openapi/v1/controller_1/sites/site_1/portals/logout-enabled"))
        self.assertFalse(self.client._site_portal_logout_enabled_request_valid(
            "/openapi/v1/other/sites/site_1/portals/logout-enabled"))
        self.assertFalse(self.client._site_portal_logout_enabled_request_valid(
            "/openapi/v1/controller_1/sites/site_1/portals/logout-enabled?x=1"))

    def test_site_documented_url_presence_is_fixed_and_never_returns_source_value(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        path = "/openapi/v1/controller_1/sites/site_1/url"
        connection = self.respond({"errorCode": 0,
                                   "result": {"siteUrl": "PRIVATE-URL-SENTINEL"}})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            result = self.client.read_site_documented_url_presence(site_ref)
        self.assertEqual(connection.calls[0][0:2], ("GET", path))
        self.assertEqual(result["resource"], "site_documented_url_presence")
        self.assertEqual(result["data"], {
            "site_url_state": "present_nonempty", "field_present": True,
            "type_valid": True})
        for forbidden in ("PRIVATE-URL-SENTINEL", "site_ref"):
            self.assertNotIn(forbidden, repr(result))

    def test_site_documented_url_presence_distinguishes_missing_empty_and_invalid(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=[
                    {}, {"result": {}}, {"result": {"siteUrl": ""}},
                    {"result": {"siteUrl": None}}, {"result": None},
                ]):
            missing_result = self.client.read_site_documented_url_presence(site_ref)
            missing_field = self.client.read_site_documented_url_presence(site_ref)
            empty = self.client.read_site_documented_url_presence(site_ref)
            invalid_value = self.client.read_site_documented_url_presence(site_ref)
            invalid_result = self.client.read_site_documented_url_presence(site_ref)
        self.assertEqual(missing_result["data"]["site_url_state"], "missing")
        self.assertEqual(missing_field["data"]["site_url_state"], "missing")
        self.assertEqual(empty["data"]["site_url_state"], "empty")
        self.assertEqual(invalid_value["data"]["site_url_state"], "invalid")
        self.assertEqual(invalid_result["data"]["site_url_state"], "invalid")

    def test_site_documented_url_presence_classifies_only_disabled_management_host(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        error = OpenApiError("openapi_rejected", upstream_error_code=-53124,
                             upstream_http_status=200)
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=error):
            result = self.client.read_site_documented_url_presence(site_ref)
        self.assertEqual(result, {
            "status": "unavailable", "resource": "site_documented_url_presence",
            "data": {"site_url_state": "unavailable_management_host_disabled",
                     "field_present": None, "type_valid": None},
        })
        for forbidden in ("siteUrl", "site_1", "-53124"):
            self.assertNotIn(forbidden, repr(result))

    def test_site_documented_url_presence_does_not_classify_oauth_error_as_target_error(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        oauth_error = OpenApiError("openapi_rejected", upstream_error_code=-53124,
                                   upstream_http_status=200)
        with patch.object(self.client, "_access_token", side_effect=oauth_error) as token, \
                patch.object(self.client, "_request_json") as request:
            with self.assertRaises(OpenApiError) as raised:
                self.client.read_site_documented_url_presence(site_ref)
        self.assertIs(raised.exception, oauth_error)
        token.assert_called_once_with()
        request.assert_not_called()

    def test_site_documented_url_presence_preserves_other_and_mistyped_errors(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        errors = (
            OpenApiError("openapi_rejected", upstream_error_code=-53123,
                         upstream_http_status=200),
            OpenApiError("openapi_rejected", upstream_error_code=True,
                         upstream_http_status=200),
            OpenApiError("openapi_rejected", upstream_error_code=-53124,
                         upstream_http_status=503),
        )
        for error in errors:
            with self.subTest(code_type=type(error.upstream_error_code).__name__,
                              upstream_status=error.upstream_http_status), \
                    patch.object(self.client, "_access_token", return_value="token"), \
                    patch.object(self.client, "_request_json", side_effect=error):
                with self.assertRaises(OpenApiError):
                    self.client.read_site_documented_url_presence(site_ref)

    def test_site_documented_url_presence_rejects_unbound_site_and_nonexact_paths(self) -> None:
        with patch.object(self.client, "_access_token") as token, \
                patch.object(self.client, "_request_json") as request:
            with self.assertRaisesRegex(OpenApiError, "site_ref_unknown"):
                self.client.read_site_documented_url_presence("b" * 24)
        token.assert_not_called()
        request.assert_not_called()
        valid = "/openapi/v1/controller_1/sites/site_1/url"
        self.assertTrue(self.client._site_documented_url_presence_request_valid(valid))
        self.assertFalse(self.client._site_documented_url_presence_request_valid(
            "/openapi/v1/other/sites/site_1/url"))
        self.assertFalse(self.client._site_documented_url_presence_request_valid(
            valid + "?query=value"))
        self.assertFalse(self.client._site_documented_url_presence_request_valid(
            valid + "/extra"))

    def test_site_portal_inventory_empty_and_malformed_results_are_distinct(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": []}):
            result = self.client.read_site_portal_inventory_coverage(site_ref)
        self.assertTrue(result["data"]["empty"])
        self.assertEqual(result["data"]["portal_count"], 0)
        self.assertFalse(result["partial"])

        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": None}):
            with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                self.client.read_site_portal_inventory_coverage(site_ref)

    def test_site_portal_inventory_preserves_controller_errors(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        error = OpenApiError("openapi_rejected", upstream_error_code=-7)
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=error):
            with self.assertRaises(OpenApiError) as ctx:
                self.client.read_site_portal_inventory_coverage(site_ref)
        self.assertEqual(ctx.exception.code, "openapi_rejected")
        self.assertEqual(ctx.exception.upstream_error_code, -7)

    def test_site_rate_limit_profiles_summary_is_site_bound_and_redacted(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        self.assertEqual(
            dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)["site_rate_limit_profiles_summary"],
            "GET /v1/sites/{site_ref}/rate-limit-profiles/summary")
        path = "/openapi/v1/controller_1/sites/site_1/rate-limit-profiles"
        connection = self.respond({"errorCode": 0, "result": [{
            "profileId": "PROFILE-ID-PRIVATE", "name": "PROFILE-NAME-PRIVATE",
            "downLimitEnable": True, "downLimit": 20_000_000,
            "upLimitEnable": False, "upLimit": 55_000_000,
            "defaultProfile": True, "resource": 0,
        }]})
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_connection", return_value=connection):
            result = self.client.read_site_rate_limit_profiles_summary(site_ref)
        self.assertEqual(result["resource"], "site_rate_limit_profiles_summary")
        self.assertEqual(connection.calls[0][0:2], ("GET", path))
        self.assertEqual(result["profile_count"], 1)
        self.assertEqual(
            result["directional_coverage"]["downstream"]["enabled_limit_kbps"]["sum"],
            20_000_000)
        self.assertEqual(
            result["directional_coverage"]["upstream"]["enable_counts"]["disabled"], 1)
        for private in ("PROFILE-ID-PRIVATE", "PROFILE-NAME-PRIVATE", "downLimit",
                        "upLimit"):
            self.assertNotIn(private, repr(result))

        with patch.object(self.client, "_connection") as connect:
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json(
                    "GET", "/openapi/v1/other/sites/site_1/rate-limit-profiles",
                    token="token")
        connect.assert_not_called()
        with patch.object(self.client, "_access_token") as token, \
                patch.object(self.client, "_request_json") as request:
            with self.assertRaisesRegex(OpenApiError, "site_ref_unknown"):
                self.client.read_site_rate_limit_profiles_summary("b" * 24)
        token.assert_not_called()
        request.assert_not_called()

    def test_site_rate_limit_profiles_preserve_empty_invalid_and_controller_errors(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site_1"
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": []}):
            result = self.client.read_site_rate_limit_profiles_summary(site_ref)
        self.assertEqual(result["profile_count"], 0)
        self.assertTrue(result["empty"])
        self.assertFalse(result["partial"])

        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": None}):
            with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                self.client.read_site_rate_limit_profiles_summary(site_ref)

        error = OpenApiError("openapi_rejected", upstream_error_code=-33000)
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", side_effect=error):
            with self.assertRaises(OpenApiError) as ctx:
                self.client.read_site_rate_limit_profiles_summary(site_ref)
        self.assertEqual(ctx.exception.code, "openapi_rejected")
        self.assertEqual(ctx.exception.upstream_error_code, -33000)

    def test_audit_read_is_bounded_and_marks_truncation(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        rows = [{"time": 1_700_000_000_100, "auditType": "Log",
                 "level": "Information", "result": "Succeed"}]
        with patch.object(self.client, "_access_token", return_value="token"), \
             patch.object(self.client, "_request_json", side_effect=[
                 self.grid(rows, 1, 8), self.grid(rows, 2, 8), self.grid(rows, 3, 8)]) as request:
            result = self.client.read_site_audit_log_window_summary(
                site_ref, 1_700_000_000_000, 1_700_000_001_000)
        self.assertEqual(request.call_count, 3)
        self.assertEqual(result["returned_count"], 3)
        self.assertEqual(result["total_count"], 8)
        self.assertTrue(result["partial"])
        self.assertTrue(result["pagination"]["page_limit_reached"])

    def test_token_body_and_access_token_header(self) -> None:
        self.queue_responses([
            self.token_payload(), self.grid([{"siteId": "site-1"}], 1, 1),
        ])
        result = self.client.list_sites()
        self.assertEqual(result["count"], 1)
        token_call = self.connections[0].calls[0]
        self.assertEqual(token_call[:2], ("POST", OmadaOpenApiClient.TOKEN_PATH))
        self.assertEqual(json.loads(token_call[2] or b""), {
            "omadacId": "controller_1", "client_id": "client-id-value",
            "client_secret": "client-secret-value",
        })
        sites_call = self.connections[1].calls[0]
        self.assertEqual(sites_call[1], "/openapi/v1/controller_1/sites?page=1&pageSize=2")
        self.assertEqual(sites_call[3]["Authorization"], "AccessToken=token-value")
        self.assertTrue(all(connection.closed for connection in self.connections))

    def test_exact_full_final_page_uses_total_rows(self) -> None:
        self.queue_responses([
            self.token_payload(), self.grid([{"siteId": "a"}, {"siteId": "b"}], 1, 4),
            self.grid([{"siteId": "c"}, {"siteId": "d"}], 2, 4),
        ])
        result = self.client.list_sites()
        self.assertEqual(result["count"], 4)
        self.assertEqual([c.calls[0][1] for c in self.connections[1:]], [
            "/openapi/v1/controller_1/sites?page=1&pageSize=2",
            "/openapi/v1/controller_1/sites?page=2&pageSize=2",
        ])

    def test_network_inventory_is_paginated_redacted_and_opaque(self) -> None:
        self.client._site_ids_by_ref["a" * 24] = "site-1"
        private = {"id": "network-1", "name": "Secret LAN", "gatewaySubnet": "192.0.2.1/24",
                   "domain": "private.example", "purpose": 0, "vlan": 44, "vlanType": 0,
                   "primary": True, "portal": False}
        self.queue_responses([self.token_payload(), self.grid([private, {"id": "network-x"}], 1, 3),
                              self.grid([{"id": "network-2", "name": "Other LAN", "purpose": 1}], 2, 3)])
        result = self.client.list_networks("a" * 24)
        self.assertEqual(result["count"], 3)
        item = result["items"][0]
        self.assertEqual(item["network_ref"], self.client._opaque_ref("network", "site-1:network-1"))
        self.assertEqual(item["vlan"], 44)
        rendered = json.dumps(result)
        for private_value in ("Secret LAN", "192.0.2.1/24", "private.example", "network-1"):
            self.assertNotIn(private_value, rendered)
        self.assertEqual(self.connections[1].calls[0][1],
                         "/openapi/v2/controller_1/sites/site-1/lan-networks?page=1&pageSize=2")
        self.assertEqual(self.connections[2].calls[0][1],
                         "/openapi/v2/controller_1/sites/site-1/lan-networks?page=2&pageSize=2")

    def test_upstream_http_and_api_codes_are_preserved_as_numbers(self) -> None:
        self.respond({"errorCode": -1, "msg": "private controller detail"},
                     200, "application/json")
        connection = self.connections[-1]
        with patch.object(self.client, "_connection", return_value=connection):
            with self.assertRaises(OpenApiError) as ctx:
                self.client._request_json("POST", self.client.TOKEN_PATH)
        self.assertEqual(ctx.exception.code, "openapi_rejected")
        self.assertEqual(ctx.exception.upstream_http_status, 200)
        self.assertEqual(ctx.exception.upstream_error_code, -1)
        self.assertNotIn("private controller detail", str(ctx.exception))

        self.respond({"msg": "private controller detail"}, 502, "application/json")
        connection = self.connections[-1]
        with patch.object(self.client, "_connection", return_value=connection):
            with self.assertRaises(OpenApiError) as ctx:
                self.client._request_json("POST", self.client.TOKEN_PATH)
        self.assertEqual(ctx.exception.code, "openapi_http_error")
        self.assertEqual(ctx.exception.upstream_http_status, 502)

    def test_network_inventory_rejects_malformed_scalar_types(self) -> None:
        self.client._site_ids_by_ref["a" * 24] = "site-1"
        self.queue_responses([self.token_payload(), self.grid([{"id": "net", "vlan": True}], 1, 1)])
        with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
            self.client.list_networks("a" * 24)

    def test_gateway_ipv6_ip_passthrough_reads_only_the_documented_boolean(self) -> None:
        site_ref, gateway_ref = "a" * 24, "b" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        self.client._gateway_macs_by_site_ref[site_ref] = {
            gateway_ref: "00:11:22:33:44:55",
        }
        self.queue_responses([{"errorCode": 0, "result": {
            "enable": False, "privateGatewayLabel": "omit-this",
        }}])
        with patch.object(self.client, "_access_token", return_value="fixture-token"):
            result = self.client.read_gateway_ipv6_ip_passthrough(site_ref, gateway_ref)

        self.assertEqual(result, {
            "status": "ok", "resource": "gateway_ipv6_ip_passthrough",
            "scope": "gateway_ipv6_ip_passthrough", "site_ref": site_ref,
            "gateway_ref": gateway_ref, "data": {"enable": False},
        })
        self.assertNotIn("omit-this", json.dumps(result))
        self.assertEqual(self.connections[0].calls[0][:2], (
            "GET", "/openapi/v1/controller_1/sites/site-1/gateways/00:11:22:33:44:55/network/ipv6",
        ))

    def test_gateway_ipv6_ip_passthrough_rejects_non_boolean_and_unknown_gateway(self) -> None:
        site_ref, gateway_ref = "a" * 24, "b" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        self.client._gateway_macs_by_site_ref[site_ref] = {
            gateway_ref: "00:11:22:33:44:55",
        }
        for value in (1, "false", None):
            with self.subTest(enable=value):
                self.queue_responses([{"errorCode": 0, "result": {"enable": value}}])
                with patch.object(self.client, "_access_token", return_value="fixture-token"):
                    with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                        self.client.read_gateway_ipv6_ip_passthrough(site_ref, gateway_ref)

        with patch.object(self.client, "_access_token", return_value="fixture-token"):
            with self.assertRaisesRegex(OpenApiError, "gateway_ref_unknown"):
                self.client.read_gateway_ipv6_ip_passthrough(site_ref, "c" * 24)
        self.assertEqual(sum(len(connection.calls) for connection in self.connections), 3)

    def test_ssid_inventory_is_paginated_opaque_and_redacted(self) -> None:
        self.client._site_ids_by_ref["a" * 24] = "site-1"
        rows = [
            {"id": "ssid-1", "ssidId": "legacy-id", "name": "Secret WiFi", "description": True,
             "chooseDevices": 2, "band": 7, "guestNetEnable": False, "security": 3,
             "broadcast": True, "vlanEnable": True, "vlanId": 44, "vlanPoolIds": "44,45",
             "password": "secret-password", "mac": "00:11:22:33:44:55", "ip": "192.0.2.1"},
            {"id": "ssid-2", "name": "Another private name", "description": False},
        ]
        self.queue_responses([self.token_payload(), self.grid(rows[:1], 1, 2), self.grid(rows[1:], 2, 2)])
        result = self.client.list_ssids("a" * 24)
        self.assertEqual(result["count"], 2)
        item = result["items"][0]
        self.assertEqual(item["ssid_ref"], self.client._opaque_ref("ssid", "site-1:ssid-1"))
        self.assertEqual(item["band"], 7)
        self.assertTrue(item["enabled"])
        rendered = json.dumps(result)
        for secret in ("ssid-1", "legacy-id", "Secret WiFi", "Another private name", "secret-password",
                       "00:11:22:33:44:55", "192.0.2.1", "44,45"):
            self.assertNotIn(secret, rendered)
        self.assertEqual(self.connections[1].calls[0][1],
                         "/openapi/v2/controller_1/sites/site-1/wireless-network/ssids?page=1&pageSize=2")
        self.assertEqual(self.connections[2].calls[0][1],
                         "/openapi/v2/controller_1/sites/site-1/wireless-network/ssids?page=2&pageSize=2")

    def test_ssid_rows_reject_invalid_types(self) -> None:
        self.client._site_ids_by_ref["a" * 24] = "site-1"
        for row in ({"id": "ssid-1", "band": True}, {"id": "ssid-1", "broadcast": 1}, {"name": "missing id"}):
            with self.subTest(row=row):
                self.queue_responses([self.token_payload(), self.grid([row], 1, 1)])
                with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                    self.client.list_ssids("a" * 24)

    def test_group_ssid_detail_uses_real_inventories_and_redacts_detail(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        group_ref = self.client._opaque_ref("wlan", "site-1:group-private")
        ssid_ref = self.client._opaque_ref("ssid", "site-1:ssid-private")
        group_row = {"id": "group-private", "wlanId": "group-private",
                     "name": "private group", "primary": True, "clone": False,
                     "resource": 0}
        ssid_row = {"id": "ssid-private", "ssidId": "ssid-private",
                    "name": "private SSID", "band": 3, "security": 3,
                    "description": True, "chooseDevices": 1}
        member_row = {"id": "ssid-private", "ssidId": "ssid-private",
                      "name": "private SSID"}
        detail = {"ssidEnable": True, "band": 3, "deviceType": 1,
                  "name": "private SSID", "pskSetting": {"securityKey": "secret"}}
        fixtures = [
            self.token_payload(),
            {"errorCode": 0, "result": {"gridWlanGroup": {
                "data": [group_row], "totalRows": 1, "currentPage": 1,
                "currentSize": 1}}},
            self.token_payload(),
            self.grid([ssid_row], 1, 1),
            self.token_payload(),
            self.grid([member_row], 1, 1),
            {"errorCode": 0, "result": detail},
        ]
        self.queue_responses(fixtures)
        result = self.client.read_site_wlan_group_ssid_config_summary(
            site_ref, group_ref, ssid_ref)
        self.assertTrue(result["ssid_enabled"])
        self.assertEqual(result["band_enabled"],
                         {"2.4ghz": True, "5ghz": True, "6ghz": False})
        rendered = json.dumps(result)
        for private in ("ssid-private", "group-private", "private SSID", "secret"):
            self.assertNotIn(private, rendered)
        paths = [call[1] for connection in self.connections
                 for call in connection.calls]
        self.assertEqual(sum(path.endswith("/wireless-network/wlans?page=1&pageSize=2")
                             for path in paths), 1)
        self.assertEqual(sum(path.endswith("/wireless-network/ssids?page=1&pageSize=2")
                             for path in paths), 1)
        self.assertEqual(sum("/wireless-network/wlans/group-private/ssids?page=1&pageSize=100"
                             in path for path in paths), 1)
        self.assertEqual(sum(path.endswith(
            "/wireless-network/wlans/group-private/ssids/ssid-private")
            for path in paths), 1)
        detail_path = ("/openapi/v1/controller_1/sites/site-1/wireless-network/"
                       "wlans/group-private/ssids/ssid-private")
        self.assertTrue(self.client._site_wlan_group_ssid_detail_request_valid(detail_path))
        for rejected in (
                detail_path.replace("/controller_1/", "/other-controller/"),
                detail_path + "?includeSecrets=true",
                detail_path + "/extra"):
            self.assertFalse(self.client._site_wlan_group_ssid_detail_request_valid(rejected))

    def test_group_ssid_detail_accepts_short_final_page_reported_as_page_size(self) -> None:
        site_ref = "a" * 24
        site_id = "site-1"
        group_id = "group-private"
        target_ssid_id = "member-100"
        self.client._site_ids_by_ref[site_ref] = site_id
        group_ref = self.client._opaque_ref("wlan", site_id + ":" + group_id)
        ssid_ref = self.client._opaque_ref("ssid", site_id + ":" + target_ssid_id)
        group_page = {"errorCode": 0, "result": {"gridWlanGroup": {
            "data": [{"id": group_id, "name": "private group"}],
            "totalRows": 1, "currentPage": 1, "currentSize": 1}}}
        ssid_page = self.grid([{"id": target_ssid_id, "name": "private SSID"}], 1, 1)
        first_rows = [{"id": f"member-{number:03d}", "ssidId": f"member-{number:03d}"}
                      for number in range(100)]
        first_members = {"errorCode": 0, "result": {
            "data": first_rows, "totalRows": 101, "currentPage": 1, "currentSize": 100}}
        short_final = {"errorCode": 0, "result": {
            "data": [{"id": target_ssid_id, "ssidId": target_ssid_id}],
            "totalRows": 101, "currentPage": 2, "currentSize": 100}}
        invalid_final = {"errorCode": 0, "result": {
            "data": [{"id": target_ssid_id, "ssidId": target_ssid_id}],
            "totalRows": 101, "currentPage": 2, "currentSize": 3}}
        detail = {"errorCode": 0, "result": {"ssidEnable": True, "band": 3,
                  "deviceType": 1, "name": "private SSID", "securityKey": "secret"}}

        for final_page, expected_error, expected_detail_count in (
                (short_final, None, 1), (invalid_final, "openapi_response_invalid", 0)):
            with self.subTest(expected_error=expected_error):
                client = OmadaOpenApiClient(self.config)
                client._site_ids_by_ref[site_ref] = site_id
                case_group_ref = client._opaque_ref("wlan", site_id + ":" + group_id)
                case_ssid_ref = client._opaque_ref("ssid", site_id + ":" + target_ssid_id)
                fixtures = [
                    self.token_payload(), group_page,
                    self.token_payload(), ssid_page,
                    self.token_payload(), first_members, final_page, detail,
                ]
                responses = iter(fixtures)
                connections = []

                def connect():
                    connection = self.respond(next(responses))
                    connections.append(connection)
                    return connection

                with patch.object(client, "_connection", side_effect=connect):
                    if expected_error is None:
                        projected = client.read_site_wlan_group_ssid_config_summary(
                            site_ref, case_group_ref, case_ssid_ref)
                        self.assertEqual(projected["status"], "ok")
                        self.assertFalse(projected["partial"])
                    else:
                        with self.assertRaisesRegex(OpenApiError, expected_error):
                            client.read_site_wlan_group_ssid_config_summary(
                                site_ref, case_group_ref, case_ssid_ref)

                paths = [call[1] for connection in connections for call in connection.calls]
                member_paths = [path for path in paths if "/wireless-network/wlans/" in path
                                and "/ssids?page=" in path]
                detail_paths = [path for path in paths if path.endswith(
                    f"/wireless-network/wlans/{group_id}/ssids/{target_ssid_id}")]
                self.assertEqual(len(member_paths), 2)
                self.assertEqual(len(detail_paths), expected_detail_count)

    def test_group_ssid_detail_rejects_unbound_or_unverified_membership(self) -> None:
        site_ref = "a" * 24
        group_id, ssid_id = "group-private", "ssid-private"
        cases = (
            ("not_member", [{"id": "other-ssid", "ssidId": "other-ssid"}], 1,
             "ssid_group_binding_unavailable"),
            ("incomplete_page", [{"id": ssid_id, "ssidId": ssid_id}], 2,
             "openapi_response_invalid"),
            ("conflicting_ids", [{"id": ssid_id, "ssidId": "other-ssid"}], 1,
             "openapi_response_invalid"),
        )
        for label, members, total, expected_error in cases:
            with self.subTest(label=label):
                client = OmadaOpenApiClient(self.config)
                client._site_ids_by_ref[site_ref] = "site-1"
                group_ref = client._opaque_ref("wlan", "site-1:" + group_id)
                ssid_ref = client._opaque_ref("ssid", "site-1:" + ssid_id)
                fixtures = [
                    self.token_payload(),
                    {"errorCode": 0, "result": {"gridWlanGroup": {
                        "data": [{"id": group_id, "name": "private group",
                                  "primary": True, "clone": False, "resource": 0}],
                        "totalRows": 1, "currentPage": 1, "currentSize": 1}}},
                    self.token_payload(),
                    self.grid([{"id": ssid_id, "name": "private SSID",
                                "band": 3, "security": 3}], 1, 1),
                    self.token_payload(),
                    self.grid(members, 1, total),
                ]
                responses = iter(fixtures)
                connections = []
                def connect():
                    connection = self.respond(next(responses))
                    connections.append(connection)
                    return connection
                with patch.object(client, "_connection", side_effect=connect):
                    with self.assertRaisesRegex(OpenApiError, expected_error):
                        client.read_site_wlan_group_ssid_config_summary(
                            site_ref, group_ref, ssid_ref)
                paths = [call[1] for connection in connections for call in connection.calls]
                detail_suffix = f"/wireless-network/wlans/{group_id}/ssids/{ssid_id}"
                self.assertFalse(any(path.endswith(detail_suffix) for path in paths))

    def test_ap_group_info_rejects_reserved_path_segments_and_keeps_dotted_ids(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        rows = [
            {"id": ".", "primary": False, "apNum": 0},
            {"id": "..", "primary": False, "apNum": 0},
            {"id": "group.v1", "primary": True, "apNum": 1},
        ]
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_read_pages_result", return_value={
                    "totalRows": 3, "data": rows,
                }):
            inventory = self.client.read_site_ap_group_summary(site_ref)
        self.assertEqual(len(inventory["groups"]), 1)
        self.assertEqual(inventory["group_ref_missing_rows"], 2)
        group_ref = inventory["groups"][0]["group_ref"]
        self.assertEqual(self.client._ap_group_ids_by_site_ref[site_ref][group_ref], "group.v1")
        for invalid_id in (".", ".."):
            path = f"/openapi/v1/controller_1/sites/site-1/ap-groups/{invalid_id}/info"
            self.assertFalse(self.client._site_ap_group_info_request_valid(path))
        valid_path = "/openapi/v1/controller_1/sites/site-1/ap-groups/group.v1/info"
        self.assertTrue(self.client._site_ap_group_info_request_valid(valid_path))

        with patch.object(self.client, "read_site_ap_group_summary",
                          return_value={"groups": [{"group_ref": group_ref}]}), \
                patch.object(self.client, "_request_json") as detail_request:
            self.client._ap_group_ids_by_site_ref[site_ref][group_ref] = ".."
            with self.assertRaisesRegex(OpenApiError, "openapi_response_invalid"):
                self.client.read_site_ap_group_info_summary(site_ref, group_ref)
        detail_request.assert_not_called()

        self.client._ap_group_ids_by_site_ref[site_ref][group_ref] = "group.v1"
        with patch.object(self.client, "read_site_ap_group_summary",
                          return_value={"groups": [{"group_ref": group_ref}]}), \
                patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={
                    "errorCode": 0,
                    "result": {"primary": True, "apNum": 1,
                               "remainingBinding": {"0": 1, "1": 2, "2": 3}},
                }) as detail_request:
            detail = self.client.read_site_ap_group_info_summary(site_ref, group_ref)
        self.assertEqual(detail["status"], "ok")
        self.assertEqual(detail_request.call_args.args[1], valid_path)

    def test_lte_wan_settings_use_fixed_site_path_and_redact_provider_values(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        source = {"portUuid": "parent-private", "portName": "private port",
                  "portDesc": "private description", "lteWanPortsConfig": [{
                      "portUuId": "port-private", "status": 3, "cardStatus": 4,
                      "mobileData": True, "dataRoaming": False, "networkMode": 4,
                      "bandMode": 1, "dialupSetting": {"networkSearch": 1,
                          "isp": "private carrier", "apnMode": 1, "apn": "private.apn"},
                  }]}
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": source}) as request:
            result = self.client.read_site_lte_wan_config_summary(site_ref)
        self.assertEqual(result["documented_modem_status_code_counts"]["3"], 1)
        self.assertEqual(result["configured_flags"]["mobile_data"]["enabled"], 1)
        self.assertIn("internet/lte/ports-config", request.call_args.args[1])
        rendered = repr(result)
        for private in ("parent-private", "private port", "private description",
                        "port-private", "private carrier", "private.apn"):
            self.assertNotIn(private, rendered)

    def test_nat_exception_reader_paginates_fixed_route_and_redacts_rule_data(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        row = {"id": "private-rule-id", "name": "private rule name", "status": True,
               "lanList": ["private-lan-id"], "interface": "private-wan-id",
               "description": "private rule description"}
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json", return_value={"result": {
                    "totalRows": 1, "currentPage": 1, "currentSize": 1,
                    "data": [row]}}) as request:
            result = self.client.read_site_nat_exception_summary(site_ref)
        self.assertEqual(result["rule_status_counts"]["enabled"], 1)
        self.assertEqual(result["lan_entry_count"], 1)
        self.assertIn("page=1&pageSize=100", request.call_args.args[1])
        self.assertIn("wired-networks/disable-nats", request.call_args.args[1])
        for private in ("private-rule-id", "private rule name", "private-lan-id",
                        "private-wan-id", "private rule description"):
            self.assertNotIn(private, repr(result))

    def test_nat_exception_reader_fetches_each_bounded_page(self) -> None:
        site_ref = "b" * 24
        self.client._site_ids_by_ref[site_ref] = "site-2"
        first_rows = [{"name": f"rule-{index}", "status": True,
                       "lanList": [], "interface": "wan"} for index in range(100)]
        second_rows = [{"name": "rule-last", "status": False,
                        "lanList": ["private-lan"], "interface": "wan"}]
        results = [
            {"totalRows": 101, "currentPage": 1, "currentSize": 100,
             "data": first_rows},
            {"totalRows": 101, "currentPage": 2, "currentSize": 1,
             "data": second_rows},
        ]
        with patch.object(self.client, "_access_token", return_value="token"), \
                patch.object(self.client, "_request_json",
                             side_effect=[{"result": item} for item in results]) as request:
            result = self.client.read_site_nat_exception_summary(site_ref)
        self.assertEqual(request.call_count, 2)
        self.assertIn("page=1&pageSize=100", request.call_args_list[0].args[1])
        self.assertIn("page=2&pageSize=100", request.call_args_list[1].args[1])
        self.assertEqual(result["reported_rule_count"], 101)
        self.assertEqual(result["returned_rule_count"], 101)
        self.assertEqual(result["rule_status_counts"]["disabled"], 1)

    def test_device_mac_integer_status_and_output_redaction(self) -> None:
        self.client._site_ids_by_ref["a" * 24] = "site-1"
        private = {"mac": "00:11:22:33:44:55", "status": 1,
                   "name": "Private device", "ip": "192.0.2.5",
                   "serialNumber": "serial-private", "model": "EAP",
                   "firmwareVersion": "1.2.3"}
        self.queue_responses([self.token_payload(), self.grid([private], 1, 1)])
        result = self.client.list_devices("a" * 24)
        rendered = json.dumps(result)
        self.assertEqual(result["items"][0]["state"], 1)
        self.assertEqual(result["items"][0]["model"], "EAP")
        self.assertEqual(result["items"][0]["firmware"], "1.2.3")
        for secret in ("00:11:22:33:44:55", "Private device", "192.0.2.5", "serial-private"):
            self.assertNotIn(secret, rendered)

    def test_client_dash_mac_reference_and_private_fields_redacted(self) -> None:
        self.client._site_ids_by_ref["a" * 24] = "site-1"
        row = {"mac": "00-11-22-33-44-55", "name": "secret-name", "hostName": "secret-host",
               "vendor": "secret-vendor", "ip": "192.0.2.4", "ssid": "secret-ssid",
               "apName": "secret-ap", "wireless": True, "channel": 36, "rssi": -52,
               "snr": 42, "rxRate": 1200, "txRate": 900, "healthScore": 98,
               "active": True, "lastSeen": 1234}
        self.queue_responses([self.token_payload(), self.grid([row], 1, 1)])
        result = self.client.list_clients("a" * 24)
        item = result["items"][0]
        self.assertEqual(result["count"], 1)
        self.assertRegex(item["client_ref"], r"^[0-9a-f]{24}$")
        self.assertEqual(item["rssi"], -52)
        rendered = json.dumps(result)
        for secret in (row["mac"], row["name"], row["hostName"], row["vendor"], row["ip"], row["ssid"], row["apName"]):
            self.assertNotIn(secret, rendered)

    def test_client_rows_with_invalid_mac_or_diagnostic_type_rejected(self) -> None:
        self.client._site_ids_by_ref["a" * 24] = "site-1"
        for row in ({"mac": "not-a-mac"}, {"mac": "00:11:22:33:44:55", "rssi": "strong"}):
            with self.subTest(row=row):
                self.queue_responses([self.token_payload(), self.grid([row], 1, 1)])
                with self.assertRaises(OpenApiError) as ctx:
                    self.client.list_clients("a" * 24)
                self.assertEqual(ctx.exception.code, "openapi_response_invalid")

    def test_site_entity_summary_uses_inventory_bound_fixed_get(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        entity = {
            "siteId": "site-1", "name": "Private site", "type": 1,
            "tagIds": ["private-tag"], "region": "Private region",
            "timeZone": "Secret/Zone", "ntpEnable": True,
            "ntpServers": ["private.ntp"], "dst": {"enable": True},
            "scenario": "private-scenario", "longitude": 5, "latitude": 8,
            "address": "Private address", "supportES": True, "supportL2": False,
        }
        self.queue_responses([self.token_payload(), {"errorCode": 0, "result": entity}])
        result = self.client.read_site_entity_summary(site_ref)
        self.assertEqual(result["resource"], "site_entity_summary")
        self.assertEqual(result["site_ref"], site_ref)
        self.assertEqual(result["data"]["site_tier"], "pro")
        self.assertTrue(result["data"]["ntp_enabled"])
        self.assertFalse(result["partial"])
        self.assertEqual(self.connections[1].calls[0][0], "GET")
        self.assertEqual(self.connections[1].calls[0][1],
                         "/openapi/v1/controller_1/sites/site-1")
        self.assertNotIn("Private", repr(result))
        self.assertNotIn("Secret/Zone", repr(result))

    def test_site_iptv_summary_uses_inventory_bound_fixed_get(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        self.queue_responses([self.token_payload(), {"errorCode": 0, "result": {
            "enable": True, "wanPortId": "private-wan", "mode": 0,
            "portConfig": [{"portId": "private-port", "type": 2}],
            "customConfig": None, "dslConfig": None}}])
        result = self.client.read_site_iptv_summary(site_ref)
        self.assertEqual(result["resource"], "site_iptv_summary")
        self.assertEqual(result["data"]["mode"], "bridge")
        self.assertFalse(result["partial"])
        self.assertEqual(self.connections[1].calls[0][0], "GET")
        self.assertEqual(self.connections[1].calls[0][1],
                         "/openapi/v1/controller_1/sites/site-1/setting/service/iptv")
        self.assertNotIn("private-wan", repr(result))
        self.assertNotIn("private-port", repr(result))

    def test_site_template_upnp_uses_template_inventory_reference(self) -> None:
        self.queue_responses([
            self.token_payload(),
            {"errorCode": 0, "result": {"totalRows": 1, "currentPage": 1,
             "currentSize": 1, "data": [{"id": "private-template-id"}]}},
            self.token_payload(),
            {"errorCode": 0, "result": {"enable": True,
             "wanPortIds": ["private-wan-id"], "networkIds": ["private-network-id"],
             "supportByDsLiteAndMapE": False}},
        ])
        inventory = self.client.list_site_templates()
        template_ref = inventory["items"][0]["site_template_ref"]
        result = self.client.read_site_template_upnp_summary(template_ref)
        self.assertEqual(result["resource"], "site_template_upnp_summary")
        self.assertEqual(result["data"], {"enabled": True, "wan_port_count": 1,
                         "network_count": 1, "supports_ds_lite_or_map_e": False})
        self.assertEqual(self.connections[3].calls[0][1],
                         "/openapi/v1/controller_1/sitetemplates/private-template-id/upnp")
        for value in ("private-wan-id", "private-network-id"):
            self.assertNotIn(value, repr(result))

    def test_site_template_igmp_uses_template_inventory_reference(self) -> None:
        self.queue_responses([
            self.token_payload(),
            {"errorCode": 0, "result": {"totalRows": 1, "currentPage": 1,
             "currentSize": 1, "data": [{"id": "private-template-id", "name": "Room",
                                           "type": 0, "bindSiteNum": 2,
                                           "settings": ["IPTV"]}]}},
            self.token_payload(),
            {"errorCode": 0, "result": {"enable": True, "version": 2,
                                         "wanPortId": "private-wan-id"}},
        ])
        inventory = self.client.list_site_templates()
        self.assertEqual(inventory["count"], 1)
        self.assertNotIn("private-template-id", repr(inventory))
        self.assertNotIn("Room", repr(inventory))
        template_ref = inventory["items"][0]["site_template_ref"]
        result = self.client.read_site_template_igmp_summary(template_ref)
        self.assertEqual(result["resource"], "site_template_igmp_summary")
        self.assertEqual(result["data"], {"enabled": True, "version": 2,
                         "wan_port_configured": True})
        self.assertEqual(self.connections[1].calls[0][1],
                         "/openapi/v1/controller_1/sitetemplates?page=1&pageSize=2")
        self.assertEqual(self.connections[3].calls[0][1],
                         "/openapi/v1/controller_1/sitetemplates/private-template-id/setting/service/iptv/igmp")
        self.assertNotIn("private-wan-id", repr(result))

    def test_site_template_ssh_uses_template_inventory_reference(self) -> None:
        self.queue_responses([
            self.token_payload(),
            {"errorCode": 0, "result": {"totalRows": 1, "currentPage": 1,
             "currentSize": 1, "data": [{"id": "private-template-id"}]}},
            self.token_payload(),
            {"errorCode": 0, "result": {"sshEnable": True, "sshServerPort": 2222,
                                         "layer3Access": False, "controllerSecret": "omit"}},
        ])
        inventory = self.client.list_site_templates()
        template_ref = inventory["items"][0]["site_template_ref"]
        result = self.client.read_site_template_ssh_summary(template_ref)
        self.assertEqual(result["resource"], "site_template_ssh_summary")
        self.assertEqual(result["data"], {"enabled": True,
                         "layer3_access_enabled": False, "server_port": 2222})
        self.assertTrue(result["partial"])
        self.assertEqual(self.connections[3].calls[0][1],
                         "/openapi/v1/controller_1/sitetemplates/private-template-id/ssh")
        self.assertNotIn("private-template-id", repr(result))
        self.assertNotIn("controllerSecret", repr(result))

    def test_site_template_iptv_uses_template_inventory_reference(self) -> None:
        self.queue_responses([
            self.token_payload(),
            {"errorCode": 0, "result": {"totalRows": 1, "currentPage": 1,
             "currentSize": 1, "data": [{"id": "private-template-id"}]}},
            self.token_payload(),
            {"errorCode": 0, "result": {"enable": True, "mode": 0,
             "wanPortId": "private-wan-id", "portConfig": [
                 {"portId": "private-port-id", "name": "LAN 3", "type": 2}],
             "customConfig": {"iptvVlanId": 123}, "featureDescription": [
                 {"feature": "private-feature", "description": "private description"}]}},
        ])
        template_ref = "abc123" + "d" * 18
        with patch.object(self.client, "_opaque_ref", return_value=template_ref):
            inventory = self.client.list_site_templates()
        template_ref = inventory["items"][0]["site_template_ref"]
        result = self.client.read_site_template_iptv_summary(template_ref)
        self.assertEqual(result["resource"], "site_template_iptv_summary")
        self.assertTrue(result["partial"])
        self.assertEqual(result["data"]["mode"], "bridge")
        self.assertEqual(result["data"]["port_type_counts"],
                         {"internet": 0, "iptv": 1, "ip_phone": 0})
        self.assertTrue(result["data"]["wan_port_configured"])
        self.assertEqual(self.connections[3].calls[0][1],
                         "/openapi/v1/controller_1/sitetemplates/private-template-id/setting/service/iptv/iptv")
        self.assertEqual(result["site_template_ref"], template_ref)
        self.assertEqual(result["data"], {
            "enabled": True, "mode": "bridge", "wan_port_configured": True,
            "custom_vlan_configured": True, "dsl_configured": None,
            "feature_description_count": 1,
            "port_type_counts": {"internet": 0, "iptv": 1, "ip_phone": 0},
            "port_count": 1,
        })
        for value in ("private-template-id", "private-wan-id", "private-port-id",
                      "LAN 3", "private-feature", "private description"):
            self.assertNotIn(value, repr(result))

    def test_site_template_iptv_service_uses_one_template_request(self) -> None:
        self.queue_responses([
            self.token_payload(),
            {"errorCode": 0, "result": {"totalRows": 1, "currentPage": 1,
             "currentSize": 1, "data": [{"id": "private-template-id"}]}},
            self.token_payload(),
            {"errorCode": 0, "result": {
                "igmpSetting": {"enable": True, "version": 2,
                                "wanPortId": "private-igmp-wan"},
                "iptvSetting": {"enable": True, "mode": 1,
                                "wanPortId": "private-iptv-wan",
                                "portConfig": [{"portId": "private-port", "type": 2}],
                                "customConfig": {"ipPhoneVlanId": 1300,
                                                 "ipPhoneVlanPriority": 2,
                                                 "iptvVlanId": 1301,
                                                 "iptvVlanPriority": 4}}}},
        ])
        inventory = self.client.list_site_templates()
        template_ref = inventory["items"][0]["site_template_ref"]
        result = self.client.read_site_template_iptv_settings_summary(template_ref)
        self.assertEqual(result["resource"], "site_template_iptv_settings_summary")
        self.assertFalse(result["partial"])
        self.assertEqual(result["data"]["igmp"]["version"], 2)
        self.assertEqual(result["data"]["iptv"]["port_type_counts"]["iptv"], 1)
        self.assertEqual(len(self.connections[3].calls), 1)
        self.assertEqual(self.connections[3].calls[0][1],
                         "/openapi/v1/controller_1/sitetemplates/private-template-id/setting/service/iptv")
        for value in ("private-template-id", "private-igmp-wan", "private-iptv-wan",
                      "private-port", "1300", "1301"):
            self.assertNotIn(value, repr(result))

    def test_unknown_site_template_reference_is_rejected(self) -> None:
        with self.assertRaises(OpenApiError):
            self.client.read_site_template_igmp_summary("a" * 24)

    def test_site_igmp_summary_uses_inventory_bound_fixed_get(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        self.queue_responses([self.token_payload(), {"errorCode": 0, "result": {
            "enable": True, "version": 3, "wanPortId": "private-wan",
            "virtualWanId": "private-virtual-wan"}}])
        result = self.client.read_site_igmp_summary(site_ref)
        self.assertEqual(result["resource"], "site_igmp_summary")
        self.assertEqual(result["data"]["version"], 3)
        self.assertFalse(result["partial"])
        self.assertEqual(self.connections[1].calls[0][0], "GET")
        self.assertEqual(self.connections[1].calls[0][1],
                         "/openapi/v1/controller_1/sites/site-1/setting/service/igmp")
        self.assertNotIn("private-wan", repr(result))
        self.assertNotIn("private-virtual-wan", repr(result))

    def test_site_mld_summary_uses_inventory_bound_fixed_get(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        self.queue_responses([self.token_payload(), {"errorCode": 0, "result": {
            "enable": True, "version": 2, "wanPortId": "private-wan-id"}}])
        result = self.client.read_site_mld_summary(site_ref)
        self.assertEqual(result["resource"], "site_mld_summary")
        self.assertEqual(result["data"]["version"], 2)
        self.assertFalse(result["partial"])
        self.assertEqual(self.connections[1].calls[0][0], "GET")
        self.assertEqual(self.connections[1].calls[0][1],
                         "/openapi/v1/controller_1/sites/site-1/setting/service/mld")
        self.assertNotIn("private-wan-id", repr(result))

    def test_site_ssh_summary_uses_inventory_bound_fixed_get(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        self.queue_responses([self.token_payload(), {"errorCode": 0, "result": {
            "sshEnable": True, "sshServerPort": 2222, "layer3Access": False}}])
        result = self.client.read_site_ssh_summary(site_ref)
        self.assertEqual(result["resource"], "site_ssh_summary")
        self.assertEqual(result["data"]["server_port"], 2222)
        self.assertFalse(result["partial"])
        self.assertEqual(self.connections[1].calls[0][0], "GET")
        self.assertEqual(self.connections[1].calls[0][1],
                         "/openapi/v1/controller_1/sites/site-1/ssh")

    def test_site_ssl_vpn_summary_uses_inventory_bound_fixed_get(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        setting = {"status": True, "servicePort": 443, "authType": 0,
                   "exitAtIdle": False, "totalTraffic": True,
                   "supportRadius": True, "existRadius": False,
                   "supportLDAP": False, "existLdap": False,
                   "supportByDsLiteAndMapE": True, "exitTime": 300,
                   "radiusSetting": None, "LDAPSetting": None,
                   "nameLockSetting": {"status": True}, "ipLockSetting": {"status": False}}
        self.queue_responses([self.token_payload(), {"errorCode": 0, "result": setting}])
        result = self.client.read_site_ssl_vpn_summary(site_ref)
        self.assertEqual(result["resource"], "site_ssl_vpn_summary")
        self.assertEqual(result["data"]["authentication_mode"], "local")
        self.assertFalse(result["partial"])
        self.assertEqual(self.connections[1].calls[0][0], "GET")
        self.assertEqual(self.connections[1].calls[0][1],
                         "/openapi/v1/controller_1/sites/site-1/vpn/ssl-vpn-server/setting")

    def test_site_gre_tunnel_summary_uses_inventory_bound_fixed_get(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        setting = {"greEnable": True, "tunnelMtu": 1400, "interval": 30,
                   "maxCount": 5, "primaryAddress": "198.51.100.1",
                   "secondaryAddress": "2001:db8::1"}
        self.queue_responses([self.token_payload(), {"errorCode": 0, "result": setting}])
        result = self.client.read_site_gre_tunnel_summary(site_ref)
        self.assertEqual(result["resource"], "site_gre_tunnel_summary")
        self.assertEqual(result["data"]["tunnel_mtu"], 1400)
        self.assertFalse(result["partial"])
        self.assertEqual(self.connections[1].calls[0][0], "GET")
        self.assertEqual(self.connections[1].calls[0][1],
                         "/openapi/v1/controller_1/sites/site-1/vpn/gre-tunnel")
        self.assertNotIn("198.51.100.1", repr(result))
        self.assertNotIn("2001:db8::1", repr(result))

    def test_site_upnp_summary_uses_inventory_bound_fixed_get(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        setting = {"enable": True, "wanPortIds": ["wan-secret"],
                   "networkIds": ["network-secret"], "supportByDsLiteAndMapE": False}
        self.queue_responses([self.token_payload(), {"errorCode": 0, "result": setting}])
        result = self.client.read_site_upnp_summary(site_ref)
        self.assertEqual(result["resource"], "site_upnp_summary")
        self.assertEqual(result["data"]["wan_port_count"], 1)
        self.assertFalse(result["partial"])
        self.assertEqual(self.connections[1].calls[0][0], "GET")
        self.assertEqual(self.connections[1].calls[0][1],
                         "/openapi/v1/controller_1/sites/site-1/upnp")
        self.assertNotIn("wan-secret", repr(result))
        self.assertNotIn("network-secret", repr(result))

    def test_site_reference_permissions_and_unknown_reference(self) -> None:
        for candidate in ("", "../site", "A" * 24, 42):
            with self.subTest(candidate=candidate), self.assertRaises(OpenApiError) as ctx:
                self.client.list_devices(candidate)  # type: ignore[arg-type]
            self.assertEqual(ctx.exception.code, "site_ref_invalid")
        with self.assertRaises(OpenApiError) as ctx:
            self.client.list_devices("b" * 24)
        self.assertEqual(ctx.exception.code, "site_ref_unknown")
        self.assertEqual(self.connections, [])

    def test_references_are_stable_only_within_one_process_client(self) -> None:
        first = self.client._opaque_ref("device", "00:11:22:33:44:55")
        self.assertEqual(first, self.client._opaque_ref("device", "00:11:22:33:44:55"))
        other = OmadaOpenApiClient(self.config)
        self.assertNotEqual(first, other._opaque_ref("device", "00:11:22:33:44:55"))

    def test_response_errors_are_stable_and_redacted(self) -> None:
        cases = [
            (self.token_payload(), 401, "application/json", "openapi_authentication_failed"),
            (self.token_payload(), 403, "application/json", "openapi_permission_denied"),
            (self.token_payload(), 200, "text/plain", "openapi_content_type_invalid"),
            ({"errorCode": -1202, "msg": "sensitive detail"}, 200,
             "application/json", "openapi_permission_denied"),
            ({"errorCode": 123, "msg": "sensitive detail"}, 200,
             "application/json", "openapi_rejected"),
        ]
        for payload, status, content_type, code in cases:
            with self.subTest(code=code):
                self.respond(payload, status, content_type)
                connection = self.connections[-1]
                with patch.object(self.client, "_connection", return_value=connection):
                    with self.assertRaises(OpenApiError) as ctx:
                        self.client._request_json("POST", self.client.TOKEN_PATH)
                self.assertEqual(ctx.exception.code, code)
                self.assertNotIn("sensitive detail", str(ctx.exception))

        with patch.object(self.client, "_request_json", return_value={
            "errorCode": 0, "result": {"accessToken": "bad\ntoken"},
        }):
            with self.assertRaises(OpenApiError) as ctx:
                self.client._access_token()
        self.assertEqual(ctx.exception.code, "openapi_authentication_failed")

    def test_pagination_metadata_must_match_request(self) -> None:
        self.queue_responses([self.token_payload(), self.grid([], 2, 0)])
        with self.assertRaises(OpenApiError) as ctx:
            self.client.list_sites()
        self.assertEqual(ctx.exception.code, "openapi_response_invalid")

    def test_current_size_can_report_requested_page_size(self) -> None:
        final_page = self.grid([{"siteId": "site-1"}], 1, 1)
        final_page["result"]["currentSize"] = self.config.page_size  # type: ignore[index]
        self.queue_responses([self.token_payload(), final_page])
        self.assertEqual(self.client.list_sites()["count"], 1)

    def test_configuration_size_and_pagination_boundaries(self) -> None:
        for field, value in (("page_size", 0), ("page_size", 201),
                             ("max_pages", 0), ("max_pages", 21),
                             ("max_response_bytes", 1023),
                             ("max_response_bytes", 1_048_577)):
            with self.subTest(field=field, value=value), self.assertRaises(OpenApiError):
                OpenApiConfig("https://controller.example", "controller_1", "id", "secret",
                              cert_sha256="a" * 64, **{field: value})

    def test_oversized_body_and_unapproved_route_are_rejected(self) -> None:
        self.config = OpenApiConfig("https://controller.example", "controller_1", self.client_id,
                                    self.client_secret, cert_sha256="a" * 64,
                                    max_response_bytes=1024)
        self.client = OmadaOpenApiClient(self.config)
        connection = self.respond({"x": "a" * 1100})
        with patch.object(self.client, "_connection", return_value=connection):
            with self.assertRaises(OpenApiError) as ctx:
                self.client._request_json("POST", self.client.TOKEN_PATH)
        self.assertEqual(ctx.exception.code, "openapi_response_too_large")
        with self.assertRaises(OpenApiError) as ctx:
            self.client._request_json("GET", "/openapi/v1/controller_1/users")
        self.assertEqual(ctx.exception.code, "openapi_path_rejected")

    def test_site_wlan_optimizer_start_and_cancel_are_not_guarded_writes(self) -> None:
        paths = (
            "/openapi/v1/controller_1/sites/site_1/cmd/rfPlanning/optimization",
            "/openapi/v1/controller_1/sites/site_1/cmd/rfPlanning/rrmOptimization",
            "/openapi/v1/controller_1/sites/site_1/cmd/rfPlanning/cancel",
        )
        for path in paths:
            with self.subTest(path=path), self.assertRaises(OpenApiError) as ctx:
                self.client._request_json("POST", path, body=b"{}")
            self.assertEqual(ctx.exception.code, "openapi_path_rejected")

    def test_certificate_pin_is_checked_before_request(self) -> None:
        certificate = b"synthetic-certificate"
        expected_pin = hashlib.sha256(certificate).hexdigest()

        class Connection:
            closed = False

            def __init__(self, *_args: object, **_kwargs: object) -> None:
                self.sock = self

            def connect(self) -> None:
                pass

            def getpeercert(self, *, binary_form: bool) -> bytes:
                self_binary = binary_form
                assert self_binary
                return certificate

            def close(self) -> None:
                self.closed = True

        with patch("app.openapi.http.client.HTTPSConnection", Connection):
            good = OmadaOpenApiClient(OpenApiConfig(
                "https://controller.example", "controller_1", "id", "secret",
                cert_sha256=expected_pin,
            ))._connection()
            self.assertFalse(good.closed)
            self.assertIs(good._omada_tls_verified, True)
            good.close()
            with self.assertRaises(OpenApiError) as ctx:
                self.client._connection()
        self.assertEqual(ctx.exception.code, "controller_certificate_changed")

    def test_system_ca_mode_uses_default_context(self) -> None:
        context = object()
        seen: list[object] = []

        class Connection:
            def __init__(self, *_args: object, **kwargs: object) -> None:
                seen.append(kwargs["context"])
                self.sock = None

            def connect(self) -> None:
                pass

            def close(self) -> None:
                pass

        config = OpenApiConfig("https://controller.example", "controller_1", "id",
                               "secret", tls_trust="system_ca")
        with patch("app.openapi.ssl.create_default_context", return_value=context), \
             patch("app.openapi.http.client.HTTPSConnection", Connection):
            connection = OmadaOpenApiClient(config)._connection()
        self.assertEqual(seen, [context])
        self.assertIs(connection._omada_tls_verified, True)


    def test_site_stack_connections_summary_reads_fixed_stack_and_lldp_paths(self) -> None:
        site_ref = "a" * 24
        switch_ref = "b" * 24
        mac = "aa:bb:cc:dd:ee:ff"
        self.client._site_ids_by_ref[site_ref] = "site-1"
        self.client._switch_macs_by_site_ref[site_ref] = {switch_ref: mac}
        stack_rows = [{"id": "stack-1", "status": 0, "member": [{"mac": mac}]}]
        neighbor_rows = [{"portId": 3, "deviceId": "unexposed"}]
        with (patch.object(self.client, "list_devices", return_value={"items": []}) as inventory,
              patch.object(self.client, "_access_token", return_value="token"),
              patch.object(self.client, "_read_bounded_grid_rows",
                           side_effect=[(stack_rows, 0), (neighbor_rows, 0)]) as reads):
            result = self.client.read_site_stack_connections_summary(site_ref)
        self.assertEqual(inventory.call_args.args, (site_ref,))
        self.assertEqual(reads.call_args_list[0].args, (
            "/openapi/v1/controller_1/sites/site-1/stacks", "token", 32))
        self.assertEqual(reads.call_args_list[1].args, (
            "/openapi/v1/controller_1/sites/site-1/stack/stack-1/lldp-neighbors",
            "token", 64))
        self.assertEqual(result["resource"], "site_stack_connections_summary")
        self.assertEqual(result["data"]["stacks"][0]["member_switch_refs"], [switch_ref])
    def test_bounded_grid_reader_reports_rows_beyond_its_limit(self) -> None:
        with patch.object(self.client, "_request_json", side_effect=[
                {"result": {"data": [1, 2], "totalRows": 5,
                            "currentPage": 1, "currentSize": 2}},
                {"result": {"data": [3, 4], "totalRows": 5,
                            "currentPage": 2, "currentSize": 2}},
        ]) as request:
            rows, omitted = self.client._read_bounded_grid_rows(
                "/openapi/v1/controller/sites/site/stacks", "token", 4)
        self.assertEqual(rows, [1, 2, 3, 4])
        self.assertEqual(omitted, 1)
        self.assertEqual([call.args[1] for call in request.call_args_list], [
            "/openapi/v1/controller/sites/site/stacks?page=1&pageSize=2",
            "/openapi/v1/controller/sites/site/stacks?page=2&pageSize=2",
        ])
    def test_stack_list_and_neighbor_paths_are_fixed_and_bounded(self) -> None:
        allowed = (
            "/openapi/v1/controller_1/sites/site-1/stacks?page=1&pageSize=32",
            "/openapi/v1/controller_1/sites/site-1/stack/stack_1/lldp-neighbors?page=1&pageSize=64",
        )
        with patch.object(self.client, "_connection",
                          side_effect=OpenApiError("connection_reached")):
            for path in allowed:
                with self.subTest(path=path), self.assertRaisesRegex(
                        OpenApiError, "connection_reached"):
                    self.client._request_json("GET", path, token="token")
            rejected = (
                allowed[0].replace("pageSize=32", "pageSize=33"),
                allowed[1].replace("pageSize=64", "pageSize=65"),
                allowed[0].replace("controller_1", "other-controller"),
            )
            for path in rejected:
                with self.subTest(path=path), self.assertRaisesRegex(
                        OpenApiError, "openapi_path_rejected"):
                    self.client._request_json("GET", path, token="token")
    def test_controller_backup_inventory_summary_combines_fixed_list_with_existing_reads(self) -> None:
        payload = {"result": {"fileList": [
            {"fileName": "private-backup.cfg", "backupTime": 1_800_000_000_000,
             "size": 100},
        ]}}
        with (patch.object(self.client, "_access_token", return_value="token"),
              patch.object(self.client, "_request_json", return_value=payload) as request,
              patch.object(self.client, "read_controller_backup_schedule", return_value={
                  "partial": False, "data": {"enabled": True, "schedule_configured": True}}),
              patch.object(self.client, "read_controller_backup_result", return_value={
                  "partial": False, "data": {"status": "idle_or_finished"}})):
            result = self.client.read_controller_backup_inventory_summary()
        request.assert_called_once_with(
            "GET", "/openapi/v1/controller_1/maintenance/backup/files", token="token")
        self.assertEqual(result["resource"], "controller_backup_inventory_summary")
        self.assertEqual(result["backup_file_count"], 1)
        self.assertNotIn("private-backup.cfg", repr(result))
    def test_controller_backup_files_path_is_controller_bound(self) -> None:
        path = "/openapi/v1/controller_1/maintenance/backup/files"
        with patch.object(self.client, "_connection",
                          side_effect=OpenApiError("connection_reached")):
            with self.assertRaisesRegex(OpenApiError, "connection_reached"):
                self.client._request_json("GET", path, token="token")
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json(
                    "GET", path.replace("controller_1", "other-controller"), token="token")
    def test_site_backup_inventory_summary_uses_only_the_selected_site(self) -> None:
        site_ref = "a" * 24
        self.client._site_ids_by_ref[site_ref] = "site-1"
        payloads = [
            {"result": {"fileList": [
                {"fileName": "private-site-file", "backupTime": 1_800_000_000_000,
                 "size": 250}]}},
            {"result": {"status": 0}},
        ]
        with (patch.object(self.client, "list_sites", return_value={"items": []}) as sites,
              patch.object(self.client, "_access_token", return_value="token"),
              patch.object(self.client, "_request_json", side_effect=payloads) as request,
              patch.object(self.client, "read_controller_backup_schedule", return_value={
                  "partial": False, "data": {"schedule_configured": True}})):
            result = self.client.read_site_backup_inventory_summary(site_ref)
        sites.assert_called_once_with()
        self.assertEqual([call.args[1] for call in request.call_args_list], [
            "/openapi/v1/controller_1/sites/site-1/maintenance/backup/files",
            "/openapi/v1/controller_1/sites/site-1/backup/result",
        ])
        self.assertEqual(result["resource"], "site_backup_inventory_summary")
        self.assertEqual(result["source_scope"], "selected_site_file_list_response")
        self.assertNotIn("private-site-file", repr(result))

    def test_site_backup_inventory_summary_direct_import_fallback(self) -> None:
        app_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "app")
        module_name = "_omada_direct_openapi_test"
        spec = importlib.util.spec_from_file_location(
            module_name, os.path.join(app_dir, "openapi.py"))
        self.assertIsNotNone(spec)
        self.assertIsNotNone(spec.loader)
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        sys.path.insert(0, app_dir)
        try:
            spec.loader.exec_module(module)
            client = module.OmadaOpenApiClient(self.config)
            site_ref = "a" * 24
            client._site_ids_by_ref[site_ref] = "site-1"
            payloads = [
                {"result": {"fileList": [
                    {"fileName": "private-site-file", "backupTime": 1_800_000_000_000,
                     "size": 250}]}},
                {"result": {"status": 0}},
            ]
            with (patch.object(client, "list_sites", return_value={"items": []}),
                  patch.object(client, "_access_token", return_value="token"),
                  patch.object(client, "_request_json", side_effect=payloads) as request,
                  patch.object(client, "read_controller_backup_schedule", return_value={
                      "partial": False, "data": {"schedule_configured": True}})):
                result = client.read_site_backup_inventory_summary(site_ref)
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["resource"], "site_backup_inventory_summary")
            self.assertEqual(len(request.call_args_list), 2)
            self.assertNotIn("private-site-file", repr(result))
        finally:
            sys.path.remove(app_dir)
            sys.modules.pop(module_name, None)

    def test_site_voucher_all_time_path_is_controller_bound(self) -> None:
        allowed = (
            "/openapi/v1/controller_1/sites/site-1/"
            "hotspot/vouchers/statistics/summary")
        with patch.object(self.client, "_connection",
                          side_effect=OpenApiError("connection_reached")):
            with self.assertRaisesRegex(OpenApiError, "connection_reached"):
                self.client._request_json("GET", allowed, token="token")
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json(
                    "GET", allowed.replace("controller_1", "other-controller"), token="token")

    def test_site_backup_list_paths_are_controller_bound(self) -> None:
        allowed = [
            "/openapi/v1/controller_1/sites/site-1/maintenance/backup/files",
            "/openapi/v1/controller_1/sites/site-1/backup/result",
        ]
        with patch.object(self.client, "_connection",
                          side_effect=OpenApiError("connection_reached")):
            for path in allowed:
                with self.subTest(path=path), self.assertRaisesRegex(
                        OpenApiError, "connection_reached"):
                    self.client._request_json("GET", path, token="token")
            for path in allowed:
                rejected = path.replace("controller_1", "other-controller")
                with self.subTest(path=rejected), self.assertRaisesRegex(
                        OpenApiError, "openapi_path_rejected"):
                    self.client._request_json("GET", rejected, token="token")

if __name__ == "__main__":
    unittest.main()
