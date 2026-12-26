
import unittest

from hireflow.services.assistant_memory import (
    normalize_history,
    add_message,
    get_recent_history,
    clear_history,
)


class TestAssistantMemory(unittest.TestCase):

    def setUp(self):

        self.history = [
            {
                "role": "user",
                "content": "Show Python jobs.",
            },
            {
                "role": "assistant",
                "content": "I found three Python jobs.",
            },
        ]

    def test_normalize_history(self):

        result = normalize_history(self.history)

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["role"], "user")

    def test_invalid_messages_are_removed(self):

        history = [
            {"role": "user", "content": "Hello"},
            {"role": "system", "content": "Invalid role"},
            {"role": "assistant", "content": ""},
            {"role": "user", "content": 123},
            "invalid message",
        ]

        result = normalize_history(history)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["content"], "Hello")

    def test_add_user_message(self):

        result = add_message(
            self.history,
            "user",
            "Show applications for job 2.",
        )

        self.assertEqual(len(result), 3)
        self.assertEqual(result[-1]["role"], "user")

    def test_add_assistant_message(self):

        result = add_message(
            self.history,
            "assistant",
            "Here are the application details.",
        )

        self.assertEqual(result[-1]["role"], "assistant")

    def test_invalid_role_is_rejected(self):

        with self.assertRaises(ValueError):

            add_message(
                self.history,
                "system",
                "Invalid message",
            )

    def test_empty_message_is_rejected(self):

        with self.assertRaises(ValueError):

            add_message(
                self.history,
                "user",
                "   ",
            )

    def test_history_limit_is_enforced(self):

        history = self.history.copy()

        for number in range(15):

            history = add_message(
                history,
                "user",
                f"Message {number}",
                max_messages=5,
            )

        self.assertEqual(len(history), 5)
        self.assertEqual(
            history[-1]["content"],
            "Message 14",
        )

    def test_get_recent_history(self):

        history = self.history.copy()

        for number in range(8):

            history = add_message(
                history,
                "user",
                f"Message {number}",
                max_messages=20,
            )

        result = get_recent_history(
            history,
            max_messages=3,
        )

        self.assertEqual(len(result), 3)
        self.assertEqual(
            result[-1]["content"],
            "Message 7",
        )

    def test_clear_history(self):

        result = clear_history()

        self.assertEqual(result, [])

    def test_original_history_is_not_modified(self):

        original = self.history.copy()

        add_message(
            self.history,
            "user",
            "Another message",
        )

        self.assertEqual(self.history, original)


if __name__ == "__main__":
    unittest.main()

