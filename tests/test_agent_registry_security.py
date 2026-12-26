
"""
HireFlow AI - Agent Registry Security Tests
"""

import unittest

from hireflow.services.agent_registry import (
    AgentRegistry,
    AgentRegistryError,
)


class TestAgentRegistrySecurity(unittest.TestCase):

    def setUp(self):
        self.registry = AgentRegistry()

    def test_empty_agent_name_rejected(self):
        with self.assertRaises(AgentRegistryError):
            self.registry.register("", object())

    def test_whitespace_agent_name_rejected(self):
        with self.assertRaises(AgentRegistryError):
            self.registry.register("   ", object())

    def test_none_agent_rejected(self):
        with self.assertRaises(AgentRegistryError):
            self.registry.register("resume", None)

    def test_duplicate_agent_registration_rejected(self):
        self.registry.register("resume", object())

        with self.assertRaises(AgentRegistryError):
            self.registry.register("resume", object())

    def test_case_insensitive_duplicate_rejected(self):
        self.registry.register("Resume", object())

        with self.assertRaises(AgentRegistryError):
            self.registry.register("RESUME", object())

    def test_unknown_agent_cannot_be_removed(self):
        with self.assertRaises(AgentRegistryError):
            self.registry.unregister("unknown")

    def test_unknown_agent_cannot_be_retrieved(self):
        with self.assertRaises(AgentRegistryError):
            self.registry.get("unknown")

    def test_agent_replacement_requires_explicit_flag(self):
        original_agent = object()
        new_agent = object()

        self.registry.register("resume", original_agent)

        with self.assertRaises(AgentRegistryError):
            self.registry.register("resume", new_agent)

        self.registry.register(
            "resume",
            new_agent,
            replace=True,
        )

        self.assertIs(
            self.registry.get("resume"),
            new_agent,
        )

    def test_registered_agent_count(self):
        self.registry.register("resume", object())
        self.registry.register("matching", object())

        self.assertEqual(
            len(self.registry.list_agents()),
            2,
        )

    def test_unregister_removes_agent(self):
        self.registry.register("resume", object())

        self.registry.unregister("resume")

        self.assertEqual(
            self.registry.list_agents(),
            [],
        )


if __name__ == "__main__":
    unittest.main()
