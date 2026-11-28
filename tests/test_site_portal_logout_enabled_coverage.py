import unittest

from app.site_portal_logout_enabled_coverage import (
    MAX_LOGOUT_ENABLED_ROWS,
    project_site_portal_logout_enabled,
)


class SitePortalLogoutEnabledCoverageTests(unittest.TestCase):
    def test_valid_empty_list_is_distinct(self):
        self.assertEqual(project_site_portal_logout_enabled([]), {
            "data": {
                "source_state": "empty",
                "row_count": 0,
                "string_count": 0,
                "non_string_count": 0,
            },
            "partial": False,
        })

    def test_counts_string_types_without_returning_values(self):
        result = project_site_portal_logout_enabled(["private", "", 7, None])
        self.assertEqual(result["data"], {
            "source_state": "present",
            "row_count": 4,
            "string_count": 2,
            "non_string_count": 2,
        })
        self.assertTrue(result["partial"])
        self.assertNotIn("private", repr(result))
        self.assertNotIn("", result["data"])

    def test_missing_and_malformed_results_are_distinct(self):
        missing = project_site_portal_logout_enabled(None, present=False)
        malformed = project_site_portal_logout_enabled(None)
        self.assertEqual(missing["data"]["source_state"], "missing")
        self.assertEqual(malformed["data"]["source_state"], "malformed")
        self.assertTrue(missing["partial"])
        self.assertTrue(malformed["partial"])

    def test_over_limit_is_capped_without_scanning_or_returning_values(self):
        at_limit = project_site_portal_logout_enabled(["private"] * MAX_LOGOUT_ENABLED_ROWS)
        self.assertEqual(at_limit["data"]["row_count"], MAX_LOGOUT_ENABLED_ROWS)
        self.assertEqual(at_limit["data"]["string_count"], MAX_LOGOUT_ENABLED_ROWS)
        self.assertFalse(at_limit["partial"])

        result = project_site_portal_logout_enabled(["private"] * (MAX_LOGOUT_ENABLED_ROWS + 20))
        self.assertEqual(result["data"], {
            "source_state": "over_limit",
            "row_count": MAX_LOGOUT_ENABLED_ROWS + 1,
            "string_count": None,
            "non_string_count": None,
        })
        self.assertTrue(result["partial"])
        self.assertNotIn("private", repr(result))


if __name__ == "__main__":
    unittest.main()
