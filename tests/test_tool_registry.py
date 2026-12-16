import unittest

from zirak_ai.tool_registry import (
    PermissionManager,
    ToolRegistry,
    ToolSpec,
)


class ToolRegistryTests(unittest.TestCase):
    def setUp(self):
        self.permissions = PermissionManager()
        self.registry = ToolRegistry(self.permissions)
        self.calls = []
        self.registry.register(
            ToolSpec(
                "weather",
                "Look up weather.",
                {
                    "type": "object",
                    "properties": {
                        "location": {
                            "type": "string",
                            "minLength": 1,
                            "maxLength": 80,
                        },
                        "days": {
                            "type": "integer",
                            "minimum": 1,
                            "maximum": 7,
                        },
                    },
                    "required": ["location"],
                    "additionalProperties": False,
                },
                "online.weather",
                lambda payload: self.calls.append(payload) or {"ok": True},
            )
        )

    def test_denied_permission_does_not_execute_handler(self):
        result = self.registry.execute("weather", {"location": "Taxila"})
        self.assertFalse(result.ok)
        self.assertIn("Permission required", result.error)
        self.assertEqual(self.calls, [])

    def test_granted_tool_executes_validated_input(self):
        self.permissions.grant("online.weather")
        result = self.registry.execute(
            "weather", {"location": "  Taxila  ", "days": 7}
        )
        self.assertTrue(result.ok)
        self.assertEqual(result.data, {"ok": True})
        self.assertEqual(self.calls, [{"location": "Taxila", "days": 7}])

    def test_invalid_or_extra_inputs_are_rejected(self):
        self.permissions.grant("online.weather")
        invalid = self.registry.execute(
            "weather", {"location": "Taxila", "days": 30}
        )
        extra = self.registry.execute(
            "weather", {"location": "Taxila", "shell": "not permitted"}
        )
        unknown = self.registry.execute("shell", {})
        self.assertFalse(invalid.ok)
        self.assertFalse(extra.ok)
        self.assertFalse(unknown.ok)
        self.assertEqual(self.calls, [])

    def test_duplicate_tool_registration_fails(self):
        with self.assertRaises(ValueError):
            self.registry.register(self.registry._tools["weather"])


if __name__ == "__main__":
    unittest.main()
