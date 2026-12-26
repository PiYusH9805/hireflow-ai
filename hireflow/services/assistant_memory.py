
"""
HireFlow AI - Assistant Conversation Memory

Manages the recent conversation between a recruiter
and the HireFlow AI assistant.

Current version:
- Session-level conversation history
- Message validation
- Recent conversation retrieval
- History size limits

This module does not permanently store conversations.
"""

from typing import Any


# --------------------------------------------------
# 1. MEMORY CONFIGURATION
# --------------------------------------------------

MAX_HISTORY_MESSAGES = 12

MAX_MESSAGE_LENGTH = 5000

ALLOWED_ROLES = {
    "user",
    "assistant",
}


# --------------------------------------------------
# 2. VALIDATE HISTORY LIMIT
# --------------------------------------------------

def validate_history_limit(max_messages: int) -> None:
    """Ensure the requested history limit is valid."""

    if (
        not isinstance(max_messages, int)
        or isinstance(max_messages, bool)
        or max_messages < 1
    ):
        raise ValueError(
            "History limit must be a positive integer."
        )


# --------------------------------------------------
# 3. NORMALIZE CONVERSATION HISTORY
# --------------------------------------------------

def normalize_history(
    history: Any,
    max_messages: int = MAX_HISTORY_MESSAGES,
) -> list[dict[str, str]]:
    """
    Validate and normalize conversation history.

    Invalid messages are ignored.
    Only user and assistant messages are retained.
    """

    validate_history_limit(max_messages)

    if not isinstance(history, list):
        return []

    normalized = []

    for item in history:

        if not isinstance(item, dict):
            continue

        role = item.get("role")
        content = item.get("content")

        # Only allow user and assistant messages.
        if role not in ALLOWED_ROLES:
            continue

        if not isinstance(content, str):
            continue

        content = content.strip()

        if not content:
            continue

        # Prevent excessively large messages.
        content = content[:MAX_MESSAGE_LENGTH]

        normalized.append({
            "role": role,
            "content": content,
        })

    # Keep only the most recent messages.
    return normalized[-max_messages:]


# --------------------------------------------------
# 4. ADD A NEW MESSAGE
# --------------------------------------------------

def add_message(
    history: Any,
    role: str,
    content: str,
    max_messages: int = MAX_HISTORY_MESSAGES,
) -> list[dict[str, str]]:
    """
    Add a new message to conversation history.

    Returns a new history list.
    The original history is not modified.
    """

    validate_history_limit(max_messages)

    if role not in ALLOWED_ROLES:
        raise ValueError(
            "Role must be either 'user' or 'assistant'."
        )

    if not isinstance(content, str):
        raise ValueError(
            "Message content must be text."
        )

    content = content.strip()

    if not content:
        raise ValueError(
            "Message content cannot be empty."
        )

    if len(content) > MAX_MESSAGE_LENGTH:
        raise ValueError(
            f"Message cannot exceed {MAX_MESSAGE_LENGTH} characters."
        )

    # Clean existing conversation.
    updated_history = normalize_history(
        history,
        max_messages=max_messages,
    )

    # Add the new message.
    updated_history.append({
        "role": role,
        "content": content,
    })

    # Maintain the history limit.
    return updated_history[-max_messages:]


# --------------------------------------------------
# 5. GET RECENT CONVERSATION
# --------------------------------------------------

def get_recent_history(
    history: Any,
    max_messages: int = 6,
) -> list[dict[str, str]]:
    """
    Return recent messages for AI context.

    Default: Last six messages.
    """

    return normalize_history(
        history,
        max_messages=max_messages,
    )


# --------------------------------------------------
# 6. CLEAR CONVERSATION
# --------------------------------------------------

def clear_history() -> list[dict[str, str]]:
    """Return an empty conversation history."""

    return []
