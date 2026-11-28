import unittest

from app.site_documented_url_presence import project_site_documented_url_presence


class SiteDocumentedUrlPresenceTests(unittest.TestCase):
    def test_missing_result_and_missing_field_are_distinct_from_values(self):
        missing_result = project_site_documented_url_presence(None, result_present=False)
        missing_field = project_site_documented_url_presence({})

        self.assertEqual(missing_result["data"]["site_url_state"], "missing")
        self.assertFalse(missing_result["data"]["field_present"])
        self.assertEqual(missing_field["data"]["site_url_state"], "missing")
        self.assertFalse(missing_field["data"]["field_present"])

    def test_empty_and_nonempty_strings_expose_only_redacted_state(self):
        empty = project_site_documented_url_presence({"siteUrl": ""})
        nonempty = project_site_documented_url_presence(
            {"siteUrl": "PRIVATE-URL-SENTINEL"})

        self.assertEqual(empty["data"], {
            "site_url_state": "empty", "field_present": True, "type_valid": True})
        self.assertEqual(nonempty["data"], {
            "site_url_state": "present_nonempty", "field_present": True,
            "type_valid": True})
        self.assertNotIn("PRIVATE-URL-SENTINEL", repr(nonempty))

    def test_malformed_result_and_invalid_field_types_are_invalid(self):
        malformed = project_site_documented_url_presence(["not", "an", "object"])
        invalid = [project_site_documented_url_presence({"siteUrl": value})
                   for value in (None, 1, True, [], {})]

        self.assertEqual(malformed["data"]["site_url_state"], "invalid")
        self.assertIsNone(malformed["data"]["field_present"])
        for result in invalid:
            self.assertEqual(result["data"]["site_url_state"], "invalid")
            self.assertTrue(result["data"]["field_present"])
            self.assertFalse(result["data"]["type_valid"])


if __name__ == "__main__":
    unittest.main()
