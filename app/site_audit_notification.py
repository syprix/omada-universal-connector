"""Redacted site audit-notification coverage from the documented response shape."""
from __future__ import annotations

from typing import Any


MAX_AUDIT_LOG_NOTIFICATIONS = 256
MAX_TOP_LEVEL_FIELDS = 64


class SiteAuditNotificationError(ValueError):
    """Raised when the site audit-notification response exceeds safe bounds."""


def project_site_audit_notification(result: Any) -> dict[str, object]:
    """Project only the presence/type of documented top-level fields and array size."""
    if not isinstance(result, dict) or len(result) > MAX_TOP_LEVEL_FIELDS:
        raise SiteAuditNotificationError("response_invalid")

    invalid_count = 0
    unknown_field_count = len(set(result) - {"webhookConfig", "auditLogNotifications"})

    if "webhookConfig" not in result:
        webhook_state = "missing"
    elif result["webhookConfig"] is None:
        webhook_state = "null"
    elif isinstance(result["webhookConfig"], dict):
        webhook_state = "present_object_redacted"
    else:
        webhook_state = "invalid"
        invalid_count += 1

    notification_count: int | None = None
    capped_count = 0
    if "auditLogNotifications" not in result:
        notifications_state = "missing"
    elif result["auditLogNotifications"] is None:
        notifications_state = "null"
    elif isinstance(result["auditLogNotifications"], list):
        notifications_state = "present_array"
        raw_count = len(result["auditLogNotifications"])
        notification_count = min(raw_count, MAX_AUDIT_LOG_NOTIFICATIONS)
        capped_count = max(0, raw_count - MAX_AUDIT_LOG_NOTIFICATIONS)
    else:
        notifications_state = "invalid"
        invalid_count += 1

    return {
        "data": {
            "webhook_config_state": webhook_state,
            "audit_log_notifications_state": notifications_state,
            "audit_log_notification_count": notification_count,
            "omitted_notification_count": capped_count,
            "invalid_field_count": invalid_count,
            "unknown_field_count": unknown_field_count,
        },
        "partial": bool(invalid_count or unknown_field_count or capped_count),
    }
