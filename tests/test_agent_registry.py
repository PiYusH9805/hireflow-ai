
import unittest

from hireflow.services.agent_registry import (
    AgentRegistry,
    AgentRegistryError,
)


class TestAgentRegistry(unittest.TestCase):

    def setUp(self):
        self.registry = AgentRegistry()

    def test_register_agent(self):
        agent = object()

        self.registry.register("resume", agent)

        self.assertIs(
            self.registry.get("resume"),
            agent,
        )

    def test_agent_name_is_case_insensitive(self):
        agent = object()

        self.registry.register("Resume", agent)

        self.assertTrue(self.registry.has("RESUME"))

    def test_duplicate_registration_is_rejected(self):
        self.registry.register("resume", object())

        with self.assertRaises(AgentRegistryError):
            self.registry.register("resume", object())

    def test_replace_existing_agent(self):
        first = object()
        second = object()

        self.registry.register("resume", first)
        self.registry.register(
            "resume",
            second,
            replace=True,
        )

        self.assertIs(
            self.registry.get("resume"),
            second,
        )

    def test_unknown_agent_is_rejected(self):
        with self.assertRaises(AgentRegistryError):
            self.registry.get("unknown")

    def test_empty_agent_is_rejected(self):
        with self.assertRaises(AgentRegistryError):
            self.registry.register("resume", None)

    def test_list_agents(self):
        self.registry.register("resume", object())
        self.registry.register("matching", object())

        self.assertEqual(
            self.registry.list_agents(),
            ["matching", "resume"],
        )

    def test_unregister_agent(self):
        self.registry.register("resume", object())

        self.registry.unregister("resume")

        self.assertFalse(self.registry.has("resume"))

    def test_unregister_unknown_agent(self):
        with self.assertRaises(AgentRegistryError):
            self.registry.unregister("unknown")

    def test_empty_name_is_rejected(self):
        with self.assertRaises(AgentRegistryError):
            self.registry.register(" ", object())


if __name__ == "__main__":
    unittest.main()
