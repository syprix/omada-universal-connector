import unittest

from app.site_upgrade_schedule_inventory import (
    SiteUpgradeScheduleInventoryError,
    project_site_upgrade_schedule_inventory,
)


class SiteUpgradeScheduleInventoryTests(unittest.TestCase):
    def test_counts_documented_field_shapes_without_returning_values(self):
        row = {
            "id": "private-id",
            "name": "private-name",
            "status": True,
            "deviceMacs": ["private-mac"],
            "type": 1,
            "nextExecuteTime": 123456,
            "occurrenceTime": {"private-nested": "private-value"},
        }
        result = project_site_upgrade_schedule_inventory([row])
        self.assertEqual(result["row_count"], 1)
        self.assertFalse(result["partial"])
        self.assertEqual(result["field_coverage"]["name"]["type_valid"], 1)
        self.assertEqual(result["field_coverage"]["deviceMacs"]["type_valid"], 1)
        self.assertFalse(result["source_values_returned"])
        self.assertFalse(result["server_completeness_established"])
        self.assertFalse(result["schedule_semantics_interpreted"])
        for private in ("private-id", "private-name", "private-mac", "private-value", "123456"):
            self.assertNotIn(private, repr(result))

    def test_empty_and_missing_required_fields(self):
        empty = project_site_upgrade_schedule_inventory([])
        self.assertEqual(empty["row_count"], 0)
        self.assertFalse(empty["partial"])
        partial = project_site_upgrade_schedule_inventory([{"status": False}])
        self.assertTrue(partial["partial"])
        self.assertEqual(partial["field_coverage"]["name"]["missing"], 1)

    def test_invalid_and_unknown_fields_are_counted_without_values(self):
        result = project_site_upgrade_schedule_inventory([{
            "name": 5, "status": 1, "deviceMacs": ["x"] * 129,
            "type": True, "private-key": "private-value",
        }])
        self.assertTrue(result["partial"])
        self.assertEqual(result["unknown_field_occurrence_count"], 1)
        self.assertEqual(result["field_coverage"]["type"]["invalid"], 1)
        self.assertNotIn("private-key", repr(result))
        self.assertNotIn("private-value", repr(result))

    def test_rejects_invalid_container_rows_and_over_limit(self):
        for value in (None, {}, [{}] * 65):
            with self.subTest(value=type(value).__name__), self.assertRaises(
                    SiteUpgradeScheduleInventoryError):
                project_site_upgrade_schedule_inventory(value)
        invalid_row = project_site_upgrade_schedule_inventory([None])
        self.assertTrue(invalid_row["partial"])
        self.assertEqual(invalid_row["invalid_row_count"], 1)


if __name__ == "__main__":
    unittest.main()
