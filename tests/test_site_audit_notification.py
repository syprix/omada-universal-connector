import unittest

from app.site_audit_notification import (
    MAX_AUDIT_LOG_NOTIFICATIONS,
    SiteAuditNotificationError,
    project_site_audit_notification,
)


class OpaqueWebhookConfig(dict):
    def __iter__(self):
        raise AssertionError("webhookConfig contents must not be accessed")

    def __len__(self):
        raise AssertionError("webhookConfig contents must not be accessed")

    def items(self):
        raise AssertionError("webhookConfig contents must not be accessed")


class OpaqueNotificationList(list):
    def __iter__(self):
        raise AssertionError("notification rows must not be accessed")


class SiteAuditNotificationTests(unittest.TestCase):
    def test_only_top_level_states_and_bounded_array_count_are_projected(self):
        result = project_site_audit_notification({
            "webhookConfig": OpaqueWebhookConfig(url="private-url", token="private-token"),
            "auditLogNotifications": OpaqueNotificationList([
                {"rule": "private-rule", "destination": "private-destination"},
                {"rule": "private-rule-2", "destination": "private-destination-2"},
            ]),
        })

        self.assertEqual(result["data"], {
            "webhook_config_state": "present_object_redacted",
            "audit_log_notifications_state": "present_array",
            "audit_log_notification_count": 2,
            "omitted_notification_count": 0,
            "invalid_field_count": 0,
            "unknown_field_count": 0,
        })
        self.assertFalse(result["partial"])
        for secret in ("private-url", "private-token", "private-rule", "private-destination"):
            self.assertNotIn(secret, str(result))

    def test_optional_fields_remain_distinguishable_when_absent_or_null(self):
        result = project_site_audit_notification({
            "webhookConfig": None,
            "auditLogNotifications": None,
        })
        self.assertEqual(result["data"]["webhook_config_state"], "null")
        self.assertEqual(result["data"]["audit_log_notifications_state"], "null")
        self.assertIsNone(result["data"]["audit_log_notification_count"])
        self.assertFalse(result["partial"])

        missing = project_site_audit_notification({})
        self.assertEqual(missing["data"]["webhook_config_state"], "missing")
        self.assertEqual(missing["data"]["audit_log_notifications_state"], "missing")

    def test_invalid_shapes_unknown_fields_and_large_arrays_are_partial(self):
        invalid = project_site_audit_notification({
            "webhookConfig": "secret-config",
            "auditLogNotifications": {},
            "private": "private-value",
        })
        self.assertEqual(invalid["data"]["invalid_field_count"], 2)
        self.assertEqual(invalid["data"]["unknown_field_count"], 1)
        self.assertTrue(invalid["partial"])
        for secret in ("secret-config", "private-value", "private"):
            self.assertNotIn(secret, str(invalid))

        capped = project_site_audit_notification({
            "auditLogNotifications": [None] * (MAX_AUDIT_LOG_NOTIFICATIONS + 4),
        })
        self.assertEqual(capped["data"]["audit_log_notification_count"], MAX_AUDIT_LOG_NOTIFICATIONS)
        self.assertEqual(capped["data"]["omitted_notification_count"], 4)
        self.assertTrue(capped["partial"])

    def test_rejects_non_object_and_oversized_top_level_shapes(self):
        for value in (None, [], "bad", {str(i): None for i in range(65)}):
            with self.subTest(value=type(value).__name__), self.assertRaises(
                    SiteAuditNotificationError):
                project_site_audit_notification(value)


if __name__ == "__main__":
    unittest.main()
