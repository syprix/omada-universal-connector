import unittest

from app.operation_registry import Operation, OperationRegistry, RegistryError, REGISTRY
from app.mcp import _tool


class OperationRegistryTests(unittest.TestCase):
    def test_controller_device_adoption_tip_is_fixed_controller_read(self):
        operation = REGISTRY.get("controller_device_adoption_tip_summary")
        tool = _tool(operation)
        self.assertEqual(tool["name"], "omada_controller_device_adoption_tip_summary")
        self.assertEqual(tool["inputSchema"]["required"], [])
        self.assertEqual(tool["inputSchema"]["additionalProperties"], False)
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/controller/device-adoption-tip/summary")
        self.assertEqual(route.operation_id, "controller_device_adoption_tip_summary")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template, "/openapi/v1/{controller_id}/adopt-tip")
        self.assertEqual(dict(bindings), {})

    def test_controller_site_tag_reference_inventory_is_fixed_redacted_read(self):
        operation = REGISTRY.get("controller_site_tag_reference_inventory")
        tool = _tool(operation)
        self.assertEqual(tool["name"], "omada_controller_site_tag_reference_inventory")
        self.assertEqual(tool["inputSchema"]["required"], [])
        self.assertEqual(tool["inputSchema"]["additionalProperties"], False)
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        self.assertEqual(operation.max_items, 256)
        route, bindings = REGISTRY.match(
            "GET", "/v1/controller/site-tag-references/coverage")
        self.assertEqual(route.upstream_template, "/openapi/v1/{controller_id}/sites/tags")
        self.assertEqual(dict(bindings), {})

    def test_controller_placed_site_position_coverage_is_fixed_redacted_read(self):
        operation = REGISTRY.get("controller_placed_site_position_coverage")
        tool = _tool(operation)
        self.assertEqual(tool["name"], "omada_controller_placed_site_position_coverage")
        self.assertEqual(tool["inputSchema"]["required"], [])
        self.assertEqual(tool["inputSchema"]["additionalProperties"], False)
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        self.assertEqual(operation.max_response_bytes, 262_144)
        self.assertEqual(operation.max_items, 10_000)
        route, bindings = REGISTRY.match(
            "GET", "/v1/controller/placed-site-position-coverage")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/placed-site-position")
        self.assertEqual(dict(bindings), {})

    def test_controller_unplaced_site_position_coverage_is_fixed_page_read(self):
        operation = REGISTRY.get("controller_unplaced_site_position_coverage")
        tool = _tool(operation)
        self.assertEqual(tool["name"], "omada_controller_unplaced_site_position_coverage")
        self.assertEqual(tool["inputSchema"]["required"], [])
        self.assertEqual(tool["inputSchema"]["additionalProperties"], False)
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        self.assertEqual(operation.max_response_bytes, 262_144)
        self.assertEqual(operation.max_items, 100)
        route, bindings = REGISTRY.match(
            "GET", "/v1/controller/unplaced-site-position-coverage")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/unplaced-site-position")
        self.assertEqual(dict(bindings), {})

    def test_controller_client_correction_options_is_fixed_controller_read(self):
        operation = REGISTRY.get("controller_client_correction_options_summary")
        tool = _tool(operation)
        self.assertEqual(tool["name"], "omada_controller_client_correction_options_summary")
        self.assertEqual(tool["inputSchema"]["required"], [])
        self.assertEqual(tool["inputSchema"]["additionalProperties"], False)
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/controller/client-correction-options/summary")
        self.assertEqual(route.operation_id, "controller_client_correction_options_summary")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/correction-list")
        self.assertEqual(dict(bindings), {})

    def test_site_session_limit_enable_state_is_bound_to_selected_site(self):
        operation = REGISTRY.get("site_session_limit_enable_state")
        tool = _tool(operation)
        site_ref = "a" * 24
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertEqual(tool["inputSchema"]["additionalProperties"], False)
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/session-limit/enable-state")
        self.assertEqual(route.operation_id, "site_session_limit_enable_state")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/session-limit")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})

    def test_site_session_limit_rule_coverage_is_a_bounded_fixed_site_read(self):
        from app.openapi import OmadaOpenApiClient

        operation = REGISTRY.get("site_session_limit_rule_coverage")
        tool = _tool(operation)
        site_ref = "a" * 24
        self.assertEqual(tool["name"], "omada_site_session_limit_rule_coverage")
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertEqual(tool["inputSchema"]["additionalProperties"], False)
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/session-limit/rules/coverage")
        self.assertEqual(route.operation_id, "site_session_limit_rule_coverage")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/session-limit/rules")
        self.assertEqual(route.max_items, 100)
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
            "site_session_limit_rule_coverage"],
            "GET /v1/sites/{site_ref}/session-limit/rules/coverage")

    def test_site_mac_filtering_general_state_is_bound_to_selected_site(self):
        operation = REGISTRY.get("site_mac_filtering_general_state")
        tool = _tool(operation)
        site_ref = "a" * 24
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertEqual(tool["inputSchema"]["additionalProperties"], False)
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/mac-filtering/general-state")
        self.assertEqual(route.operation_id, "site_mac_filtering_general_state")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/mac-filter")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})

    def test_site_device_model_whitelist_coverage_maps_capability_route(self):
        from app.openapi import OmadaOpenApiClient

        operation = REGISTRY.get("site_device_model_whitelist_coverage")
        tool = _tool(operation)
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        self.assertEqual(
            dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
                "site_device_model_whitelist_coverage"],
            "GET /v1/sites/{site_ref}/devices/model-whitelist-coverage")

    def test_site_oui_profile_list_is_fixed_site_read(self):
        from app.openapi import OmadaOpenApiClient

        operation = REGISTRY.get("site_oui_profile_list_summary")
        tool = _tool(operation)
        site_ref = "a" * 24
        self.assertEqual(tool["name"], "omada_site_oui_profile_list_summary")
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/oui-profiles/summary")
        self.assertEqual(route.operation_id, "site_oui_profile_list_summary")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/oui-profiles")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        self.assertEqual(
            dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
                "site_oui_profile_list_summary"],
            "GET /v1/sites/{site_ref}/oui-profiles/summary")

    def test_site_group_profiles_coverage_is_fixed_site_read(self):
        from app.openapi import OmadaOpenApiClient

        operation = REGISTRY.get("site_group_profiles_coverage")
        tool = _tool(operation)
        site_ref = "a" * 24
        self.assertEqual(tool["name"], "omada_site_group_profiles_coverage")
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/group-profiles/coverage")
        self.assertEqual(route.operation_id, "site_group_profiles_coverage")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/profiles/groups")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        self.assertEqual(route.max_items, 500)
        self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
            "site_group_profiles_coverage"],
            "GET /v1/sites/{site_ref}/group-profiles/coverage")

    def test_site_ppsk_profile_inventory_is_a_fixed_site_read(self):
        from app.openapi import OmadaOpenApiClient

        operation = REGISTRY.get("site_ppsk_profile_inventory")
        tool = _tool(operation)
        site_ref = "a" * 24
        self.assertEqual(tool["name"], "omada_site_ppsk_profile_inventory")
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertEqual(tool["inputSchema"]["additionalProperties"], False)
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/ppsk-profiles/coverage")
        self.assertEqual(route.operation_id, "site_ppsk_profile_inventory")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/ppsk-profiles")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
            "site_ppsk_profile_inventory"],
            "GET /v1/sites/{site_ref}/ppsk-profiles/coverage")

    def test_site_access_control_policy_coverage_is_a_fixed_site_read(self):
        from app.openapi import OmadaOpenApiClient

        operation = REGISTRY.get("site_access_control_policy_coverage")
        tool = _tool(operation)
        site_ref = "a" * 24
        self.assertEqual(tool["name"], "omada_site_access_control_policy_coverage")
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertEqual(tool["inputSchema"]["additionalProperties"], False)
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/access-control/policy-coverage")
        self.assertEqual(route.operation_id, "site_access_control_policy_coverage")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/setting/access-control")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
            "site_access_control_policy_coverage"],
            "GET /v1/sites/{site_ref}/access-control/policy-coverage")

    def test_site_portal_inventory_coverage_is_fixed_site_capability(self):
        from app.openapi import OmadaOpenApiClient

        operation = REGISTRY.get("site_portal_inventory_coverage")
        tool = _tool(operation)
        site_ref = "a" * 24
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/portals/coverage")
        self.assertEqual(route.operation_id, "site_portal_inventory_coverage")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/portals")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        self.assertEqual(
            dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
                "site_portal_inventory_coverage"],
            "GET /v1/sites/{site_ref}/portals/coverage")

    def test_site_portal_logout_enabled_coverage_is_a_fixed_site_read(self):
        from app.openapi import OmadaOpenApiClient

        operation = REGISTRY.get("site_portal_logout_enabled_coverage")
        tool = _tool(operation)
        site_ref = "a" * 24
        self.assertEqual(tool["name"], "omada_site_portal_logout_enabled_coverage")
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertFalse(tool["inputSchema"]["additionalProperties"])
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/portals/logout-enabled-coverage")
        self.assertEqual(route.operation_id, "site_portal_logout_enabled_coverage")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/portals/logout-enabled")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
            "site_portal_logout_enabled_coverage"],
            "GET /v1/sites/{site_ref}/portals/logout-enabled-coverage")

    def test_site_documented_url_presence_is_a_fixed_redacted_site_read(self):
        from app.openapi import OmadaOpenApiClient

        operation = REGISTRY.get("site_documented_url_presence")
        tool = _tool(operation)
        site_ref = "a" * 24
        self.assertEqual(tool["name"], "omada_site_documented_url_presence")
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertFalse(tool["inputSchema"]["additionalProperties"])
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/documented-url-presence")
        self.assertEqual(route.operation_id, "site_documented_url_presence")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/url")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
            "site_documented_url_presence"],
            "GET /v1/sites/{site_ref}/documented-url-presence")

    def test_site_device_model_whitelist_coverage_is_bound_to_selected_site(self):
        operation = REGISTRY.get("site_device_model_whitelist_coverage")
        tool = _tool(operation)
        site_ref = "a" * 24
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertEqual(tool["inputSchema"]["additionalProperties"], False)
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/devices/model-whitelist-coverage")
        self.assertEqual(route.operation_id, "site_device_model_whitelist_coverage")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/device-white-list")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})

    def test_topology_snapshot_and_gateway_qos_profiles_are_site_bound(self):
        site_ref = "a" * 24
        cases = (
            ("site_topology_snapshot_summary",
             f"/v1/sites/{site_ref}/topology/snapshot-summary"),
            ("site_gateway_qos_service_profiles_summary",
             f"/v1/sites/{site_ref}/gateway-qos/service-profiles/summary"),
            ("site_gateway_qos_service_reference_inventory",
             f"/v1/sites/{site_ref}/gateway-qos/service-references/summary"),
        )
        for operation_id, path in cases:
            operation = REGISTRY.get(operation_id)
            self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
            route, bindings = REGISTRY.match("GET", path)
            self.assertEqual(route.operation_id, operation_id)
            self.assertEqual(dict(bindings), {"site_ref": site_ref})

    def test_site_bridge_device_summary_is_site_bound(self):
        operation = REGISTRY.get("site_bridge_device_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match("GET", "/v1/sites/" + "a" * 24 +
                                         "/bridge-devices/summary")
        self.assertEqual(route.operation_id, "site_bridge_device_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_upnp_template_comparison_requires_both_selected_refs(self):
        operation = REGISTRY.get("site_upnp_template_comparison")
        self.assertEqual(_tool(operation)["inputSchema"]["required"],
                         ["site_ref", "site_template_ref"])
        path = "/v1/sites/" + "a" * 24 + "/settings/upnp/compare/" + "b" * 24
        route, bindings = REGISTRY.match("GET", path)
        self.assertEqual(route.operation_id, "site_upnp_template_comparison")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24,
                                          "site_template_ref": "b" * 24})

    def test_site_wan_qos_summary_is_a_site_bound_read(self):
        operation = REGISTRY.get("site_wan_qos_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match("GET", "/v1/sites/" + "a" * 24 + "/wan-qos-summary")
        self.assertEqual(route.operation_id, "site_wan_qos_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_vpn_server_status_summary_requires_protocol(self):
        operation = REGISTRY.get("site_vpn_server_status_summary")
        schema = _tool(operation)["inputSchema"]
        self.assertEqual(schema["required"], ["site_ref", "vpn_type"])
        self.assertEqual(schema["properties"]["vpn_type"]["type"], "integer")

    def test_site_vpn_client_status_summary_requires_documented_protocol(self):
        operation = REGISTRY.get("site_vpn_client_status_summary")
        schema = _tool(operation)["inputSchema"]
        self.assertEqual(schema["required"], ["site_ref", "vpn_type"])
        self.assertEqual(schema["properties"]["vpn_type"]["enum"], [0, 1, 3, 4])

    def test_site_ipsec_failover_summary_is_a_site_bound_read(self):
        operation = REGISTRY.get("site_ipsec_failover_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/ipsec-failovers/summary")
        self.assertEqual(route.operation_id, "site_ipsec_failover_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_gateway_sim_sms_support_binds_site_and_gateway(self):
        operation = REGISTRY.get("site_gateway_sim_sms_support_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"],
                         ["site_ref", "gateway_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/gateways/" + "b" * 24 +
            "/sim-capabilities-summary")
        self.assertEqual(route.operation_id, "site_gateway_sim_sms_support_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "gateway_ref": "b" * 24})

    def test_site_vpn_s2s_status_summary_requires_documented_protocol(self):
        operation = REGISTRY.get("site_vpn_s2s_status_summary")
        schema = _tool(operation)["inputSchema"]
        self.assertEqual(schema["required"], ["site_ref", "vpn_type"])
        self.assertEqual(schema["properties"]["vpn_type"]["enum"], [2, 4])

    def test_site_ssid_topology_device_summary_binds_selected_ssid(self):
        operation = REGISTRY.get("site_ssid_topology_device_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"],
                         ["site_ref", "ssid_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/ssids/" + "b" * 24 +
            "/topology-device-summary")
        self.assertEqual(route.operation_id, "site_ssid_topology_device_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "ssid_ref": "b" * 24})

    def test_site_ap_topology_clients_summary_binds_selected_ap(self):
        operation = REGISTRY.get("site_ap_topology_clients_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"],
                         ["site_ref", "device_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/aps/" + "b" * 24 +
            "/topology-clients/summary")
        self.assertEqual(route.operation_id, "site_ap_topology_clients_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "device_ref": "b" * 24})

    def test_device_topology_client_inventory_binds_selected_device(self):
        operation = REGISTRY.get("device_topology_client_inventory_coverage")
        self.assertEqual(_tool(operation)["inputSchema"]["required"],
                         ["site_ref", "device_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/devices/" + "b" * 24 +
            "/topology-clients/coverage")
        self.assertEqual(route.operation_id,
                         "device_topology_client_inventory_coverage")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "device_ref": "b" * 24})

    def test_device_remember_policy_binds_site_and_device(self):
        operation = REGISTRY.get("device_remember_policy")
        self.assertEqual(_tool(operation)["inputSchema"]["required"],
                         ["site_ref", "device_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/devices/" + "b" * 24 +
            "/remember-policy")
        self.assertEqual(route.operation_id, "device_remember_policy")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "device_ref": "b" * 24})

    def test_site_network_delivery_summary_binds_selected_network(self):
        operation = REGISTRY.get("site_network_delivery_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"],
                         ["site_ref", "network_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/networks/" + "b" * 24 +
            "/delivery-summary")
        self.assertEqual(route.operation_id, "site_network_delivery_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "network_ref": "b" * 24})

    def test_site_lan_port_profiles_summary_is_site_bound(self):
        operation = REGISTRY.get("site_lan_port_profiles_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/lan-port-profiles/summary")
        self.assertEqual(route.operation_id, "site_lan_port_profiles_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_upgrade_schedule_inventory_coverage_is_site_bound(self):
        operation = REGISTRY.get("site_upgrade_schedule_inventory_coverage")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/upgrade-schedule-inventory/coverage")
        self.assertEqual(route.operation_id, "site_upgrade_schedule_inventory_coverage")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_controller_upgrade_plans_summary_is_controller_scoped(self):
        operation = REGISTRY.get("controller_upgrade_plans_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], [])
        route, bindings = REGISTRY.match(
            "GET", "/v1/controller/firmware-upgrade-plans/summary")
        self.assertEqual(route.operation_id, "controller_upgrade_plans_summary")
        self.assertEqual(dict(bindings), {})

    def test_controller_firmware_settings_summaries_are_controller_scoped(self):
        cases = (
            ("controller_try_beta_settings_summary",
             "/v1/controller/firmware-preview-settings/summary"),
            ("controller_auto_check_upgrade_summary",
             "/v1/controller/automatic-firmware-checks/summary"),
            ("controller_firmware_inventory_summary",
             "/v1/controller/firmware-inventory-summary"),
            ("controller_firmware_critical_model_count",
             "/v1/controller/firmware-critical-model-count/summary"),
            ("controller_firmware_pool_channel_counts",
             "/v1/controller/firmware-pool-channel-counts/summary"),
            ("controller_firmware_email_reminder_status",
             "/v1/controller/firmware-email-reminder/status"),
        )
        for operation_id, path in cases:
            with self.subTest(operation_id=operation_id):
                operation = REGISTRY.get(operation_id)
                self.assertEqual(_tool(operation)["inputSchema"]["required"], [])
                route, bindings = REGISTRY.match("GET", path)
                self.assertEqual(route.operation_id, operation_id)
                self.assertEqual(dict(bindings), {})

    def test_site_lan_multicast_summary_is_site_bound(self):
        operation = REGISTRY.get("site_lan_multicast_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/lan-multicast-summary")
        self.assertEqual(route.operation_id, "site_lan_multicast_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_agile_switch_general_config_summary_is_bound_to_site_and_switch(self):
        operation = REGISTRY.get("site_agile_switch_general_config_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"],
                         ["site_ref", "switch_ref"])
        site_ref, switch_ref = "a" * 24, "b" * 24
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/switches/{switch_ref}/agile-general-config-summary")
        self.assertEqual(route.operation_id, "site_agile_switch_general_config_summary")
        self.assertEqual(dict(bindings), {"site_ref": site_ref, "switch_ref": switch_ref})

    def test_site_hotspot_rate_limit_profiles_summary_is_site_bound(self):
        operation = REGISTRY.get("site_hotspot_rate_limit_profiles_summary")
        self.assertEqual(operation.upstream_method, "GET")
        self.assertEqual(operation.upstream_template,
                         "/openapi/v1/{controller_id}/hotspot/sites/{site_id}/setting/profiles/rateLimits")
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/hotspot/rate-limit-profiles/summary")
        self.assertEqual(route.operation_id, "site_hotspot_rate_limit_profiles_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])

    def test_site_rate_limit_profiles_summary_is_separate_and_site_bound(self):
        from app.openapi import OmadaOpenApiClient

        operation = REGISTRY.get("site_rate_limit_profiles_summary")
        self.assertEqual(operation.upstream_method, "GET")
        self.assertEqual(operation.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/rate-limit-profiles")
        tool = _tool(operation)
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/rate-limit-profiles/summary")
        self.assertEqual(route.operation_id, "site_rate_limit_profiles_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})
        self.assertEqual(
            dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)["site_rate_limit_profiles_summary"],
            "GET /v1/sites/{site_ref}/rate-limit-profiles/summary")

    def test_site_bandwidth_rules_summary_is_site_bound(self):
        operation = REGISTRY.get("site_bandwidth_rules_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/bandwidth-control-rules/summary")
        self.assertEqual(route.operation_id, "site_bandwidth_rules_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_log_notification_summary_is_site_bound(self):
        operation = REGISTRY.get("site_log_notification_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/log-notification-summary")
        self.assertEqual(route.operation_id, "site_log_notification_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_audit_notification_is_a_fixed_site_bound_read(self):
        operation = REGISTRY.get("site_audit_notification")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        self.assertTrue(_tool(operation)["annotations"]["readOnlyHint"])
        self.assertEqual(operation.upstream_method, "GET")
        self.assertEqual(operation.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/site/audit-notification")
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/audit-notification")
        self.assertEqual(route.operation_id, "site_audit_notification")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_ips_signature_coverage_is_a_fixed_site_bound_read(self):
        operation = REGISTRY.get("site_ips_signature_coverage")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        self.assertTrue(_tool(operation)["annotations"]["readOnlyHint"])
        self.assertEqual(operation.upstream_method, "GET")
        self.assertEqual(
            operation.upstream_template,
            "/openapi/v1/{controller_id}/sites/{site_id}/network-security/ips/signature")
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/security/ips-signatures/coverage")
        self.assertEqual(route.operation_id, "site_ips_signature_coverage")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_ips_threat_list_summary_is_a_fixed_site_bound_read(self):
        operation = REGISTRY.get("site_ips_threat_list_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        self.assertTrue(_tool(operation)["annotations"]["readOnlyHint"])
        self.assertEqual(operation.upstream_method, "GET")
        self.assertEqual(operation.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/ips/grid/threat-management")
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/security/ips-threat-list-summary")
        self.assertEqual(route.operation_id, "site_ips_threat_list_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_ips_block_list_coverage_is_a_fixed_site_bound_read(self):
        operation = REGISTRY.get("site_ips_block_list_coverage")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        self.assertTrue(_tool(operation)["annotations"]["readOnlyHint"])
        self.assertEqual(operation.upstream_method, "GET")
        self.assertEqual(operation.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/network-security/ips/grid/block-list")
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/security/ips-block-list/coverage")
        self.assertEqual(route.operation_id, "site_ips_block_list_coverage")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_gateway_custom_acl_inventory_is_fixed_site_bound_read(self):
        operation = REGISTRY.get("site_gateway_custom_acl_inventory_coverage")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        self.assertTrue(_tool(operation)["annotations"]["readOnlyHint"])
        self.assertEqual(operation.upstream_method, "GET")
        self.assertEqual(operation.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/acls/osg-custom-acls")
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/security/gateway-custom-acls/coverage")
        self.assertEqual(route.operation_id, "site_gateway_custom_acl_inventory_coverage")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_iot_server_inventory_is_fixed_site_bound_read(self):
        operation = REGISTRY.get("site_iot_server_inventory_coverage")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        self.assertTrue(_tool(operation)["annotations"]["readOnlyHint"])
        self.assertEqual(operation.upstream_method, "GET")
        self.assertEqual(operation.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/setting/iot/servers")
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/iot-server-inventory/coverage")
        self.assertEqual(route.operation_id, "site_iot_server_inventory_coverage")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_voucher_all_time_summary_is_site_bound(self):
        operation = REGISTRY.get("site_voucher_all_time_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/hotspot/vouchers/all-time-summary")
        self.assertEqual(route.operation_id, "site_voucher_all_time_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_voucher_history_statistics_is_fixed_site_bound_read(self):
        operation = REGISTRY.get("site_hotspot_voucher_history_statistics_summary")
        tool = _tool(operation)
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertEqual(tool["inputSchema"]["additionalProperties"], False)
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 +
            "/hotspot/vouchers/history-statistics/summary")
        self.assertEqual(route.operation_id,
                         "site_hotspot_voucher_history_statistics_summary")
        self.assertEqual(route.max_items, 500)
        self.assertEqual(route.max_response_bytes, 262_144)
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_voucher_history_duration_distribution_is_fixed_site_bound_read(self):
        operation = REGISTRY.get(
            "site_hotspot_voucher_history_duration_distribution_coverage")
        tool = _tool(operation)
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertEqual(tool["inputSchema"]["additionalProperties"], False)
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 +
            "/hotspot/vouchers/history-duration-distribution/coverage")
        self.assertEqual(route.operation_id,
                         "site_hotspot_voucher_history_duration_distribution_coverage")
        self.assertEqual(route.max_items, 500)
        self.assertEqual(route.max_response_bytes, 262_144)
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_voucher_currency_options_is_site_bound(self):
        operation = REGISTRY.get("site_voucher_currency_options")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/hotspot/voucher-currency-options")
        self.assertEqual(route.operation_id, "site_voucher_currency_options")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_voucher_currency_options_is_site_bound_read(self):
        operation = REGISTRY.get("site_voucher_currency_options")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/hotspot/voucher-currency-options")
        self.assertEqual(route.operation_id, "site_voucher_currency_options")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_hotspot_voucher_group_options_coverage_is_fixed_site_read(self):
        from app.openapi import OmadaOpenApiClient

        operation = REGISTRY.get("site_hotspot_voucher_group_options_coverage")
        tool = _tool(operation)
        self.assertEqual(tool["name"], "omada_site_hotspot_voucher_group_options_coverage")
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertEqual(tool["inputSchema"]["additionalProperties"], False)
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        site_ref = "a" * 24
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/hotspot/voucher-group-options/coverage")
        self.assertEqual(route.operation_id, "site_hotspot_voucher_group_options_coverage")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/hotspot/voucher-group-options")
        self.assertEqual(route.max_items, 100)
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
            "site_hotspot_voucher_group_options_coverage"],
            "GET /v1/sites/{site_ref}/hotspot/voucher-group-options/coverage")

    def test_site_hotspot_voucher_group_inventory_coverage_is_fixed_site_read(self):
        from app.openapi import OmadaOpenApiClient

        operation = REGISTRY.get("site_hotspot_voucher_group_inventory_coverage")
        tool = _tool(operation)
        self.assertEqual(tool["name"], "omada_site_hotspot_voucher_group_inventory_coverage")
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertEqual(tool["inputSchema"]["additionalProperties"], False)
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        site_ref = "a" * 24
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/hotspot/voucher-groups/coverage")
        self.assertEqual(route.operation_id, "site_hotspot_voucher_group_inventory_coverage")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/hotspot/voucher-groups")
        self.assertEqual(route.max_items, 100)
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
            "site_hotspot_voucher_group_inventory_coverage"],
            "GET /v1/sites/{site_ref}/hotspot/voucher-groups/coverage")

    def test_site_hotspot_voucher_group_config_limit_is_fixed_site_read(self):
        from app.openapi import OmadaOpenApiClient

        operation = REGISTRY.get("site_hotspot_voucher_group_config_limit")
        tool = _tool(operation)
        self.assertEqual(tool["name"], "omada_site_hotspot_voucher_group_config_limit")
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertEqual(tool["inputSchema"]["additionalProperties"], False)
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        site_ref = "a" * 24
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/hotspot/voucher-groups/config-limit")
        self.assertEqual(route.operation_id, "site_hotspot_voucher_group_config_limit")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/hotspot/"
                         "voucher-groups/config-limit")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
            "site_hotspot_voucher_group_config_limit"],
            "GET /v1/sites/{site_ref}/hotspot/voucher-groups/config-limit")

    def test_site_lan_network_interface_summary_exposes_only_optional_type_zero(self):
        operation = REGISTRY.get("site_lan_network_interface_summary")
        self.assertEqual(operation.optional_arguments, ("interface_type",))
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        self.assertEqual(_tool(operation)["inputSchema"]["properties"]["interface_type"]["enum"], [0])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/lan-network-interfaces/summary")
        self.assertEqual(route.operation_id, "site_lan_network_interface_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_ssid_client_count_summary_binds_site_and_selected_ssid(self):
        operation = REGISTRY.get("site_ssid_client_count_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"],
                         ["site_ref", "ssid_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/ssids/" + "b" * 24 + "/clients/summary")
        self.assertEqual(route.operation_id, "site_ssid_client_count_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "ssid_ref": "b" * 24})

    def test_site_remote_logging_summary_is_site_bound(self):
        operation = REGISTRY.get("site_remote_logging_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/remote-logging/summary")
        self.assertEqual(route.operation_id, "site_remote_logging_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_controller_upgrade_log_inventory_pages_and_failed_device_summary_bind_ref(self):
        inventory = REGISTRY.get("controller_upgrade_log_inventory")
        self.assertEqual(_tool(inventory)["inputSchema"]["required"],
                         ["page_number", "page_size"])
        route, bindings = REGISTRY.match("GET", "/v1/controller/firmware-upgrades/inventory")
        self.assertEqual(route.operation_id, "controller_upgrade_log_inventory")
        self.assertEqual(dict(bindings), {})
        failure = REGISTRY.get("controller_upgrade_failed_devices_summary")
        self.assertEqual(_tool(failure)["inputSchema"]["required"], ["upgrade_log_ref"])
        ref = "a" * 24
        route, bindings = REGISTRY.match(
            "GET", f"/v1/controller/firmware-upgrades/{ref}/failed-devices-summary")
        self.assertEqual(route.operation_id, "controller_upgrade_failed_devices_summary")
        self.assertEqual(dict(bindings), {"upgrade_log_ref": ref})

    def test_controller_upgrade_log_summary_is_controller_scoped(self):
        operation = REGISTRY.get("controller_upgrade_log_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], [])
        route, bindings = REGISTRY.match("GET", "/v1/controller/firmware-upgrades/summary")
        self.assertEqual(route.operation_id, "controller_upgrade_log_summary")
        self.assertEqual(dict(bindings), {})

    def test_controller_sdwan_group_summary_is_controller_scoped(self):
        operation = REGISTRY.get("controller_sdwan_group_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], [])
        route, bindings = REGISTRY.match("GET", "/v1/controller/sdwan-groups/summary")
        self.assertEqual(route.operation_id, "controller_sdwan_group_summary")
        self.assertEqual(dict(bindings), {})

    def test_controller_sdwan_group_devices_summary_takes_opaque_group_ref(self):
        operation = REGISTRY.get("controller_sdwan_group_devices_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["group_ref"])
        group_ref = "a" * 24
        route, bindings = REGISTRY.match(
            "GET", f"/v1/controller/sdwan-groups/{group_ref}/devices/summary")
        self.assertEqual(route.operation_id, "controller_sdwan_group_devices_summary")
        self.assertEqual(dict(bindings), {"group_ref": group_ref})

    def test_site_stack_dhcp_user_summary_binds_site_and_stack(self):
        operation = REGISTRY.get("site_stack_dhcp_user_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"],
                         ["site_ref", "stack_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/stacks/" + "b" * 24 +
            "/dhcp-users/summary")
        self.assertEqual(route.operation_id, "site_stack_dhcp_user_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24,
                                          "stack_ref": "b" * 24})

    def test_site_stack_vlan_interface_summary_binds_site_and_stack(self):
        operation = REGISTRY.get("site_stack_vlan_interface_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"],
                         ["site_ref", "stack_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/stacks/" + "b" * 24 +
            "/vlan-interfaces/summary")
        self.assertEqual(route.operation_id, "site_stack_vlan_interface_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24,
                                          "stack_ref": "b" * 24})

    def test_site_stack_static_routing_summary_binds_site_and_stack(self):
        operation = REGISTRY.get("site_stack_static_routing_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"],
                         ["site_ref", "stack_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/stacks/" + "b" * 24 +
            "/static-routings/summary")
        self.assertEqual(route.operation_id, "site_stack_static_routing_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24,
                                          "stack_ref": "b" * 24})

    def test_site_stack_ospf_neighbor_summary_binds_site_and_stack(self):
        operation = REGISTRY.get("site_stack_ospf_neighbor_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"],
                         ["site_ref", "stack_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/stacks/" + "b" * 24 +
            "/ospf-neighbors/summary")
        self.assertEqual(route.operation_id, "site_stack_ospf_neighbor_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24,
                                          "stack_ref": "b" * 24})

    def test_site_stack_cable_test_log_summary_binds_site_and_stack(self):
        operation = REGISTRY.get("site_stack_cable_test_log_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"],
                         ["site_ref", "stack_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/stacks/" + "b" * 24 +
            "/cable-test-log-summary")
        self.assertEqual(route.operation_id, "site_stack_cable_test_log_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24,
                                          "stack_ref": "b" * 24})

    def test_site_intelli_recover_summary_binds_site(self):
        operation = REGISTRY.get("site_intelli_recover_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/automatic-recovery-settings/summary")
        self.assertEqual(route.operation_id, "site_intelli_recover_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_port_forwarding_summary_binds_site(self):
        operation = REGISTRY.get("site_port_forwarding_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/port-forwardings/summary")
        self.assertEqual(route.operation_id, "site_port_forwarding_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_gateway_general_config_summary_binds_site_and_gateway(self):
        operation = REGISTRY.get("site_gateway_general_config_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"],
                         ["site_ref", "gateway_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/gateways/" + "b" * 24 +
            "/general-config-summary")
        self.assertEqual(route.operation_id, "site_gateway_general_config_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24,
                                          "gateway_ref": "b" * 24})

    def test_site_switch_general_config_summary_binds_site_and_switch(self):
        operation = REGISTRY.get("site_switch_general_config_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"],
                         ["site_ref", "switch_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/switches/" + "b" * 24 +
            "/general-config-summary")
        self.assertEqual(route.operation_id, "site_switch_general_config_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24,
                                          "switch_ref": "b" * 24})

    def test_site_switch_oui_vlan_summary_is_site_bound(self):
        operation = REGISTRY.get("site_switch_oui_vlan_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/switches/oui-vlan-rules/summary")
        self.assertEqual(route.operation_id, "site_switch_oui_vlan_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_vpn_server_config_summary_is_a_site_bound_read(self):
        operation = REGISTRY.get("site_vpn_server_config_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/vpn/servers/config-summary")
        self.assertEqual(route.operation_id, "site_vpn_server_config_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_vpn_client_config_summary_is_a_site_bound_read(self):
        operation = REGISTRY.get("site_vpn_client_config_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/vpn/clients/config-summary")
        self.assertEqual(route.operation_id, "site_vpn_client_config_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_remote_access_tunnel_status_summary_is_site_bound(self):
        operation = REGISTRY.get("site_remote_access_tunnel_status_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/remote-access/tunnels/status-summary")
        self.assertEqual(route.operation_id, "site_remote_access_tunnel_status_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_ids_ips_config_summary_is_site_bound(self):
        operation = REGISTRY.get("site_ids_ips_config_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/security/ids-ips-summary")
        self.assertEqual(route.operation_id, "site_ids_ips_config_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_wan_unsupported_function_summary_is_site_bound_and_fixed(self):
        operation = REGISTRY.get("site_wan_unsupported_function_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/wan/unsupported-functions/summary")
        self.assertEqual(route.operation_id, "site_wan_unsupported_function_summary")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/wan/networks/unsupportedFunction")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_ipsec_sa_summary_is_a_site_bound_read(self):
        operation = REGISTRY.get("site_ipsec_sa_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match("GET", "/v1/sites/" + "a" * 24 + "/ipsec-sa-summary")
        self.assertEqual(route.operation_id, "site_ipsec_sa_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_gateway_webfilter_summary_is_site_bound(self):
        operation = REGISTRY.get("site_gateway_webfilter_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/gateway-webfilter/summary")
        self.assertEqual(route.operation_id, "site_gateway_webfilter_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_ap_and_general_webfilter_summaries_are_site_bound(self):
        for operation_id, route_path in (
                ("site_ap_webfilter_summary", "/ap-webfilter/summary"),
                ("site_url_filter_general_summary", "/url-filter-general/summary"),
                ("site_url_filter_category_coverage", "/url-filter-categories/coverage")):
            operation = REGISTRY.get(operation_id)
            self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
            route, bindings = REGISTRY.match("GET", "/v1/sites/" + "a" * 24 + route_path)
            self.assertEqual(route.operation_id, operation_id)
            self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_lan_isolation_and_ospf_summaries_are_site_bound(self):
        for operation_id, route_path in (
                ("site_lan_interface_isolation_summary",
                 "/lan/interfaces/isolation-summary"),
                ("site_ospf_interface_summary", "/ospf/interfaces/summary")):
            operation = REGISTRY.get(operation_id)
            self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
            route, bindings = REGISTRY.match("GET", "/v1/sites/" + "a" * 24 + route_path)
            self.assertEqual(route.operation_id, operation_id)
            self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_ospf_gateway_membership_is_site_bound(self):
        operation = REGISTRY.get("site_ospf_gateway_device_membership")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/ospf/gateway-device-membership")
        self.assertEqual(route.operation_id, "site_ospf_gateway_device_membership")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_device_incident_grid_inventory_is_site_bound(self):
        operation = REGISTRY.get("site_device_incident_grid_inventory_coverage")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref", "device_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/devices/" + "b" * 24 +
            "/device-incident-grid-inventory-coverage")
        self.assertEqual(route.operation_id, "site_device_incident_grid_inventory_coverage")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "device_ref": "b" * 24})
        with self.assertRaisesRegex(RegistryError, "route not allowed"):
            REGISTRY.match(
                "GET", "/v1/sites/" + "a" * 24 +
                "/device-incident-grid-inventory-coverage")

    def test_switch_qos_and_ddm_summaries_bind_expected_site_and_switch(self):
        site_ref, device_ref = "a" * 24, "b" * 24
        qos, _ = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/switches/qos-rules/summary")
        self.assertEqual(qos.operation_id, "site_switch_qos_summary")
        ddm, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/switches/{device_ref}/ddm-summary")
        self.assertEqual(ddm.operation_id, "site_switch_ddm_summary")
        self.assertEqual(dict(bindings), {"site_ref": site_ref, "device_ref": device_ref})

    def test_site_gateway_qos_class_summary_is_site_bound(self):
        operation = REGISTRY.get("site_gateway_qos_class_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/gateway-qos/classes/summary")
        self.assertEqual(route.operation_id, "site_gateway_qos_class_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_policy_route_summary_is_a_site_bound_read(self):
        operation = REGISTRY.get("site_policy_route_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match("GET", "/v1/sites/" + "a" * 24 + "/policy-route-summary")
        self.assertEqual(route.operation_id, "site_policy_route_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_site_static_route_summary_is_a_site_bound_read(self):
        operation = REGISTRY.get("site_static_route_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/static-route-summary")
        self.assertEqual(route.operation_id, "site_static_route_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_nat_exception_summary_is_a_site_bound_read(self):
        operation = REGISTRY.get("site_nat_exception_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/nat-exceptions/summary")
        self.assertEqual(route.operation_id, "site_nat_exception_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_static_route_interface_options_are_a_site_bound_read(self):
        operation = REGISTRY.get("site_static_route_interface_options_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"], ["site_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 +
            "/static-routing/interfaces/summary")
        self.assertEqual(route.operation_id, "site_static_route_interface_options_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})

    def test_gateway_info_summary_requires_one_opaque_site_gateway_reference(self):
        operation = REGISTRY.get("gateway_info_summary")
        self.assertEqual(_tool(operation)["inputSchema"]["required"],
                         ["site_ref", "device_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/gateways/" + "b" * 24 +
            "/info-summary")
        self.assertEqual(route.operation_id, "gateway_info_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "device_ref": "b" * 24})

    def test_ap_ssid_override_audit_route_is_bound_to_selected_ap(self):
        operation = REGISTRY.get("ap_ssid_override_audit_summary")
        schema = _tool(operation)["inputSchema"]
        self.assertEqual(schema["required"], ["site_ref", "device_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/aps/" + "b" * 24 +
            "/ssid-override-audit-summary")
        self.assertEqual(route.operation_id, "ap_ssid_override_audit_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "device_ref": "b" * 24})

    def test_wan_max_speed_requires_an_explicit_opaque_port_reference(self):
        operation = REGISTRY.get("site_wan_max_speed_summary")
        schema = _tool(operation)["inputSchema"]
        self.assertEqual(schema["required"], ["site_ref", "wan_port_ref"])
        route, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/wan-ports/" + "b" * 24 +
            "/max-speed-summary")
        self.assertEqual(route.operation_id, "site_wan_max_speed_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "wan_port_ref": "b" * 24})
        with self.assertRaises(RegistryError):
            REGISTRY.match("GET", "/v1/sites/" + "a" * 24 +
                           "/wan-max-speed-summary")

    def test_event_window_mcp_schema_requires_one_complete_time_format(self):
        operation = REGISTRY.get("site_events_window_summary")
        schema = _tool(operation)["inputSchema"]
        self.assertEqual(schema["required"], ["site_ref"])
        self.assertEqual(len(schema["oneOf"]), 2)
        self.assertEqual(set(schema["properties"]), {
            "site_ref", "start_ms", "end_ms", "start_local", "end_local", "time_zone"})

    def test_site_events_mcp_schema_allows_optional_complete_time_window(self):
        operation = REGISTRY.get("site_events")
        schema = _tool(operation)["inputSchema"]
        self.assertEqual(schema["required"], ["site_ref"])
        self.assertEqual(len(schema["oneOf"]), 5)
        self.assertEqual(set(schema["properties"]), {
            "site_ref", "start_ms", "end_ms", "start_local", "end_local", "time_zone",
            "page_number", "page_size", "expected_total"})
        self.assertEqual(schema["properties"]["page_number"]["maximum"], 64)
        self.assertEqual(schema["properties"]["page_size"]["maximum"], 200)
        self.assertIn("default 100", schema["properties"]["page_size"]["description"])

    def test_controller_log_window_routes_and_mcp_schemas_are_controller_scoped(self):
        for kind in ("events", "alerts"):
            op_id = f"controller_{kind}_window_summary"
            operation, bindings = REGISTRY.match("GET", f"/v1/controller/{kind}/window")
            self.assertEqual(operation.operation_id, op_id)
            self.assertEqual(bindings, ())
            schema = _tool(operation)["inputSchema"]
            self.assertEqual(schema["required"], [])
            self.assertEqual(len(schema["oneOf"]), 2)
            self.assertEqual(set(schema["properties"]), {
                "start_ms", "end_ms", "start_local", "end_local", "time_zone"})

    def test_msp_client_detail_setting_route_binds_bounded_reference(self):
        op, bindings = REGISTRY.match(
            "GET", "/v1/msp/msp-id_safe/client-detail-information")
        self.assertEqual(op.operation_id, "msp_client_detail_info")
        self.assertEqual(bindings, (("msp_ref", "msp-id_safe"),))
        with self.assertRaises(RegistryError):
            REGISTRY.match("GET", "/v1/msp/../client-detail-information")

    def test_only_declared_routes_match_with_exact_lowercase_refs(self):
        operation, bindings = REGISTRY.match("GET", "/v1/sites/0123456789abcdef01234567/devices")
        self.assertEqual(operation.operation_id, "devices")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/networks/abcdef0123456789abcdef01/dhcp-server/capabilities")
        self.assertEqual(op.operation_id, "network_dhcp_server_capabilities")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),
                                    ("network_ref", "abcdef0123456789abcdef01")))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/clients/filter-options/summary")
        self.assertEqual(op.operation_id, "site_client_filter_options_summary")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/wifi-calling/profiles/summary")
        self.assertEqual(op.operation_id, "site_wifi_calling_profiles_summary")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/wifi-calling/top-ssid/summary")
        self.assertEqual(op.operation_id, "site_wifi_calling_top_ssid_summary")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/networks/abcdef0123456789abcdef01/vlan-devices/summary")
        self.assertEqual(op.operation_id, "site_vlan_device_usage_summary")
        self.assertEqual(dict(op.path_bindings)["vlan_id"], "vlan_id")
        self.assertEqual(op.local_arguments, ("vlan_id",))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/networks/abcdef0123456789abcdef01/vlan-port-support/summary")
        self.assertEqual(op.operation_id, "site_vlan_port_support_summary")
        self.assertEqual(dict(op.path_bindings)["vlan_id"], "vlan_id")
        self.assertEqual(op.local_arguments, ("vlan_id",))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/networks/abcdef0123456789abcdef01/vlan-ssids/summary")
        self.assertEqual(op.operation_id, "site_vlan_ssid_usage_summary")
        self.assertEqual(dict(op.path_bindings)["vlan_id"], "vlan_id")
        self.assertEqual(op.local_arguments, ("vlan_id",))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/networks/abcdef0123456789abcdef01/dhcp-server/info")
        self.assertEqual(op.operation_id, "network_dhcp_server_info")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),
                                    ("network_ref", "abcdef0123456789abcdef01")))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/capabilities")
        self.assertEqual(op.operation_id, "site_capabilities")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/ssids/duplicate-summary")
        self.assertEqual(op.operation_id, "site_duplicate_ssid_summary")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/ap-groups")
        self.assertEqual(op.operation_id, "site_ap_group_summary")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/ap-groups/aps/summary")
        self.assertEqual(op.operation_id, "site_ap_group_assignment_summary")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/ap-groups/abcdef0123456789abcdef01/info-summary")
        self.assertEqual(op.operation_id, "site_ap_group_info_summary")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),
                                    ("group_ref", "abcdef0123456789abcdef01")))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/dot1x/eap-candidates/summary")
        self.assertEqual(op.operation_id, "site_eap_dot1x_candidates_summary")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/dot1x/eap-settings-summary")
        self.assertEqual(op.operation_id, "site_eap_dot1x_settings_summary")
        self.assertEqual(op.upstream_method, "GET")
        self.assertEqual(op.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/dot1x/eap")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/mac-auth/settings-summary")
        self.assertEqual(op.operation_id, "site_mac_auth_settings_summary")
        self.assertEqual(op.upstream_method, "GET")
        self.assertEqual(op.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/mac-auth")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/dot1x/switch-candidates/summary")
        self.assertEqual(op.operation_id, "site_switch_dot1x_candidates_summary")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/ap-oui-rules/summary")
        self.assertEqual(op.operation_id, "site_ap_oui_vlan_rules_summary")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/ssids/cccccccccccccccccccccccc/ap-groups")
        self.assertEqual(op.operation_id, "ssid_ap_groups")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),
                                    ("ssid_ref", "cccccccccccccccccccccccc")))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/topology/network-summary")
        self.assertEqual(op.operation_id, "site_topology_network_summary")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/topology/vlan-summary")
        self.assertEqual(op.operation_id, "site_topology_vlan_summary")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/incidents/unresolved-count")
        self.assertEqual(op.operation_id, "site_unresolved_incident_count")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/incidents/summary")
        self.assertEqual(op.operation_id, "site_incident_overview")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/incidents/distribution")
        self.assertEqual(op.operation_id, "site_incident_distribution")
        self.assertEqual(op.max_items, 256)
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/incidents/categories")
        self.assertEqual(op.operation_id, "site_incident_category_counts")
        self.assertEqual(op.local_arguments, ("category",))
        self.assertEqual(REGISTRY.local_argument_sets(op), (("category",),))
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/incidents/list")
        self.assertEqual(op.operation_id, "site_incident_list")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/incidents/"
            "abcdef0123456789abcdef01/influencing-clients")
        self.assertEqual(op.operation_id, "site_incident_influencing_clients")
        self.assertEqual(dict(op.path_bindings)["mac"], "$incident_context_mac")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),
                                    ("incident_ref", "abcdef0123456789abcdef01")))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/switch-support")
        self.assertEqual(op.operation_id, "site_switch_support")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/wifi/optimization/dashboard/history")
        self.assertEqual(op.operation_id, "rf_planning_dashboard_history")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/wifi/optimization/excluded-aps")
        self.assertEqual(op.operation_id, "rf_excluded_aps")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/wifi/optimization/deployment-history")
        self.assertEqual(op.operation_id, "rf_deploy_history")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        for path in ("/v1/sites/0123456789ABCDEF01234567/devices", "/v1/sites/abc/devices",
                     "/v1/sites/0123456789abcdef01234567/devices/extra",
                     "/v1/sites/0123456789abcdef01234567/devices?path=/evil",
                     "/v1/sites/0123456789ABCDEF01234567/health/summary",
                     "/v1/sites/0123456789abcdef01234567/health/timeline?start=1&end=2",
                     "/v1/msp/msp/id/cloud-access",
                     "/v1/msp/msp-id%2fsecret/privacy-policy",
                     "/v1/msp/msp-id/customers/customer%2fsecret/sites/" + "a" * 24 +
                     "/switches/" + "b" * 24 + "/health/timeline",
                     "/v1/msp/msp-1/customers/bad%2fref/sites/" + "a" * 24 +
                     "/olts/" + "b" * 24 + "/system-info",
                     "/v1/msp/../cloud-access"):
            with self.subTest(path=path), self.assertRaises(RegistryError):
                REGISTRY.match("GET", path)
        # The controller documents capture stop as GET, but it has a write effect.
        # It must stay outside both the fixed read registry and MCP tool discovery.
        with self.assertRaises(RegistryError):
            REGISTRY.match("GET", "/v1/sites/0123456789abcdef01234567/capture/device-type/1/abcdefabcdef/stop")
        op, bindings = REGISTRY.match(
            "GET", "/v1/msp/msp-1/customers/customer-2/sites/" + "a" * 24 +
            "/olts/" + "b" * 24 + "/system-info")
        self.assertEqual(op.operation_id, "olt_system_info_msp")
        self.assertEqual(dict(bindings), {"msp_ref": "msp-1", "customer_ref": "customer-2",
                                          "site_ref": "a" * 24, "device_ref": "b" * 24})
        for operation, family, ref_name, suffix in (
                ("msp_ap_health_detail", "aps", "device_ref", "health"),
                ("msp_gateway_health_detail", "gateways", "gateway_ref", "health"),
                ("msp_switch_health_detail", "switches", "switch_ref", "health"),
                ("msp_ap_health_timeline", "aps", "device_ref", "health/timeline"),
                ("msp_ap_mesh_statistics", "aps", "device_ref", "mesh"),
                ("msp_gateway_health_timeline", "gateways", "gateway_ref", "health/timeline"),
                ("msp_switch_health_timeline", "switches", "switch_ref", "health/timeline")):
            route = (f"/v1/msp/msp-1/customers/customer-2/sites/{'a' * 24}/{family}/"
                     f"{'b' * 24}/{suffix}")
            matched, bindings = REGISTRY.match("GET", route)
            self.assertEqual(matched.operation_id, operation)
            self.assertEqual(dict(bindings)[ref_name], "b" * 24)
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/olts/" + "b" * 24 + "/summary")
        self.assertEqual(op.operation_id, "olt_detail_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "device_ref": "b" * 24})
        for suffix, operation in (
                ("summary", "msp_olt_detail_summary"),
                ("ports-config-summary", "msp_olt_eth_config_summary"),
                ("pon-port-config-summary", "msp_olt_pon_port_config_summary")):
            route = ("/v1/msp/msp-1/customers/customer-2/sites/" + "a" * 24 +
                     "/olts/" + "b" * 24 + "/" + suffix)
            matched, _ = REGISTRY.match("GET", route)
            self.assertEqual(matched.operation_id, operation)
        site_ports = ("/v1/msp/msp-1/customers/customer-2/sites/" + "a" * 24 +
                      "/olt-ports-summary")
        self.assertEqual(REGISTRY.match("GET", site_ports)[0].operation_id,
                         "msp_olt_site_ports_summary")
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/olts/" + "b" * 24 + "/ports-summary")
        self.assertEqual(op.operation_id, "olt_ports_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "device_ref": "b" * 24})
        for suffix, operation in (("onu-global-status", "olt_onu_global_status"),
                                  ("onu-isolation-status", "olt_onu_isolation_status")):
            op, bindings = REGISTRY.match(
                "GET", "/v1/sites/" + "a" * 24 + "/olts/" + "b" * 24 + "/" + suffix)
            self.assertEqual(op.operation_id, operation)
            self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "device_ref": "b" * 24})
        for suffix, operation in (("ports-config-summary", "olt_eth_config_summary"),
                                  ("lags-summary", "olt_lag_config_summary")):
            op, bindings = REGISTRY.match(
                "GET", "/v1/sites/" + "a" * 24 + "/olts/" + "b" * 24 + "/" + suffix)
            self.assertEqual(op.operation_id, operation)
            self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "device_ref": "b" * 24})
        for suffix, operation in (("auto-refresh-summary", "olt_auto_refresh_summary"),
                                  ("pon-information-summary", "olt_pon_information_summary")):
            op, bindings = REGISTRY.match(
                "GET", "/v1/sites/" + "a" * 24 + "/olts/" + "b" * 24 + "/" + suffix)
            self.assertEqual(op.operation_id, operation)
            self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "device_ref": "b" * 24})
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/olts/" + "b" * 24 + "/pon-port-config-page-summary")
        self.assertEqual(op.operation_id, "olt_pon_port_config_page_summary")
        self.assertEqual(op.extra_arguments, ("page_number", "page_size"))
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "device_ref": "b" * 24})
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/olts/" + "b" * 24 + "/service-port-profiles-summary")
        self.assertEqual(op.operation_id, "olt_service_port_profiles_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "device_ref": "b" * 24})
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/olts/" + "b" * 24 + "/pon-port-config-summary")
        self.assertEqual(op.operation_id, "olt_pon_port_config_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "device_ref": "b" * 24})
        for suffix, operation in (("onu-auto-auth-status", "olt_onu_auto_auth_status"),
                                  ("onu-autofind-summary", "olt_onu_autofind_summary")):
            op, bindings = REGISTRY.match(
                "GET", "/v1/sites/" + "a" * 24 + "/olts/" + "b" * 24 + "/" + suffix)
            self.assertEqual(op.operation_id, operation)
            self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "device_ref": "b" * 24})
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/olts/" + "b" * 24 + "/onu-inventory-summary")
        self.assertEqual(op.operation_id, "olt_onu_inventory_summary")
        self.assertEqual(op.extra_arguments, ("pon_port",))
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "device_ref": "b" * 24})
        for suffix, operation in (("onu-reboot-status-summary", "olt_onu_reboot_status_summary"),):
            op, bindings = REGISTRY.match(
                "GET", "/v1/sites/" + "a" * 24 + "/olts/" + "b" * 24 + "/" + suffix)
            self.assertEqual(op.operation_id, operation)
            self.assertEqual(dict(bindings), {"site_ref": "a" * 24, "device_ref": "b" * 24})
        op, bindings = REGISTRY.match("GET", "/v1/controller/health")
        self.assertEqual(op.operation_id, "controller_health")
        op, bindings = REGISTRY.match("GET", "/v1/controller/scenarios")
        self.assertEqual(op.operation_id, "controller_scenarios")
        self.assertEqual(dict(bindings), {})
        op, bindings = REGISTRY.match("GET", "/v1/controller/scenario-differences")
        self.assertEqual(op.operation_id, "controller_scenario_differences")
        self.assertEqual(dict(bindings), {})
        op, _ = REGISTRY.match("GET", "/v1/controller/threat-severity-summary")
        self.assertEqual(op.operation_id, "controller_threat_severity_summary")
        self.assertEqual(op.local_arguments, ("start_ms", "end_ms"))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/" + "a" * 24 + "/threats/window")
        self.assertEqual(op.operation_id, "site_threat_window_summary")
        self.assertEqual(dict(bindings), {"site_ref": "a" * 24})
        self.assertEqual(op.local_arguments, ("start_ms", "end_ms", "archived"))
        op, _ = REGISTRY.match("GET", "/v1/controller/gateway-wan-status-summary")
        self.assertEqual(op.operation_id, "controller_gateway_wan_status_summary")
        self.assertEqual(op.extra_arguments, ("page_number", "page_size"))
        op, bindings = REGISTRY.match("GET", "/v1/controller/settings/client-recognition")
        self.assertEqual(op.operation_id, "controller_client_recognition")
        self.assertEqual(bindings, ())
        for path, operation_id in (
                ("/v1/controller/settings/backup-schedule", "controller_backup_schedule"),
                ("/v1/controller/cloud-access", "controller_cloud_access"),
                ("/v1/controller/settings/device-management", "controller_device_management"),
                ("/v1/controller/cloud-binding", "controller_remote_binding"),
                ("/v1/controller/maintenance/backup-status", "controller_backup_result"),
                ("/v1/controller/maintenance/restore-status", "controller_restore_result"),
                ("/v1/controller/settings/privacy-policy", "controller_privacy_policy"),
                ("/v1/controller/settings/mail-server-status", "controller_mail_status"),
                ("/v1/controller/settings/mfa-status", "controller_global_mfa_status"),
                ("/v1/sites/aaaaaaaaaaaaaaaaaaaaaaaa/iot/aging-time-summary",
                 "site_iot_aging_time"),
                ("/v1/sites/aaaaaaaaaaaaaaaaaaaaaaaa/iot/radio-summary",
                 "site_iot_radio_summary"),
                ("/v1/sites/aaaaaaaaaaaaaaaaaaaaaaaa/mesh-summary",
                 "site_mesh_summary"),
                ("/v1/sites/aaaaaaaaaaaaaaaaaaaaaaaa/multicast-rate-limit-summary",
                 "site_multicast_rate_limit_summary"),
                ("/v1/msp/msp-id_safe/cloud-access", "msp_cloud_access_status"),
                ("/v1/msp/msp-id_safe/privacy-policy", "msp_privacy_policy"),
                ("/v1/msp/msp-id_safe/settings/audit-notification", "msp_audit_notification"),
                ("/v1/msp/msp-id_safe/customers/customer-1/sites/aaaaaaaaaaaaaaaaaaaaaaaa/devices/bbbbbbbbbbbbbbbbbbbbbbbb/link-topology",
                 "msp_device_link_topology"),
                ("/v1/msp/msp-id_safe/device-tags-summary", "msp_device_tags"),
                ("/v1/msp/msp-id_safe/settings/mfa-status", "msp_mfa_status"),
                ("/v1/msp/msp-id_safe/settings/license-auto-active", "msp_license_auto_active"),
                ("/v1/msp/msp-id_safe/customer-roles-summary", "msp_customer_roles"),
                ("/v1/msp/msp-id_safe/dst-info", "msp_dst_info"),
                ("/v1/msp/msp-id_safe/settings/remote-logging", "msp_remote_logging"),
                ("/v1/msp/msp-id_safe/settings/mail-server", "msp_mail_server"),
                ("/v1/msp/msp-id_safe/settings/general", "msp_general_settings"),
                ("/v1/msp/msp-id_safe/settings/log-notifications",
                 "msp_log_notification_settings"),
                ("/v1/msp/msp-id_safe/settings/retention", "msp_data_retention"),
                ("/v1/msp/msp-id_safe/settings/ui-interface", "msp_ui_interface"),
                ("/v1/msp/msp-id_safe/settings/user-interface", "msp_user_interface"),
                ("/v1/msp/msp-id_safe/roles/available-summary", "msp_available_roles"),
                ("/v1/msp/msp-id_safe/roles/customer/available-summary",
                 "msp_available_customer_roles"),
                ("/v1/msp/msp-id_safe/dashboard/client-summary",
                 "msp_dashboard_overall"),
                ("/v1/msp/msp-id_safe/cluster/nodes/summary",
                 "msp_cluster_nodes"),
                ("/v1/msp/msp-id_safe/devices/adoption-summary",
                 "msp_adopt_tip"),
                ("/v1/msp/msp-id_safe/roles/summary", "msp_role_summary"),
                ("/v1/sites/aaaaaaaaaaaaaaaaaaaaaaaa/switches/qos-mode",
                 "site_switch_qos_mode"),
                ("/v1/sites/aaaaaaaaaaaaaaaaaaaaaaaa/switches/qos/scheduler-summary",
                 "site_switch_qos_scheduler_summary"),
                ("/v1/sites/aaaaaaaaaaaaaaaaaaaaaaaa/switches/qos/dscp-summary",
                 "site_switch_qos_dscp_summary")):
            with self.subTest(path=path):
                op, bindings = REGISTRY.match("GET", path)
                self.assertEqual(op.operation_id, operation_id)
                expected = (
                    (("msp_ref", "msp-id_safe"), ("customer_ref", "customer-1"),
                     ("site_ref", "a" * 24), ("device_ref", "b" * 24))
                    if operation_id == "msp_device_link_topology" else
                    (("msp_ref", "msp-id_safe"),) if operation_id.startswith("msp_") else
                    (("site_ref", "a" * 24), ("family_id", "17")) if operation_id in {"site_category_application_summary", "site_category_client_summary"} else
                    (("site_ref", "a" * 24),) if operation_id.startswith("site_switch_qos_") or operation_id in {"site_iot_aging_time", "site_iot_radio_summary", "site_mesh_summary", "site_multicast_rate_limit_summary", "site_beacon_control_summary", "site_iot_transmit_power_summary", "site_bluetooth_advertising_v2_summary", "site_ibeacon_device_inventory_coverage", "site_remember_setting_summary", "site_client_connection_summary", "site_poe_usage_summary", "site_device_counts_summary", "site_ipsec_tunnel_summary", "site_client_association_time_summary", "site_network_activity_summary", "site_client_rssi_distribution_summary", "site_ap_rssi_density_summary", "site_client_attachment_distribution_summary", "site_client_frequency_distribution_summary", "site_device_traffic_summary", "site_past_client_summary", "site_current_client_summary", "site_gateway_isp_summary", "site_top_ap_retry_drop_summary", "site_active_ap_summary", "site_active_switch_summary", "site_device_memory_summary", "site_switch_dashboard_summary", "site_ap_interference_summary", "site_application_category_summary", "site_application_family_inventory", "site_application_control_application_catalog", "site_application_control_filter_inventory_coverage", "site_application_control_rule_inventory_coverage", "site_gateway_supported_model_references"} else ())
                self.assertEqual(bindings, expected)
        op, bindings = REGISTRY.match("GET", "/v1/controller/devices/statistics")
        self.assertEqual(op.operation_id, "controller_device_statistics")
        self.assertEqual(bindings, ())
        op, bindings = REGISTRY.match("GET", "/v1/controller/settings/client-active-timeout")
        self.assertEqual(op.operation_id, "controller_client_active_timeout")
        self.assertEqual(bindings, ())
        op, bindings = REGISTRY.match("GET", "/v1/controller/settings/ui-interface")
        self.assertEqual(op.operation_id, "controller_ui_interface")
        self.assertEqual(bindings, ())
        self.assertEqual(bindings, ())
        op, bindings = REGISTRY.match("GET", "/v1/sites/0123456789abcdef01234567/health/summary")
        self.assertEqual(op.operation_id, "site_overview")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match("GET", "/v1/sites/0123456789abcdef01234567/topology")
        self.assertEqual(op.operation_id, "site_topology")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/health/client/timeline")
        self.assertEqual(op.operation_id, "site_client_health_timeline")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/wifi/summary")
        self.assertEqual(op.operation_id, "site_wifi_summary")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/wifi/6ghz-ap-presence")
        self.assertEqual(op.operation_id, "site_6ghz_ap_presence")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/settings/existence")
        self.assertEqual(op.operation_id, "site_setting_existence")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/aps/abcdef0123456789abcdef01/scan-status")
        self.assertEqual(op.operation_id, "ap_scan_status")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),
                                    ("device_ref", "abcdef0123456789abcdef01")))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/gateways/abcdef0123456789abcdef01/ports")
        self.assertEqual(op.operation_id, "gateway_ports")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),
                                    ("device_ref", "abcdef0123456789abcdef01")))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/gateways/abcdef0123456789abcdef01/speed-test-results")
        self.assertEqual(op.operation_id, "gateway_speed_test_results")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),
                                    ("device_ref", "abcdef0123456789abcdef01")))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/gateways/abcdef0123456789abcdef01/internet-info")
        self.assertEqual(op.operation_id, "gateway_internet_info")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),
                                    ("device_ref", "abcdef0123456789abcdef01")))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/gateways/abcdef0123456789abcdef01/dhcp/leases")
        self.assertEqual(op.operation_id, "gateway_dhcp_leases")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),
                                    ("gateway_ref", "abcdef0123456789abcdef01")))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/gateways/abcdef0123456789abcdef01/lan-status")
        self.assertEqual(op.operation_id, "gateway_lan_status")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),
                                    ("device_ref", "abcdef0123456789abcdef01")))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/aps/abcdef0123456789abcdef01/wired-downlink")
        self.assertEqual(op.operation_id, "ap_wired_downlink")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),
                                    ("device_ref", "abcdef0123456789abcdef01")))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/aps/abcdef0123456789abcdef01/speed-test-results")
        self.assertEqual(op.operation_id, "ap_speed_test_results")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),
                                    ("device_ref", "abcdef0123456789abcdef01")))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/aps/abcdef0123456789abcdef01/wifi-neighbors")
        self.assertEqual(op.operation_id, "ap_wifi_interference")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),
                                    ("device_ref", "abcdef0123456789abcdef01")))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/wifi/optimization/history")
        self.assertEqual(op.operation_id, "experience_index")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/wifi/optimization/status")
        self.assertEqual(op.operation_id, "rf_planning_result")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/wifi/optimization/dashboard")
        self.assertEqual(op.operation_id, "rf_planning_dashboard")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/wifi/optimization/dashboard/current")
        self.assertEqual(op.operation_id, "rf_planning_dashboard_current")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/wifi/optimization/detail")
        self.assertEqual(op.operation_id, "rf_planning_detail")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/wifi/optimization/history/records")
        self.assertEqual(op.operation_id, "rf_planning_history")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/wifi/optimization/history/records/abcdef0123456789abcdef01")
        self.assertEqual(op.operation_id, "rf_planning_history_detail")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),
                                    ("history_ref", "abcdef0123456789abcdef01")))
        op, bindings = REGISTRY.match(
            "GET", "/v1/sites/0123456789abcdef01234567/wifi/optimization/history/recent")
        self.assertEqual(op.operation_id, "rf_planning_recent_history")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))
        op, bindings = REGISTRY.match("GET", "/v1/sites/0123456789abcdef01234567/wifi/health/timeline")
        self.assertEqual(op.operation_id, "wifi_health")
        self.assertEqual(bindings, (("site_ref", "0123456789abcdef01234567"),))

    def test_registry_is_immutable_tuple_of_frozen_entries(self):
        self.assertIsInstance(REGISTRY.entries, tuple)
        with self.assertRaises((AttributeError, TypeError)):
            REGISTRY.entries[0].operation_id = "changed"
        with self.assertRaises((AttributeError, TypeError)):
            REGISTRY._entries = ()

    def test_duplicate_ids_and_normalized_route_collisions_rejected(self):
        a = Operation("one", "GET", "/v1/sites/{site_ref}/devices", "GET", "/up/{site_id}", (("site_id", "site_ref"),))
        with self.assertRaisesRegex(RegistryError, "duplicate operation id"):
            OperationRegistry((a, Operation("one", "GET", "/x", "GET", "/y")))
        b = Operation("two", "GET", "/V1/SITES/{other}/DEVICES", "GET", "/up/{site_id}", (("site_id", "site_ref"),))
        # Alternate public reference names are rejected too; normalized literal collision is checked first.
        with self.assertRaisesRegex(RegistryError, "normalized route collision"):
            OperationRegistry((a, b))

    def test_method_binding_and_limit_validation(self):
        with self.assertRaisesRegex(RegistryError, "unsupported method"):
            OperationRegistry((Operation("x", "POST", "/x", "GET", "/y"),))
        with self.assertRaisesRegex(RegistryError, "unbound upstream"):
            OperationRegistry((Operation("x", "GET", "/x/{site_ref}", "GET", "/y/{site_id}"),))
        with self.assertRaisesRegex(RegistryError, "reference-bound"):
            OperationRegistry((Operation("x", "GET", "/x/{site_ref}", "GET", "/y/{site_id}", (("site_id", "arbitrary"),)),))
        with self.assertRaisesRegex(RegistryError, "incident context"):
            OperationRegistry((Operation(
                "unsafe", "GET", "/v1/sites/{site_ref}/devices", "GET",
                "/openapi/v1/{mac}/devices", (("mac", "$incident_context_mac"),)),))
        with self.assertRaisesRegex(RegistryError, "response limit"):
            OperationRegistry((Operation("x", "GET", "/x", "GET", "/y", max_response_bytes=0),))
        with self.assertRaisesRegex(RegistryError, "item limit"):
            OperationRegistry((Operation("x", "GET", "/x", "GET", "/y", max_items=0),))

    def test_upstream_templates_are_fixed_and_no_write_entries_exist(self):
        self.assertEqual([e.operation_id for e in REGISTRY.entries], [
            "sites", "devices", "ap_overview", "clients", "site_client_identity_match", "networks", "network_dhcp_server_capabilities", "network_dhcp_server_info", "ssids", "site_mac_auth_ssid_inventory", "controller_health", "controller_threat_severity_summary", "controller_scenarios", "controller_scenario_differences", "site_threat_window_summary", "controller_gateway_wan_status_summary",
            "controller_client_recognition",
            "controller_device_statistics",
            "controller_client_active_timeout",
            "controller_client_history_retention",
            "controller_audit_notification",
            "controller_ui_interface",
            "controller_retention",
            "controller_dst_info",
            "site_dst_info",
            "controller_experience_improvement",
            "controller_client_detail_info",
            "controller_general_settings",
            "controller_device_access",
            "controller_device_adoption_tip_summary",
            "controller_site_tag_reference_inventory",
            "controller_placed_site_position_coverage",
            "controller_unplaced_site_position_coverage",
            "controller_client_correction_options_summary",
            "controller_backup_schedule",
            "controller_cloud_access",
            "controller_device_management",
            "controller_remote_binding",
            "controller_backup_result",
            "controller_backup_inventory_summary",
            "site_backup_inventory_summary",
            "controller_restore_result",
            "controller_privacy_policy",
            "controller_mail_status",
            "controller_global_mfa_status",
            "msp_cloud_access_status",
            "msp_privacy_policy",
            "msp_client_detail_info",
            "msp_audit_notification",
            "msp_device_link_topology",
            "msp_device_tags",
            "msp_mfa_status",
            "msp_license_auto_active",
            "msp_customer_roles",
            "msp_dst_info",
            "msp_remote_logging",
            "msp_mail_server",
            "msp_general_settings",
            "msp_log_notification_settings",
            "msp_data_retention",
            "msp_ui_interface",
            "msp_user_interface",
            "msp_available_roles",
            "msp_available_customer_roles",
            "msp_dashboard_overall",
            "msp_cluster_nodes",
            "msp_adopt_tip",
            "msp_role_summary",
            "controller_remote_logging",
            "controller_remote_logging_tip",
            "controller_radius_proxy",
            "controller_radius_server",
            "controller_upgrade_port",
            "controller_portal_port_settings",
            "controller_port_settings",
            "controller_status",
            "controller_logging",
            "controller_certificate",
            "controller_roles",
            "controller_available_roles",
            "controller_known_devices",
            "controller_unknown_devices",
            "controller_device_batch_adopt_summary",
            "site_pending_devices_summary",
            "site_radius_user_summary",
            "site_templates",
            "site_template_upnp_summary",
            "site_template_igmp_summary",
            "site_template_ssh_summary",
            "site_template_iptv_summary",
            "site_template_iptv_settings_summary",
            "site_entity_summary",
            "site_session_limit_enable_state",
            "site_session_limit_rule_coverage",
            "site_mac_filtering_general_state",
            "site_device_model_whitelist_coverage",
            "site_portal_inventory_coverage",
            "site_switch_qos_mode",
            "site_switch_qos_scheduler_summary",
            "site_switch_qos_dscp_summary",
            "site_upnp_summary",
            "site_upnp_template_comparison",
            "site_bridge_device_summary",
            "site_iot_aging_time",
            "site_iot_radio_summary",
            "site_mesh_summary",
            "site_multicast_rate_limit_summary",
            "site_beacon_control_summary",
            "site_iot_transmit_power_summary",
            "site_bluetooth_advertising_v2_summary",
            "site_ibeacon_device_inventory_coverage",
            "site_remember_setting_summary",
            "site_client_connection_summary",
            "site_poe_usage_summary",
            "site_time_range_profile_inventory",
            "site_poe_schedule_summary",
            "site_device_counts_summary",
            "site_ipsec_tunnel_summary",
            "site_client_association_time_summary",
            "site_network_activity_summary",
            "site_client_rssi_distribution_summary",
            "site_ap_rssi_density_summary",
            "site_client_attachment_distribution_summary",
            "site_client_frequency_distribution_summary",
            "site_device_traffic_summary",
            "site_past_client_summary",
            "site_current_client_summary",
            "site_gateway_isp_summary",
            "site_usb_wan_location_isp_coverage",
            "site_top_ap_retry_drop_summary",
            "site_active_ap_summary",
            "site_active_ap_v2_summary",
            "site_hotspot_statistics_summary",
            "site_dashboard_all_tabs_summary",
            "site_dashboard_non_overall_tabs_summary",
            "site_allowed_application_summary",
            "site_blocked_application_summary",
            "site_specific_app_traffic_summary",
            "site_specific_client_traffic_summary",
            "site_application_traffic_summary",
            "site_wan_lan_status_summary",
            "site_arp_detect_status_summary",
            "site_ip_mac_binding_general_summary",
            "site_ip_mac_binding_inventory_coverage",
            "site_one_to_one_nat_inventory_coverage",
            "site_mac_filter_allow_inventory_coverage",
            "site_mac_filter_deny_inventory_coverage",
            "site_past_connection_inventory_coverage",
            "site_network_report_tab_inventory_coverage",
            "site_network_wizard_default_network_coverage",
            "site_jumbo_frame_setting_summary",
            "site_eligible_client_recovery_inventory_coverage",
            "site_eligible_device_recovery_inventory_coverage",
            "site_monitor_device_inventory_coverage",
            "site_monitor_client_inventory_coverage",
            "site_disaster_mode_status",
            "site_specification_summary",
            "site_portal_logout_domain",
            "site_portal_logout_enabled_coverage",
            "site_documented_url_presence",
            "site_portal_domain_setting_state",
            "site_wids_config",
            "site_wips_config",
            "site_acl_config_mode",
            "site_attack_defense_summary",
            "site_attack_defense_defaults_summary",
            "site_alg_config",
            "site_firewall_settings",
            "site_firewall_defaults",
            "site_bandwidth_control",
            "site_wan_ports_summary",
            "site_wan_port_availability_summary",
            "site_wan_unsupported_function_summary",
            "site_virtual_wan_summary",
            "site_wan_max_speed_summary",
            "gateway_info_summary",
            "site_static_route_summary",
            "site_nat_exception_summary",
            "site_static_route_interface_options_summary",
            "site_policy_route_summary",
            "site_ipsec_sa_summary",
            "site_ids_ips_config_summary",
            "site_gateway_webfilter_summary",
            "site_ap_webfilter_summary",
            "site_url_filter_general_summary",
            "site_url_filter_category_coverage",
            "site_lan_interface_isolation_summary",
            "site_ospf_interface_summary",
            "site_ospf_gateway_device_membership",
            "site_device_incident_grid_inventory_coverage",
            "site_switch_qos_summary",
            "site_switch_ddm_summary",
            "site_gateway_qos_class_summary",
            "site_vpn_server_config_summary",
            "site_vpn_client_config_summary",
            "site_remote_access_tunnel_status_summary",
            "site_vpn_server_status_summary",
            "site_vpn_client_status_summary",
            "site_vpn_s2s_status_summary",
            "site_s2s_vpn_inventory_summary",
            "site_s2s_vpn_v2_summary",
            "site_s2s_peer_status_summary",
            "site_ssid_client_count_summary",
            "site_ssid_topology_device_summary",
            "site_ssid_topology_reference_count",
            "site_ap_topology_clients_summary",
            "site_network_delivery_summary",
            "site_lan_port_profiles_summary",
            "site_lan_switch_profile_assignments_summary",
            "site_lan_multicast_summary",
            "site_bandwidth_rules_summary",
            "site_hotspot_rate_limit_profiles_summary",
            "site_rate_limit_profiles_summary",
            "site_log_notification_summary",
            "site_audit_notification",
            "site_ips_signature_coverage",
            "site_ips_threat_list_summary",
            "site_ips_block_list_coverage",
            "site_gateway_custom_acl_inventory_coverage",
            "site_iot_server_inventory_coverage",
            "site_voucher_all_time_summary",
            "site_hotspot_voucher_history_statistics_summary",
            "site_hotspot_voucher_history_duration_distribution_coverage",
            "site_hotspot_voucher_history_unit_price_distribution_coverage",
            "site_voucher_currency_options",
            "site_hotspot_voucher_group_options_coverage",
            "site_hotspot_voucher_group_inventory_coverage",
            "site_hotspot_voucher_group_config_limit",
            "site_lan_network_interface_summary",
            "controller_upgrade_plans_summary",
            "controller_try_beta_settings_summary",
            "controller_auto_check_upgrade_summary",
            "site_remote_logging_summary",
            "controller_upgrade_log_summary",
            "controller_upgrade_log_inventory",
            "controller_upgrade_failed_devices_summary",
            "site_wan_qos_summary",
            "site_vlan_network_summary",
            "site_lan_network_detail_summary",
            "site_lan_network_config_summary",
            "site_lan_network_inventory",
            "site_lan_client_inventory_summary",
            "site_topology_root_candidates_summary",
            "site_isolated_preconfig_summary",
            "site_vlan_topology_summary",
            "site_vlan_topology_reference_count",
            "site_es_network_overview_summary",
            "site_agile_switch_general_config_summary",
            "site_port_schedule_ports_summary",
            "controller_global_log_notification_summary",
            "controller_upgrade_model_list_summary",
            "controller_firmware_inventory_summary",
            "controller_firmware_critical_model_count",
            "controller_firmware_pool_channel_counts",
            "controller_firmware_email_reminder_status",
            "site_internet_load_balance_summary",
            "site_internet_basic_port_summary",
            "site_internet_summary",
            "site_lte_wan_config_summary",
            "site_vpn_session_summary",
            "site_dhcp_candidate_summary",
            "site_network_reservation_summary",
            "site_dhcp_reservation_summary",
            "site_dhcp_snooping_status",
            "site_dhcp_snoops_summary",
            "site_mdns_rule_summary",
            "site_mdns_profile_summary",
            "site_ddns_summary",
            "site_snmp_settings_summary",
            "site_active_switch_summary",
            "site_device_memory_summary",
            "site_switch_dashboard_summary",
            "site_ap_interference_summary",
            "site_application_category_summary",
            "site_application_family_inventory",
            "site_application_control_application_catalog",
            "site_application_control_filter_inventory_coverage",
            "site_application_control_rule_inventory_coverage",
            "site_application_control_assigned_restriction_inventory_coverage",
            "site_gateway_supported_model_references",
            "site_category_application_summary",
            "site_category_client_summary",
            "site_active_application_summary",
            "site_active_client_summary",
            "site_cpu_usage_summary",
            "site_client_bubble_summary",
            "site_traffic_activity_summary",
            "site_isp_load_summary",
            "site_vpn_tunnel_summary",
            "site_open_vpn_tunnel_summary",
            "site_client_activity_summary",
            "site_client_association_activity_summary",
            "site_client_traffic_summary",
            "site_recent_clients_summary",
            "site_gre_tunnel_summary",
            "site_ssl_vpn_summary",
            "site_ssh_summary",
            "site_mld_summary",
            "site_igmp_summary",
            "site_iptv_summary",
            "site_device_tag_summary",
            "site_overview", "site_health_timeline", "site_longest_client_uptime_summary",
            "site_topology",
            "site_reboot_schedule_summary",
            "site_upgrade_schedule_inventory_coverage",

"site_stack_connections_summary",
            "site_stack_network_summary",
            "site_stack_static_routing_summary",
            "site_stack_ospf_neighbor_summary",
            "site_stack_cable_test_log_summary",
            "site_intelli_recover_summary",
            "site_port_forwarding_summary",
            "site_stack_dhcp_user_summary",
            "site_stack_vlan_interface_summary",
            "site_snmp_incompatible_summary",
            "site_gateway_general_config_summary",
            "site_switch_general_config_summary",
            "site_topology_snapshot_summary",
            "site_gateway_qos_service_profiles_summary",
            "site_gateway_qos_service_reference_inventory",
            "site_switch_oui_vlan_summary",
            "controller_sdwan_group_summary",
            "controller_sdwan_group_devices_summary",
            "site_client_health_timeline",
            "site_wifi_summary",
            "site_6ghz_ap_presence",
            "site_setting_existence",
            "site_capabilities",
            "site_duplicate_ssid_summary",
            "ssid_ap_groups",
            "site_topology_network_summary",
            "site_topology_vlan_summary",
            "site_unresolved_incident_count",
            "site_incident_overview",
            "site_incident_distribution",
            "site_incident_category_counts",
            "site_incident_list",
            "site_batch_interference_history",
            "site_batch_interference_ap_summary",
            "site_batch_wifi_interference_summary",
            "site_batch_channel_load_summary",
            "site_batch_interference_result_summary",
            "site_batch_interference_status_summary",
            "site_ap_full_channel_detect_status",
            "ap_interference_result_summary",
            "ap_channel_load_summary",
            "device_health_incidents",
            "client_health_incidents",
            "site_incident_detail",
            "site_incident_notification",
            "site_anomaly_event_settings",
            "site_incident_influencing_clients",
            "site_incident_influencing_devices",
            "site_wlan_group_capacity",
            "site_ap_group_capacity",
            "site_ap_group_summary",
            "site_ap_group_assignment_summary",
            "site_ap_group_info_summary",
            "site_ap_oui_vlan_rules_summary",
            "site_oui_profile_list_summary",
            "site_group_profiles_coverage",
            "site_ppsk_profile_inventory",
            "site_access_control_policy_coverage",
            "site_vlan_ssid_usage_summary",
            "site_vlan_device_usage_summary",
            "site_vlan_port_support_summary",
            "site_vlan_affected_ports_summary",
            "site_port_schedule_summary",
            "site_routing_table_summary",
            "site_wifi_calling_profiles_summary",
            "site_wifi_calling_top_ssid_summary",
            "site_client_filter_options_summary",
            "site_eap_dot1x_candidates_summary",
            "site_eap_dot1x_settings_summary",
            "site_mac_auth_settings_summary",
            "site_switch_dot1x_candidates_summary",
            "site_switch_support",
            "experience_index",
            "rf_planning_result",
            "rf_planning_dashboard",
            "rf_planning_dashboard_current",
            "rf_planning_detail",
            "rf_planning_history",
            "rf_planning_history_detail",
            "rf_planning_recent_history",
            "rf_planning_dashboard_history",
            "rf_excluded_aps",
            "rf_deploy_history",
            "wifi_health", "wifi_subhealth", "site_dashboard_channels",
            "site_client_signal_distribution",
            "band_steering", "rrm_settings", "roaming_settings", "site_led",
            "site_lldp", "site_dpi", "gateway_voip", "gateway_tag_qos",
            "ap_available_channels",
            "ap_available_channels_summary",
            "ap_speed_test_results",
            "ap_ssid_override_audit_summary",
            "ap_wired_downlink",
            "ap_ports",
            "ap_wired_uplink",
            "ap_radio_config",
            "ap_health",
            "msp_ap_health_detail",
            "msp_ap_health_timeline",
            "msp_ap_mesh_statistics",
            "ap_health_timeline",
            "ap_retry_drop",
            "ap_afc",
            "ap_radios",
            "ap_scan_status",
            "ap_channel_load",
            "ap_rf_scan",
            "ap_rf_scan_v2",
            "ap_lan_traffic",
            "ap_afc_status",
            "ap_mesh_statistics",
            "ap_channel_limit", "ap_ofdma", "ap_qos", "ap_lag", "ap_lag_config", "ap_load_balance",
            "ap_antenna", "ap_antenna_gain", "ap_power_saving", "ap_vlan",
            "ap_wifi_interference",
            "gateway_lan_status",
            "gateway_ports",
            "gateway_speed_test_results",
            "gateway_dhcp_leases",
            "gateway_internet_info",
            "site_gateway_sim_sms_support_summary",
            "site_ipsec_failover_summary",
            "gateway_wan_status",
            "gateway_wan_health",
            "gateway_health",
            "msp_gateway_health_detail",
            "msp_gateway_health_timeline",
            "gateway_health_timeline",
            "gateway_ipv6_ip_passthrough",
            "switch_ports",
            "switch_port_counters",
            "switch_port_poe_info",
            "switch_vlans",
            "switch_lldp_neighbors",
            "switch_health",
            "msp_switch_health_detail",
            "msp_switch_health_timeline",
            "switch_health_timeline",
            "site_switch_health_history",
            "switch_sdm_usage",
            "switch_cable_test_logs",
            "switch_cable_test_full_results",
            "switch_cable_test_increment_results",
            "switch_cable_test_ports",
            "switch_dhcp_users",
            "switch_ospf_neighbors",
            "switch_port_networks",
            "switch_exist_networks",
            "switch_networks",
            "switch_interfaces",
            "switch_routing_table",
            "switch_static_routes",
            "switch_vrfs",
            "switch_vlan_interfaces",
            "switch_statistics",
            "switch_port_tags",
            "switch_port_poe_mode",
            "switch_port_status",
            "gateway_firewall_rules",
            "switch_firewall_rules",
            "ap_firewall_rules",
            "site_channel_limit",
            "rrm_incompatible",
            "site_events",
            "site_events_window_summary",
            "site_alerts",
            "site_alerts_window_summary",
            "site_audit_log_window_summary",
            "controller_audit_log_window_summary",
            "controller_events_window_summary",
            "controller_alerts_window_summary",
            "site_rogue_ap_results",
            "site_wids_summary",
            "site_wids_blacklist_summary",
            "site_speed_test_settings",
            "ap_uplink_config",
            "ap_lldp_config",
            "ap_port_vlans",
            "ap_bridge_config",
            "ap_mesh_candidates",
            "ap_general_config",
            "ap_ip_setting",
            "ap_ipv6_setting",
            "ap_p2p_info",
            "ap_l3_access",
            "ap_paring_window",
            "ap_management_ssid",
            "ap_snmp_config",
            "ap_vlan_v1",
            "ap_wlan_overrides",
            "device_firmware",
            "device_adopt_result",
            "device_remember_policy",
            "device_mac_type",
            "device_link_topology",
            "device_topology_client_inventory_coverage",
            "device_radsec_support",
            "device_upgrade_result",
            "device_timeline",
            "device_inventory_summary",
            "olt_detail_summary",
            "olt_ports_summary",
            "msp_olt_detail_summary",
            "msp_olt_eth_config_summary",
            "msp_olt_site_ports_summary",
            "msp_olt_pon_port_config_summary",
            "olt_onu_global_status",
            "olt_onu_isolation_status",
            "olt_eth_config_summary",
            "olt_lag_config_summary",
            "olt_auto_refresh_summary",
            "olt_pon_information_summary",
            "olt_pon_port_config_summary",
            "olt_service_port_profiles_summary",
            "olt_onu_auto_auth_status",
            "olt_onu_autofind_summary",
            "olt_pon_port_config_page_summary",
            "olt_onu_autofind_inventory_summary",
            "olt_onu_inventory_summary",
            "olt_onu_reboot_status_summary",
            "olt_system_info",
            "olt_system_info_msp",
            "olt_management_interfaces",
            "client_detail",
            "wlan_groups",
            "site_wlan_group_detail_summary",
            "site_lock_to_ap_brief_inventory",
            "site_ineligible_interference_ap_summary",
            "site_interference_scan_eligible_summary",
            "site_wlan_group_summary",
            "site_wlan_group_ssids_summary",
            "site_wlan_group_ssid_config_summary",
            "ssid_configuration",
            "dhcp_leases",
            "dns_cache_settings",
            "dns_proxy_settings",
            "lan_dns_records",
            "client_connection_history",
            "client_history",
            "client_health",
            "client_health_detail_v2",
            "client_health_timeline",
            "client_timeline_connect",
            "client_timeline_association",
            "client_timeline_roaming",
            "client_timeline_disconnect",
            "client_timeline_blocked",
            "client_outage_timeline",
        ])
        self.assertTrue(all(e.public_method == "GET" and e.evidence == "unknown" for e in REGISTRY.entries))
        self.assertEqual([e.operation_id for e in REGISTRY.entries if e.upstream_method == "POST"],
                         ["site_batch_interference_status_summary"])
        with self.assertRaises(RegistryError):
            REGISTRY.match("POST", "/v1/sites")

    def test_site_radius_user_summary_uses_only_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/radius-users/summary")
        self.assertEqual(operation.operation_id, "site_radius_user_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))
        with self.assertRaises(RegistryError):
            REGISTRY.match("GET", f"/v1/sites/{site_ref}/radius-users/summary?username=admin")

    def test_site_arp_detect_status_uses_only_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/arp-detect-status-summary")
        self.assertEqual(operation.operation_id, "site_arp_detect_status_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))
        with self.assertRaises(RegistryError):
            REGISTRY.match("GET", f"/v1/sites/{site_ref}/arp-detect-status-summary?site_id=private")

    def test_site_ip_mac_binding_general_uses_only_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/ip-mac-binding-general-summary")
        self.assertEqual(operation.operation_id, "site_ip_mac_binding_general_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))
        with self.assertRaises(RegistryError):
            REGISTRY.match(
                "GET", f"/v1/sites/{site_ref}/ip-mac-binding-general-summary?site_id=private")

    def test_site_ip_mac_binding_inventory_is_a_fixed_site_read(self):
        from app.openapi import OmadaOpenApiClient

        site_ref = "0123456789abcdef01234567"
        operation = REGISTRY.get("site_ip_mac_binding_inventory_coverage")
        tool = _tool(operation)
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertFalse(tool["inputSchema"]["additionalProperties"])
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        self.assertEqual(operation.max_items, 100)
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/ip-mac-binding-inventory-coverage")
        self.assertEqual(route.operation_id, "site_ip_mac_binding_inventory_coverage")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/ip-mac-binds")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        with self.assertRaises(RegistryError):
            REGISTRY.match(
                "GET", f"/v1/sites/{site_ref}/ip-mac-binding-inventory-coverage?filter=x")
        self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
            "site_ip_mac_binding_inventory_coverage"],
            f"GET /v1/sites/{{site_ref}}/ip-mac-binding-inventory-coverage")

    def test_site_mac_filter_allow_and_deny_are_distinct_fixed_site_reads(self):
        from app.openapi import OmadaOpenApiClient

        site_ref = "0123456789abcdef01234567"
        for kind in ("allow", "deny"):
            operation_id = f"site_mac_filter_{kind}_inventory_coverage"
            operation = REGISTRY.get(operation_id)
            tool = _tool(operation)
            self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
            self.assertFalse(tool["inputSchema"]["additionalProperties"])
            self.assertTrue(tool["annotations"]["readOnlyHint"])
            self.assertEqual(operation.max_items, 100)
            route, bindings = REGISTRY.match(
                "GET", f"/v1/sites/{site_ref}/mac-filtering/{kind}-inventory-coverage")
            self.assertEqual(route.operation_id, operation_id)
            self.assertEqual(route.upstream_method, "GET")
            self.assertEqual(route.upstream_template,
                             f"/openapi/v1/{{controller_id}}/sites/{{site_id}}/mac-filters/{kind}")
            self.assertEqual(dict(bindings), {"site_ref": site_ref})
            with self.assertRaises(RegistryError):
                REGISTRY.match(
                    "GET", f"/v1/sites/{site_ref}/mac-filtering/{kind}-inventory-coverage?page=2")
            self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[operation_id],
                             f"GET /v1/sites/{{site_ref}}/mac-filtering/{kind}-inventory-coverage")

    def test_site_one_to_one_nat_inventory_is_a_fixed_site_read(self):
        from app.openapi import OmadaOpenApiClient

        operation = REGISTRY.get("site_one_to_one_nat_inventory_coverage")
        tool = _tool(operation)
        site_ref = "0123456789abcdef01234567"
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertFalse(tool["inputSchema"]["additionalProperties"])
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        self.assertEqual(operation.max_items, 100)
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/nat/one-to-one-nat-inventory-coverage")
        self.assertEqual(route.operation_id, "site_one_to_one_nat_inventory_coverage")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/nat/one-to-one-nat")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        with self.assertRaises(RegistryError):
            REGISTRY.match(
                "GET", f"/v1/sites/{site_ref}/nat/one-to-one-nat-inventory-coverage?filter=x")
        self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
            "site_one_to_one_nat_inventory_coverage"],
            "GET /v1/sites/{site_ref}/nat/one-to-one-nat-inventory-coverage")

    def test_site_past_connection_inventory_is_a_fixed_site_read(self):
        from app.openapi import OmadaOpenApiClient

        site_ref = "0123456789abcdef01234567"
        operation = REGISTRY.get("site_past_connection_inventory_coverage")
        tool = _tool(operation)
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertFalse(tool["inputSchema"]["additionalProperties"])
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        self.assertEqual(operation.max_items, 100)
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/past-connection-inventory-coverage")
        self.assertEqual(route.operation_id, "site_past_connection_inventory_coverage")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/insight/past-connection")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        with self.assertRaises(RegistryError):
            REGISTRY.match(
                "GET", f"/v1/sites/{site_ref}/past-connection-inventory-coverage?search=x")
        self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
            "site_past_connection_inventory_coverage"],
            f"GET /v1/sites/{{site_ref}}/past-connection-inventory-coverage")

    def test_site_network_report_tab_inventory_is_a_fixed_site_read(self):
        from app.openapi import OmadaOpenApiClient

        site_ref = "0123456789abcdef01234567"
        operation = REGISTRY.get("site_network_report_tab_inventory_coverage")
        tool = _tool(operation)
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertFalse(tool["inputSchema"]["additionalProperties"])
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        self.assertEqual(operation.max_items, 100)
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/report-tab-inventory-coverage")
        self.assertEqual(route.operation_id, "site_network_report_tab_inventory_coverage")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/report/allTabs")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        with self.assertRaises(RegistryError):
            REGISTRY.match(
                "GET", f"/v1/sites/{site_ref}/report-tab-inventory-coverage?include=cards")
        self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
            "site_network_report_tab_inventory_coverage"],
            f"GET /v1/sites/{{site_ref}}/report-tab-inventory-coverage")

    def test_site_network_wizard_default_network_coverage_is_a_fixed_site_read(self):
        from app.openapi import OmadaOpenApiClient

        site_ref = "0123456789abcdef01234567"
        operation = REGISTRY.get("site_network_wizard_default_network_coverage")
        tool = _tool(operation)
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertFalse(tool["inputSchema"]["additionalProperties"])
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        self.assertEqual(operation.max_items, 1)
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/network-wizard/default-network-coverage")
        self.assertEqual(route.operation_id, "site_network_wizard_default_network_coverage")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/quick-action/network-wizard/default-network")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        with self.assertRaises(RegistryError):
            REGISTRY.match(
                "GET", f"/v1/sites/{site_ref}/network-wizard/default-network-coverage?include=values")
        self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
            "site_network_wizard_default_network_coverage"],
            f"GET /v1/sites/{{site_ref}}/network-wizard/default-network-coverage")

    def test_site_jumbo_frame_setting_is_a_fixed_site_read(self):
        from app.openapi import OmadaOpenApiClient

        site_ref = "0123456789abcdef01234567"
        operation = REGISTRY.get("site_jumbo_frame_setting_summary")
        tool = _tool(operation)
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertFalse(tool["inputSchema"]["additionalProperties"])
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        self.assertEqual(operation.max_items, 1)
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/jumbo-frame-setting-summary")
        self.assertEqual(route.operation_id, "site_jumbo_frame_setting_summary")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/jumbo")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        with self.assertRaises(RegistryError):
            REGISTRY.match("GET", f"/v1/sites/{site_ref}/jumbo-frame-setting-summary?size=9000")
        self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
            "site_jumbo_frame_setting_summary"],
            f"GET /v1/sites/{{site_ref}}/jumbo-frame-setting-summary")

    def test_site_eligible_client_recovery_inventory_is_a_fixed_site_read(self):
        from app.openapi import OmadaOpenApiClient

        site_ref = "0123456789abcdef01234567"
        operation = REGISTRY.get("site_eligible_client_recovery_inventory_coverage")
        tool = _tool(operation)
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertFalse(tool["inputSchema"]["additionalProperties"])
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        self.assertEqual(operation.max_items, 100)
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/eligible-client-recovery-inventory-coverage")
        self.assertEqual(route.operation_id, "site_eligible_client_recovery_inventory_coverage")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/monitor-client/eligible-client-grids")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        with self.assertRaises(RegistryError):
            REGISTRY.match(
                "GET", f"/v1/sites/{site_ref}/eligible-client-recovery-inventory-coverage?page=2")
        self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
            "site_eligible_client_recovery_inventory_coverage"],
            f"GET /v1/sites/{{site_ref}}/eligible-client-recovery-inventory-coverage")

    def test_site_eligible_device_recovery_inventory_is_a_fixed_site_read(self):
        from app.openapi import OmadaOpenApiClient

        site_ref = "0123456789abcdef01234567"
        operation = REGISTRY.get("site_eligible_device_recovery_inventory_coverage")
        tool = _tool(operation)
        self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
        self.assertFalse(tool["inputSchema"]["additionalProperties"])
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        self.assertEqual(operation.max_items, 100)
        route, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/eligible-device-recovery-inventory-coverage")
        self.assertEqual(route.operation_id, "site_eligible_device_recovery_inventory_coverage")
        self.assertEqual(route.upstream_method, "GET")
        self.assertEqual(route.upstream_template,
                         "/openapi/v1/{controller_id}/sites/{site_id}/monitor-device/eligible-device-grids")
        self.assertEqual(dict(bindings), {"site_ref": site_ref})
        with self.assertRaises(RegistryError):
            REGISTRY.match(
                "GET", f"/v1/sites/{site_ref}/eligible-device-recovery-inventory-coverage?page=2")
        self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[
            "site_eligible_device_recovery_inventory_coverage"],
            f"GET /v1/sites/{{site_ref}}/eligible-device-recovery-inventory-coverage")

    def test_site_monitored_recovery_inventories_are_distinct_fixed_site_reads(self):
        from app.openapi import OmadaOpenApiClient

        site_ref = "0123456789abcdef01234567"
        cases = (
            ("site_monitor_device_inventory_coverage",
             f"/v1/sites/{site_ref}/monitor-device-inventory-coverage",
             "/openapi/v1/{controller_id}/sites/{site_id}/monitor-device/grids"),
            ("site_monitor_client_inventory_coverage",
             f"/v1/sites/{site_ref}/monitor-client-inventory-coverage",
             "/openapi/v1/{controller_id}/sites/{site_id}/monitor-client/grids"),
        )
        for operation_id, path, upstream in cases:
            with self.subTest(operation_id=operation_id):
                operation = REGISTRY.get(operation_id)
                tool = _tool(operation)
                self.assertEqual(tool["inputSchema"]["required"], ["site_ref"])
                self.assertFalse(tool["inputSchema"]["additionalProperties"])
                self.assertTrue(tool["annotations"]["readOnlyHint"])
                self.assertEqual(operation.max_items, 100)
                route, bindings = REGISTRY.match("GET", path)
                self.assertEqual(route.operation_id, operation_id)
                self.assertEqual(route.upstream_method, "GET")
                self.assertEqual(route.upstream_template, upstream)
                self.assertEqual(dict(bindings), {"site_ref": site_ref})
                with self.assertRaises(RegistryError):
                    REGISTRY.match("GET", path + "?page=2")
                self.assertEqual(dict(OmadaOpenApiClient.CAPABILITY_OPERATIONS)[operation_id],
                                 "GET " + path.replace(site_ref, "{site_ref}"))

    def test_site_disaster_mode_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/disaster-mode-status")
        self.assertEqual(operation.operation_id, "site_disaster_mode_status")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_specification_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/specification-summary")
        self.assertEqual(operation.operation_id, "site_specification_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_portal_logout_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/portal-logout-domain")
        self.assertEqual(operation.operation_id, "site_portal_logout_domain")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_portal_domain_setting_state_route_is_separate_and_site_bound(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/portal-domain-setting-summary")
        self.assertEqual(operation.operation_id, "site_portal_domain_setting_state")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_wids_config_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/wireless-ids-config")
        self.assertEqual(operation.operation_id, "site_wids_config")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_wips_config_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/wireless-ips-config")
        self.assertEqual(operation.operation_id, "site_wips_config")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_acl_config_mode_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/acl-config-mode")
        self.assertEqual(operation.operation_id, "site_acl_config_mode")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_attack_defense_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/attack-defense-summary")
        self.assertEqual(operation.operation_id, "site_attack_defense_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_attack_defense_defaults_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/attack-defense/default-summary")
        self.assertEqual(operation.operation_id,
                         "site_attack_defense_defaults_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_alg_config_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/alg-config")
        self.assertEqual(operation.operation_id, "site_alg_config")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_firewall_settings_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/firewall-settings")
        self.assertEqual(operation.operation_id, "site_firewall_settings")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_firewall_defaults_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/firewall-defaults")
        self.assertEqual(operation.operation_id, "site_firewall_defaults")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_bandwidth_control_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/bandwidth-control")
        self.assertEqual(operation.operation_id, "site_bandwidth_control")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_wan_ports_summary_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/wan-ports-summary")
        self.assertEqual(operation.operation_id, "site_wan_ports_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_vlan_network_summary_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/vlan-network-summary")
        self.assertEqual(operation.operation_id, "site_vlan_network_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_lan_network_config_summary_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/lan-network-config-summary")
        self.assertEqual(operation.operation_id, "site_lan_network_config_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_lan_network_inventory_uses_opaque_site_reference(self):
        site_ref = "8" * 24
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/lan-networks/inventory")
        self.assertEqual(operation.operation_id, "site_lan_network_inventory")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_longest_client_uptime_uses_opaque_site_reference(self):
        site_ref = "8" * 24
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/dashboard/longest-client-uptime-summary")
        self.assertEqual(operation.operation_id, "site_longest_client_uptime_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_internet_summary_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/internet-summary")
        self.assertEqual(operation.operation_id, "site_internet_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_internet_load_balance_summary_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/internet/load-balance-summary")
        self.assertEqual(operation.operation_id, "site_internet_load_balance_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_internet_basic_port_summary_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/internet/basic-port-summary")
        self.assertEqual(operation.operation_id, "site_internet_basic_port_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_wlan_group_summary_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/wlan-group-summary")
        self.assertEqual(operation.operation_id, "site_wlan_group_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_wlan_group_ssids_summary_requires_opaque_group_reference(self):
        site_ref = "0123456789abcdef01234567"
        group_ref = "89abcdef0123456789abcdef"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/wlan-groups/{group_ref}/ssids-summary")
        self.assertEqual(operation.operation_id, "site_wlan_group_ssids_summary")
        self.assertEqual(bindings, (("site_ref", site_ref), ("wlan_group_ref", group_ref)))

    def test_site_wlan_group_ssid_config_requires_site_group_and_ssid_refs(self):
        site_ref, group_ref, ssid_ref = "0" * 24, "1" * 24, "2" * 24
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/wlan-groups/{group_ref}/ssids/{ssid_ref}/config-summary")
        self.assertEqual(operation.operation_id, "site_wlan_group_ssid_config_summary")
        self.assertEqual(bindings, (("site_ref", site_ref), ("wlan_group_ref", group_ref),
                                    ("ssid_ref", ssid_ref)))

    def test_site_lte_wan_configuration_is_site_bound(self):
        site_ref = "3" * 24
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/internet/lte-wan-config-summary")
        self.assertEqual(operation.operation_id, "site_lte_wan_config_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_wlan_group_detail_requires_opaque_group_reference(self):
        site_ref = "0123456789abcdef01234567"
        group_ref = "89abcdef0123456789abcdef"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/wlan-groups/{group_ref}/detail")
        self.assertEqual(operation.operation_id, "site_wlan_group_detail_summary")
        self.assertEqual(bindings, (("site_ref", site_ref), ("wlan_group_ref", group_ref)))

    def test_site_lock_to_ap_brief_inventory_route_uses_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/lock-to-ap/ap-inventory")
        self.assertEqual(operation.operation_id, "site_lock_to_ap_brief_inventory")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_ineligible_interference_ap_summary_route_uses_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/wifi/interference-ineligible-ap-summary")
        self.assertEqual(operation.operation_id,
                         "site_ineligible_interference_ap_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_batch_interference_ap_summary_route_uses_opaque_history_reference(self):
        site_ref = "a" * 24
        history_ref = "b" * 24
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/wifi/interference-history/{history_ref}/ap-summary")
        self.assertEqual(operation.operation_id, "site_batch_interference_ap_summary")
        self.assertEqual(bindings, (("site_ref", site_ref), ("history_ref", history_ref)))

    def test_batch_wifi_interference_route_uses_opaque_history_reference(self):
        site_ref, history_ref = "a" * 24, "b" * 24
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/wifi/interference-history/"
            f"{history_ref}/wifi-interference-summary")
        self.assertEqual(operation.operation_id, "site_batch_wifi_interference_summary")
        self.assertEqual(bindings, (("site_ref", site_ref), ("history_ref", history_ref)))

    def test_interference_scan_eligible_summary_route_uses_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/wifi/interference-scan-eligible-summary")
        self.assertEqual(operation.operation_id, "site_interference_scan_eligible_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_vpn_session_summary_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/vpn-session-summary")
        self.assertEqual(operation.operation_id, "site_vpn_session_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_dhcp_candidate_summary_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/dhcp-server-candidates")
        self.assertEqual(operation.operation_id, "site_dhcp_candidate_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_network_reservation_summary_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/dhcp-reservation-summary")
        self.assertEqual(operation.operation_id, "site_network_reservation_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_dhcp_reservation_summary_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/dhcp-reservations-summary")
        self.assertEqual(operation.operation_id, "site_dhcp_reservation_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_dhcp_snooping_status_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/dhcp-snooping-status")
        self.assertEqual(operation.operation_id, "site_dhcp_snooping_status")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_dhcp_snoops_summary_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/dhcp-snoops-summary")
        self.assertEqual(operation.operation_id, "site_dhcp_snoops_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_mdns_rule_summary_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/mdns-rule-summary")
        self.assertEqual(operation.operation_id, "site_mdns_rule_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_mdns_profile_summary_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/bonjour/profiles/summary")
        self.assertEqual(operation.operation_id, "site_mdns_profile_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_ddns_summary_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/ddns-summary")
        self.assertEqual(operation.operation_id, "site_ddns_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_site_snmp_summary_route_uses_opaque_site_reference(self):
        site_ref = "0123456789abcdef01234567"
        operation, bindings = REGISTRY.match(
            "GET", f"/v1/sites/{site_ref}/snmp-summary")
        self.assertEqual(operation.operation_id, "site_snmp_settings_summary")
        self.assertEqual(bindings, (("site_ref", site_ref),))

    def test_switch_port_read_routes_accept_only_bounded_numeric_indexes(self):
        site_ref, switch_ref = "a" * 24, "b" * 24
        for port in ("0", "1", "4096"):
            for suffix, operation_id in (("poe", "switch_port_poe_mode"),
                                         ("status", "switch_port_status")):
                path = f"/v1/sites/{site_ref}/switches/{switch_ref}/ports/{port}/{suffix}"
                self.assertEqual(REGISTRY.match("GET", path)[0].operation_id, operation_id)
        for port in ("4097", "9999", "-1", "0001"):
            with self.assertRaises(RegistryError):
                REGISTRY.match("GET", f"/v1/sites/{site_ref}/switches/{switch_ref}/ports/{port}/status")


if __name__ == "__main__":
    unittest.main()
