from __future__ import annotations

import hashlib
import json
import os
import tempfile
import unittest
from unittest.mock import patch

from app.controller_roles import (
    ControllerRolesError, project_controller_roles,
)
from app.mcp import _tool
from app.openapi import OmadaOpenApiClient, OpenApiConfig, OpenApiError
from app.operation_registry import REGISTRY, RegistryError


class ControllerRoleProjectionTests(unittest.TestCase):
    """Fixture coverage for controller_roles and controller_available_roles."""

    def test_controller_roles_returns_only_bounded_category_counts(self) -> None:
        result = project_controller_roles([{
            "id": "private-role-id", "name": "Private Admin", "type": 0,
            "defaultRole": True, "source": 0,
            "privilege": {"devices": 2, "roles": 1, "network": 0},
        }], includes_privilege=True)
        data = result["data"]
        self.assertEqual(data["role_count"], 1)
        self.assertEqual(data["type_counts"], {"standard": 1})
        self.assertEqual(data["source_counts"], {"default": 1})
        self.assertEqual(data["permission_code_counts"], {"0": 1, "1": 1, "2": 1})
        self.assertFalse(result["partial"])
        for private in ("private-role-id", "Private Admin", "devices", "network"):
            self.assertNotIn(private, repr(result))

    def test_controller_available_roles_omits_privilege_counts(self) -> None:
        result = project_controller_roles([{
            "id": "private-id", "name": "Private role", "type": 1,
            "defaultRole": False, "source": 1,
        }], includes_privilege=False)
        self.assertEqual(result["data"]["type_counts"], {"customer": 1})
        self.assertIsNone(result["data"]["permission_code_counts"])
        self.assertFalse(result["partial"])
        self.assertNotIn("private-id", repr(result))
        self.assertNotIn("Private role", repr(result))

    def test_unknown_and_invalid_fields_mark_summary_partial(self) -> None:
        result = project_controller_roles([{
            "id": "id", "name": "name", "type": 8, "defaultRole": "yes",
            "source": 0, "privilege": {"private": 7}, "future": "drop",
        }], includes_privilege=True)
        self.assertTrue(result["partial"])
        self.assertEqual(result["data"]["unknown_field_count"], 3)
        self.assertGreater(result["data"]["invalid_count"], 0)
        self.assertNotIn("drop", repr(result))
        with self.assertRaises(ControllerRolesError):
            project_controller_roles([{}] * 501, includes_privilege=False)


class ControllerRoleReadTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = OmadaOpenApiClient(OpenApiConfig(
            "https://controller.example", "ctrl", "id", "secret", cert_sha256="a" * 64))

    def test_controller_roles_use_the_exact_fixed_get_paths(self) -> None:
        cases = (
            (self.client.read_controller_roles, "/openapi/v1/ctrl/roles",
             [{"id": "private", "name": "hidden", "type": 0,
               "defaultRole": True, "source": 0, "privilege": {"devices": 1}}],
             "controller_roles"),
            (self.client.read_controller_available_roles, "/openapi/v1/ctrl/roles/available",
             [{"id": "private", "name": "hidden", "type": 0,
               "defaultRole": True, "source": 0}], "controller_available_roles"),
        )
        for method, path, response, resource in cases:
            with self.subTest(resource=resource), \
                    patch.object(self.client, "_access_token", return_value="token"), \
                    patch.object(self.client, "_request_json", return_value={"result": response}) as request:
                result = method()
            request.assert_called_once_with("GET", path, token="token")
            self.assertEqual(result["resource"], resource)
            self.assertNotIn("private", repr(result))
            self.assertNotIn("hidden", repr(result))

    def test_optional_access_token_file_is_limited_to_available_roles_get(self) -> None:
        token = "offline-authorized-access-token-fixture"
        with tempfile.TemporaryDirectory() as directory:
            os.chmod(directory, 0o700)
            token_path = os.path.join(directory, "access-token")
            with open(token_path, "w", encoding="utf-8") as handle:
                handle.write(token)
            os.chmod(token_path, 0o600)
            client = OmadaOpenApiClient(OpenApiConfig(
                "https://controller.example", "ctrl", "id", "secret",
                cert_sha256="a" * 64,
                controller_available_roles_access_token_file=token_path,
            ))
            with patch.object(client, "_access_token", side_effect=AssertionError), \
                    patch.object(client, "_request_json", return_value={"result": []}) as request:
                result = client.read_controller_available_roles()
            request.assert_called_once_with(
                "GET", "/openapi/v1/ctrl/roles/available", token=token)
            self.assertNotIn(token, repr(result))

    def test_optional_token_uses_one_pinned_fixed_get_in_fake_transport(self) -> None:
        token = "offline-transport-token-fixture"
        certificate = b"offline-fake-controller-certificate"
        pin = hashlib.sha256(certificate).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            os.chmod(directory, 0o700)
            token_path = os.path.join(directory, "access-token")
            with open(token_path, "w", encoding="utf-8") as handle:
                handle.write(token)
            os.chmod(token_path, 0o600)
            client = OmadaOpenApiClient(OpenApiConfig(
                "https://controller.example", "ctrl", "id", "secret",
                cert_sha256=pin,
                controller_available_roles_access_token_file=token_path,
            ))
            calls: list[tuple[str, str, bytes | None, dict[str, str]]] = []

            class Response:
                status = 200

                @staticmethod
                def read(_limit: int) -> bytes:
                    return json.dumps({"errorCode": 0, "result": []}).encode()

                @staticmethod
                def getheader(_name: str, default: str = "") -> str:
                    return "application/json" if _name.lower() == "content-type" else default

            class Socket:
                @staticmethod
                def getpeercert(*, binary_form: bool) -> bytes:
                    assert binary_form
                    return certificate

            class Connection:
                def __init__(self, *_args: object, **_kwargs: object) -> None:
                    self.sock = Socket()

                def connect(self) -> None:
                    pass

                def request(self, method: str, path: str, body: bytes | None = None,
                            headers: dict[str, str] | None = None) -> None:
                    calls.append((method, path, body, headers or {}))

                @staticmethod
                def getresponse() -> Response:
                    return Response()

                @staticmethod
                def close() -> None:
                    pass

            with patch("app.openapi.http.client.HTTPSConnection", Connection):
                result = client.read_controller_available_roles()
            self.assertEqual(result["resource"], "controller_available_roles")
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0][0:2], ("GET", "/openapi/v1/ctrl/roles/available"))
            self.assertEqual(calls[0][3]["Authorization"], "AccessToken=" + token)
            self.assertNotIn(token, repr(result))

    def test_missing_or_rejected_optional_token_never_falls_back(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            missing = os.path.join(directory, "missing-token")
            client = OmadaOpenApiClient(OpenApiConfig(
                "https://controller.example", "ctrl", "id", "secret",
                cert_sha256="a" * 64,
                controller_available_roles_access_token_file=missing,
            ))
            with patch.object(client, "_access_token") as client_credentials, \
                    patch.object(client, "_request_json") as request:
                with self.assertRaises(OpenApiError) as raised:
                    client.read_controller_available_roles()
            self.assertEqual(raised.exception.code, "credential_file_unavailable")
            client_credentials.assert_not_called()
            request.assert_not_called()

            token_path = os.path.join(directory, "rejected-token")
            with open(token_path, "w", encoding="utf-8") as handle:
                handle.write("offline-rejected-token-fixture")
            os.chmod(token_path, 0o600)
            client = OmadaOpenApiClient(OpenApiConfig(
                "https://controller.example", "ctrl", "id", "secret",
                cert_sha256="a" * 64,
                controller_available_roles_access_token_file=token_path,
            ))
            denied = OpenApiError("openapi_permission_denied", upstream_http_status=403)
            with patch.object(client, "_access_token") as client_credentials, \
                    patch.object(client, "_request_json", side_effect=denied) as request:
                with self.assertRaises(OpenApiError) as raised:
                    client.read_controller_available_roles()
            self.assertEqual(raised.exception.code, "openapi_permission_denied")
            client_credentials.assert_not_called()
            self.assertEqual(request.call_count, 1)

    def test_insecure_or_malformed_token_file_fails_before_request(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            os.chmod(directory, 0o700)
            token_path = os.path.join(directory, "unsafe-token")
            with open(token_path, "w", encoding="utf-8") as handle:
                handle.write("offline-token-fixture")
            os.chmod(token_path, 0o644)
            client = OmadaOpenApiClient(OpenApiConfig(
                "https://controller.example", "ctrl", "id", "secret",
                cert_sha256="a" * 64,
                controller_available_roles_access_token_file=token_path,
            ))
            with patch.object(client, "_access_token") as client_credentials, \
                    patch.object(client, "_request_json") as request:
                with self.assertRaises(OpenApiError) as raised:
                    client.read_controller_available_roles()
            self.assertEqual(raised.exception.code, "credential_file_invalid")
            client_credentials.assert_not_called()
            request.assert_not_called()

            os.chmod(token_path, 0o600)
            with open(token_path, "w", encoding="utf-8") as handle:
                handle.write("offline-token\nfixture")
            with patch.object(client, "_access_token") as client_credentials, \
                    patch.object(client, "_request_json") as request:
                with self.assertRaises(OpenApiError) as raised:
                    client.read_controller_available_roles()
            self.assertEqual(raised.exception.code, "credential_file_invalid")
            client_credentials.assert_not_called()
            request.assert_not_called()

    def test_other_read_and_write_paths_keep_client_credentials(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            token_path = os.path.join(directory, "available-roles-token")
            with open(token_path, "w", encoding="utf-8") as handle:
                handle.write("available-roles-only-token-fixture")
            os.chmod(token_path, 0o600)
            client = OmadaOpenApiClient(OpenApiConfig(
                "https://controller.example", "ctrl", "id", "secret",
                cert_sha256="a" * 64,
                controller_available_roles_access_token_file=token_path,
            ))
            site_ref = "a" * 24
            client._site_ids_by_ref[site_ref] = "site_fixture"
            state = {"mode": 0, "timeRangeEnable": False, "resource": 0,
                     "timeRangeId": "", "timeRangeAction": 0}
            with patch.object(client, "_access_token", return_value="client-token-fixture") as token, \
                    patch.object(client, "_request_json", return_value={"result": []}) as request:
                client.read_controller_roles()
                client.put_rrm_mode(site_ref, state)
            self.assertEqual(token.call_count, 2)
            self.assertEqual(request.call_args_list[0].kwargs["token"], "client-token-fixture")
            self.assertEqual(request.call_args_list[1].kwargs["token"], "client-token-fixture")
            self.assertNotEqual(request.call_args_list[0].kwargs["token"],
                                "available-roles-only-token-fixture")
            self.assertNotEqual(request.call_args_list[1].kwargs["token"],
                                "available-roles-only-token-fixture")

    def test_access_token_file_environment_option_is_optional_and_fail_closed(self) -> None:
        env = {
            "OMADA_BASE_URL": "https://controller.example",
            "OMADA_CONTROLLER_ID": "ctrl",
            "OMADA_CLIENT_ID_FILE": "/protected/client-id",
            "OMADA_CLIENT_SECRET_FILE": "/protected/client-secret",
            "OMADA_CERT_SHA256": "a" * 64,
        }
        with patch.dict(os.environ, env, clear=True):
            self.assertIsNone(OpenApiConfig.from_env().controller_available_roles_access_token_file)
        with patch.dict(os.environ, {**env,
                                     "OMADA_CONTROLLER_AVAILABLE_ROLES_ACCESS_TOKEN_FILE":
                                     "/protected/roles-token"}, clear=True):
            config = OpenApiConfig.from_env()
            self.assertEqual(config.controller_available_roles_access_token_file,
                             "/protected/roles-token")
            self.assertNotIn("/protected/roles-token", repr(config))
        with patch.dict(os.environ, {**env,
                                     "OMADA_CONTROLLER_AVAILABLE_ROLES_ACCESS_TOKEN_FILE": " "},
                        clear=True):
            config = OpenApiConfig.from_env()
            self.assertEqual(config.controller_available_roles_access_token_file, "")
            self.assertNotIn("credential_file_invalid", repr(config))
            client = OmadaOpenApiClient(config)
            with patch.object(client, "_access_token", return_value="client-token-fixture"), \
                    patch.object(client, "_request_json", return_value={"result": []}) as request:
                client.read_controller_roles()
            request.assert_called_once_with(
                "GET", "/openapi/v1/ctrl/roles", token="client-token-fixture")
            with patch.object(client, "_access_token") as client_credentials, \
                    patch.object(client, "_request_json") as request:
                with self.assertRaisesRegex(OpenApiError, "credential_file_invalid"):
                    client.read_controller_available_roles()
            client_credentials.assert_not_called()
            request.assert_not_called()

    def test_external_access_token_is_not_a_public_route_argument(self) -> None:
        operation = REGISTRY.get("controller_available_roles")
        self.assertEqual(operation.public_template,
                         "/v1/controller/roles/available-summary")
        self.assertEqual(operation.local_arguments, ())
        self.assertEqual(_tool(operation)["inputSchema"]["properties"], {})
        with self.assertRaises(RegistryError):
            REGISTRY.match("GET", operation.public_template + "?access_token=fixture")

    def test_controller_role_paths_are_allowlisted_and_controller_bound(self) -> None:
        self.assertTrue(self.client._controller_roles_request_valid("/openapi/v1/ctrl/roles"))
        self.assertTrue(self.client._controller_available_roles_request_valid(
            "/openapi/v1/ctrl/roles/available"))
        self.assertFalse(self.client._controller_roles_request_valid("/openapi/v1/other/roles"))
        self.assertFalse(self.client._controller_available_roles_request_valid(
            "/openapi/v1/ctrl/roles/available?path=/other"))
        for path in ("/openapi/v1/ctrl/roles", "/openapi/v1/ctrl/roles/available"):
            with self.subTest(path=path), patch.object(
                    self.client, "_connection", side_effect=OpenApiError("connection_reached")):
                with self.assertRaisesRegex(OpenApiError, "connection_reached"):
                    self.client._request_json("GET", path)
        with patch.object(self.client, "_connection") as connection:
            with self.assertRaisesRegex(OpenApiError, "openapi_path_rejected"):
                self.client._request_json("POST", "/openapi/v1/ctrl/roles")
        connection.assert_not_called()


if __name__ == "__main__":
    unittest.main()
