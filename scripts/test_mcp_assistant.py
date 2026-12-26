
"""
HireFlow AI - MCP Assistant Terminal Tester

Tests the Azure + LangGraph + MCP assistant.
Type 'exit' to close the program.
"""

import asyncio
import sys

from pathlib import Path


# --------------------------------------------------
# 1. ADD PROJECT ROOT TO PYTHON PATH
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


# --------------------------------------------------
# 2. IMPORT PROJECT MODULES
# --------------------------------------------------

from hireflow.services.mcp_assistant import ask_mcp_assistant
from hireflow.core.azure import safe_error


# --------------------------------------------------
# 3. MAIN CHAT FUNCTION
# --------------------------------------------------

async def chat():

    print("=" * 55)
    print("       HIREFLOW AI - MCP ASSISTANT")
    print("=" * 55)

    print("\nAsk questions about your HireFlow jobs.")
    print("Type 'exit' to close the assistant.\n")

    while True:

        question = input("Recruiter: ").strip()

        if question.lower() in ("exit", "quit", "bye"):
            print("\nHireFlow Assistant: Goodbye!")
            break

        if not question:
            print("Please enter a question.\n")
            continue

        try:

            print("\nHireFlow is thinking...")

            answer = await ask_mcp_assistant(question)

            print("\nHireFlow AI:")
            print(answer)

        except Exception as error:

            print("\nAssistant could not complete the request.")
            print("Reason:", safe_error(error))

        print("\n" + "-" * 55 + "\n")


# --------------------------------------------------
# 4. START PROGRAM
# --------------------------------------------------

if __name__ == "__main__":

    try:
        asyncio.run(chat())

    except KeyboardInterrupt:
        print("\nAssistant stopped.")
