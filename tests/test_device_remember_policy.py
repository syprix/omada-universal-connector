import unittest

from app.device_remember_policy import (
    DeviceRememberPolicyError, project_device_remember_policy,
)


class DeviceRememberPolicyTests(unittest.TestCase):
    def test_projects_documented_modes_without_source_number(self):
        expected = {0: "disabled", 1: "enabled", 2: "follow_site"}
        for value, label in expected.items():
            with self.subTest(value=value):
                projected = project_device_remember_policy({"remember": value})
                self.assertEqual(projected, {"remember_policy": label})
                self.assertNotIn(value, projected.values())

    def test_missing_and_invalid_values_are_rejected(self):
        for result in ({}, None, {"remember": None}, {"remember": True},
                       {"remember": -1}, {"remember": 3}, {"remember": "1"}):
            with self.subTest(result=result):
                with self.assertRaises(DeviceRememberPolicyError):
                    project_device_remember_policy(result)

    def test_unknown_fields_are_not_returned(self):
        result = project_device_remember_policy({"remember": 1, "private": "value"})
        self.assertEqual(result, {"remember_policy": "enabled"})


if __name__ == "__main__":
    unittest.main()
