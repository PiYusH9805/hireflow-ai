
"""
HireFlow AI - MCP Powered LangGraph Assistant

This assistant:
1. Accepts a recruiter question.
2. Uses Azure OpenAI to understand the question.
3. Selects an appropriate MCP tool.
4. Gets information from HireFlow.
5. Returns a normal-language answer.
"""

from langchain_openai import ChatOpenAI

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
)

from langgraph.graph import (
    START,
    END,
    MessagesState,
    StateGraph,
)

from langgraph.prebuilt import (
    ToolNode,
    tools_condition,
)

from hireflow.core.azure import read_settings

from hireflow.services.mcp_langgraph_tools import (
    get_hireflow_tools,
)


# --------------------------------------------------
# 1. ASSISTANT INSTRUCTIONS
# --------------------------------------------------

SYSTEM_PROMPT = """
You are HireFlow AI's recruitment assistant.

Your job is to answer recruiter questions using
the available HireFlow MCP tools.

RULES:

1. Use MCP tools when the question requires actual
   HireFlow database information.

2. Use list_hiring_jobs to find available jobs.

3. Use get_job_details to retrieve job requirements.

4. Use get_application_status_summary to retrieve
   application processing counts.

5. Never invent job details or application counts.

6. If a job is not found, clearly say so.

7. Do not reveal candidate names, email addresses,
   resume contents or other private information.

8. These tools are READ-ONLY.

9. Never claim that a job was created, edited,
   deleted, shortlisted or rejected.

10. Never make final hiring or rejection decisions.

11. Give clear and simple answers.

12. Reply in the same language as the recruiter.
"""


# --------------------------------------------------
# 2. CREATE AZURE CHAT MODEL
# --------------------------------------------------

def create_chat_model():
    """Connect LangChain with the existing Azure settings."""

    settings = read_settings()

    model = ChatOpenAI(
        model=settings["AZURE_OPENAI_DEPLOYMENT"],
        base_url=settings["base_url"],
        api_key=settings["AZURE_OPENAI_API_KEY"],
        temperature=0,
        timeout=45,
        max_retries=1,
    )

    return model


# --------------------------------------------------
# 3. CREATE LANGGRAPH ASSISTANT
# --------------------------------------------------

def create_mcp_assistant(owner_email: str):
    """Create an MCP assistant whose tools are bound to one recruiter."""

    tools = get_hireflow_tools(owner_email)

    # Create Azure model.
    model = create_chat_model()

    # Allow the model to select these tools.
    model_with_tools = model.bind_tools(tools)

    # This function calls the AI model.
    async def assistant_node(state: MessagesState):

        response = await model_with_tools.ainvoke(
            state["messages"]
        )

        return {
            "messages": [response]
        }

    # Create the graph.
    graph = StateGraph(MessagesState)

    # Add AI and MCP tool nodes.
    graph.add_node(
        "assistant",
        assistant_node,
    )

    graph.add_node(
        "tools",
        ToolNode(tools),
    )

    # Start with the assistant.
    graph.add_edge(
        START,
        "assistant",
    )

    # If AI requests a tool, execute it.
    # Otherwise, finish the conversation.
    graph.add_conditional_edges(
        "assistant",
        tools_condition,
        {
            "tools": "tools",
            "__end__": END,
        },
    )

    # After executing a tool, return to the AI.
    graph.add_edge(
        "tools",
        "assistant",
    )

    return graph.compile()


# --------------------------------------------------
# 4. EXTRACT FINAL ANSWER
# --------------------------------------------------

def get_answer_text(content):
    """Convert the AI response into readable text."""

    if isinstance(content, str):
        return content

    if isinstance(content, list):

        text_parts = []

        for item in content:

            if isinstance(item, dict) and "text" in item:
                text_parts.append(item["text"])

        return "\n".join(text_parts)

    return str(content)


# --------------------------------------------------
# 5. ASK THE MCP ASSISTANT
# --------------------------------------------------

async def ask_mcp_assistant(question: str, owner_email: str) -> str:
    """Send a recruiter question to the MCP-powered assistant."""

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Please enter a question.")

    if len(question) > 2000:
        raise ValueError(
            "Question is too long. Maximum 2000 characters."
        )

    # Create the assistant graph.
    assistant = create_mcp_assistant(owner_email)

    # Prepare the messages.
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=question.strip()),
    ]

    # Run the LangGraph workflow.
    result = await assistant.ainvoke(
        {
            "messages": messages
        },
        config={
            "recursion_limit": 10,
        },
    )

    # Get the final AI message.
    final_message = result["messages"][-1]

    return get_answer_text(
        final_message.content
    )
