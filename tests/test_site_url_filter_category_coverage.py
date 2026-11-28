from __future__ import annotations

import json
import unittest

from app.site_url_filter_category_coverage import (
    UrlFilterCategoryError,
    summarize_url_filter_categories,
)


class UrlFilterCategoryCoverageTests(unittest.TestCase):
    def test_empty_categories_are_valid_without_inference(self) -> None:
        result = summarize_url_filter_categories({"categories": {}, "protocolVer": "version-secret"})
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["reported_category_count"], 0)
        self.assertEqual(result["protocol_version_state"], "string")
        self.assertNotIn("version-secret", json.dumps(result))

    def test_category_keys_and_values_are_not_returned(self) -> None:
        result = summarize_url_filter_categories({
            "categories": {"private-label": {"private-field": "secret-value"}},
            "protocolVer": "secret-version",
        })
        self.assertEqual(result["reported_category_count"], 1)
        encoded = json.dumps(result)
        for secret in ("private-label", "secret-value", "secret-version"):
            self.assertNotIn(secret, encoded)

    def test_missing_null_invalid_and_limit(self) -> None:
        self.assertEqual(summarize_url_filter_categories({})["status"], "partial")
        self.assertEqual(summarize_url_filter_categories({"categories": None})[
            "category_container_state"], "null")
        self.assertEqual(summarize_url_filter_categories({"categories": []})[
            "category_container_state"], "invalid")
        self.assertEqual(summarize_url_filter_categories({"categories": {}, "protocolVer": 1})[
            "protocol_version_state"], "invalid")
        with self.assertRaises(UrlFilterCategoryError):
            summarize_url_filter_categories({"categories": {str(i): None for i in range(1001)}})


if __name__ == "__main__":
    unittest.main()
