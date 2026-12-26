
"""
HireFlow AI - Central Assistant Workflow

Supports:
1. Job listing
2. Job details
3. Application status
4. JD generation
5. Resume screening preview
6. Candidate comparison

Resume screening requires separate recruiter approval.
Candidate comparison is evidence-based.
No candidate is automatically accepted or rejected.
"""

import asyncio
import re

from typing import Any, TypedDict

from langgraph.graph import StateGraph, START, END
import asyncio

from typing import Any, TypedDict

from hireflow.schemas.assistant import (
    AssistantIntentResult,
    AssistantResponse,
    ScreeningPreview,
)

from langgraph.graph import StateGraph, START, END

from hireflow.core.azure import safe_error


from hireflow.schemas.comparison import (
    CandidateComparisonResult,
    ComparisonCandidate,
    CandidateComparisonAssessment,
)

from hireflow.schemas.comparison import (
    CandidateComparisonResult,
)

from hireflow.schemas.jd import AgentReply

from hireflow.services.intent_router import classify_intent

from hireflow.services.assistant_memory import (
    get_recent_history,
)

from hireflow.services.job_action_agent import (
    generate_job_draft,
)

from hireflow.services.screening_assistant import (
    prepare_job_screening,
)

from hireflow.services.comparison_service import (
    compare_candidates_for_owner,
)
from hireflow.services.hiring_report import generate_hiring_report
from hireflow.services.communication_drafts import draft_recruiter_email, email_draft_fields
from hireflow.services.application_monitor import review_application_counts
from hireflow.services.onboarding_drafts import offer_letter_draft, onboarding_checklist

from hireflow.services.mcp_client import (
    list_hiring_jobs,
    get_job_details,
    get_application_status,
)


# --------------------------------------------------
# 1. WORKFLOW STATE
# --------------------------------------------------

class AssistantWorkflowState(TypedDict, total=False):

    question: str

    history: list[dict[str, str]]

    jd_agent_history: list[dict[str, str]]

    owner_email: str

    intent: AssistantIntentResult

    tool_result: Any

    execution_error: str

    response: AssistantResponse


# --------------------------------------------------
# 2. FORMAT JOB LIST
# --------------------------------------------------

def format_job_list(data: Any) -> str:

    if isinstance(data, dict):

        if isinstance(data.get("result"), list):
            data = data["result"]

        else:

            for key in ("jobs", "items", "data"):

                if isinstance(data.get(key), list):
                    data = data[key]
                    break

            else:

                if "job_id" in data:
                    data = [data]
                else:
                    data = []

    if not isinstance(data, list):
        return "I could not process the returned job list."

    job_records = [
        job for job in data
        if isinstance(job, dict)
    ]

    if not job_records:
        return "No matching jobs were found in HireFlow."

    lines = [
        f"I found {len(job_records)} job(s):"
    ]

    for index, job in enumerate(job_records, start=1):

        lines.append(
            f"{index}. {job.get('title', 'Untitled job')}"
            f" | Job ID: {job.get('job_id', 'Not available')}"
            f" | Status: {job.get('status', 'Not available')}"
            f" | Location: {job.get('location', 'Not available')}"
        )

    return "\n".join(lines)


# --------------------------------------------------
# 3. FORMAT JOB DETAILS
# --------------------------------------------------

def format_job_details(data: Any) -> str:

    if not isinstance(data, dict):
        return "The job details could not be processed."

    if not data.get("found"):
        return data.get("message", "Job not found.")

    job = data.get("job", {})

    if not isinstance(job, dict):
        return "The requested job details are unavailable."

    skills = job.get("required_skills", [])

    if isinstance(skills, list):
        skills_text = ", ".join(str(skill) for skill in skills)
    else:
        skills_text = str(skills)

    return (
        f"Job: {job.get('title', 'Not available')}\n"
        f"Job ID: {job.get('job_id', 'Not available')}\n"
        f"Department: {job.get('department', 'Not available')}\n"
        f"Location: {job.get('location', 'Not available')}\n"
        f"Experience: {job.get('experience_years', 'Not available')} years\n"
        f"Required skills: {skills_text or 'Not available'}\n"
        f"Status: {job.get('status', 'Not available')}\n\n"
        f"Description:\n"
        f"{job.get('description', 'Not available')}"
    )


# --------------------------------------------------
# 4. FORMAT APPLICATION STATUS
# --------------------------------------------------

def format_application_status(data: Any) -> str:

    if not isinstance(data, dict):
        return "Application status could not be processed."

    if not data.get("found"):
        return data.get("message", "Job not found.")

    counts = data.get("processing_status_counts", {})

    if not isinstance(counts, dict):
        counts = {}

    lines = [
        f"Application summary for {data.get('job_title', 'this job')}:",
        f"Job ID: {data.get('job_id', 'Not available')}",
        f"Total applications: {data.get('total_applications', 0)}",
        "",
        "Processing status:"
    ]

    if counts:

        for status, count in sorted(counts.items()):
            lines.append(f"- {status}: {count}")

    else:
        lines.append("- No applications have been received.")

    return "\n".join(lines)


# --------------------------------------------------
# 5. FORMAT CANDIDATE COMPARISON
# --------------------------------------------------

def format_candidate_comparison(
    result: CandidateComparisonResult,
) -> str:
    """
    Creates a readable summary of candidate comparison.

    This function does not make hiring decisions.
    """

    lines = [
        f"Candidate Comparison: {result.job_title}",
        f"Job ID: {result.job_id}",
        "",
        f"Candidates compared: {len(result.candidates)}",
        "",
        "Evidence-based comparison:"
    ]

    for candidate in result.candidates:

        lines.append("")
        lines.append(candidate.candidate_label)

        if not candidate.assessments:
            lines.append("- No assessment details available.")
            continue

        for assessment in candidate.assessments:

            lines.append(
                f"- {assessment.criterion_id}: "
                f"{assessment.status.upper()}"
            )

            lines.append(
                f"  Explanation: {assessment.explanation}"
            )

    if result.limitations:

        lines.extend([
            "",
            "Limitations:"
        ])

        for limitation in result.limitations:
            lines.append(f"- {limitation}")

    lines.extend([
        "",
        "Note: This comparison supports recruiter review. "
        "It does not automatically accept or reject candidates."
    ])

    return "\n".join(lines)


# --------------------------------------------------
# 6. NODE: CLASSIFY REQUEST
# --------------------------------------------------

async def classify_step(
    state: AssistantWorkflowState,
) -> dict:

    intent = await classify_intent(
        question=state["question"],
        conversation_history=state.get("history", []),
    )

    return {
        "intent": intent
    }


# --------------------------------------------------
# 7. NODE: EXECUTE SELECTED OPERATION
# --------------------------------------------------

async def execute_step(
    state: AssistantWorkflowState,
) -> dict:

    intent = state["intent"]

    if intent.needs_clarification and intent.intent != "create_job":

        return {
            "tool_result": None
        }

    try:

        if intent.intent in {"draft_offer", "onboarding_checklist"}:
            if not state.get("owner_email"):
                raise ValueError("Authenticated recruiter identity is required.")
            text = offer_letter_draft() if intent.intent == "draft_offer" else onboarding_checklist()
            return {"tool_result": text}

        if intent.intent == "review_application_counts":
            owner_email = state.get("owner_email")
            if not owner_email:
                raise ValueError("Authenticated recruiter identity is required.")
            return {"tool_result": await asyncio.to_thread(review_application_counts, owner_email)}

        if intent.intent == "draft_email":
            if not state.get("owner_email"):
                raise ValueError("Authenticated recruiter identity is required.")
            return {"tool_result": draft_recruiter_email(state["question"])}

        if intent.intent == "generate_hiring_report":
            owner_email = state.get("owner_email")
            if not owner_email:
                raise ValueError("Authenticated recruiter identity is required.")
            return {"tool_result": await asyncio.to_thread(generate_hiring_report, owner_email)}

        # ------------------------------------------
        # JD GENERATION
        # ------------------------------------------

        if intent.intent == "create_job":

            previous_history = list(
                state.get("jd_agent_history", [])
            )

            previous_history = previous_history[-38:]

            reply = await asyncio.to_thread(
                generate_job_draft,
                previous_history,
                state["question"],
            )

            updated_history = [
                *previous_history,
                {
                    "role": "user",
                    "content": state["question"],
                },
                {
                    "role": "assistant",
                    "content": reply.model_dump_json(),
                },
            ]

            return {
                "tool_result": reply,
                "jd_agent_history": updated_history,
            }

        # ------------------------------------------
        # RESUME SCREENING PREVIEW
        # ------------------------------------------

        if intent.intent == "screen_candidates":

            owner_email = state.get("owner_email")

            if not owner_email:
                raise ValueError(
                    "Authenticated recruiter identity is required."
                )

            if intent.job_id is None:
                raise ValueError(
                    "A valid job ID is required for screening."
                )

            preview = await asyncio.to_thread(
                prepare_job_screening,
                intent.job_id,
                owner_email,
            )

            return {
                "tool_result": preview
            }

        # ------------------------------------------
        # CANDIDATE COMPARISON
        # ------------------------------------------

        if intent.intent == "compare_candidates":

            owner_email = state.get("owner_email")

            if not owner_email:
                raise ValueError(
                    "Authenticated recruiter identity is required."
                )

            if intent.job_id is None:
                raise ValueError(
                    "A valid job ID is required for candidate comparison."
                )

            comparison_result = await asyncio.to_thread(
                compare_candidates_for_owner,
                intent.job_id,
                owner_email,
            )

            return {
                "tool_result": comparison_result
            }

        # ------------------------------------------
        # EXISTING READ-ONLY OPERATIONS
        # ------------------------------------------

        if intent.intent == "list_jobs":

            owner_email = state.get("owner_email")
            if not owner_email:
                raise ValueError("Authenticated recruiter identity is required.")
            result = await list_hiring_jobs(
                include_archived=intent.include_archived,
                owner_email=owner_email,
            )

        elif intent.intent == "get_job_details":

            if intent.job_id is None:
                return {"tool_result": None}

            owner_email = state.get("owner_email")
            if not owner_email:
                raise ValueError("Authenticated recruiter identity is required.")
            result = await get_job_details(
                intent.job_id, owner_email=owner_email
            )

        elif intent.intent == "get_application_status":

            if intent.job_id is None:
                return {"tool_result": None}

            owner_email = state.get("owner_email")
            if not owner_email:
                raise ValueError("Authenticated recruiter identity is required.")
            result = await get_application_status(
                intent.job_id, owner_email=owner_email
            )

        else:

            result = None

        return {
            "tool_result": result
        }

    except Exception as error:

        return {
            "execution_error": safe_error(error)
        }


# --------------------------------------------------
# 8. NODE: PREPARE FINAL RESPONSE
# --------------------------------------------------

def respond_step(
    state: AssistantWorkflowState,
) -> dict:

    intent = state["intent"]

    jd_history = state.get("jd_agent_history", [])

    # ------------------------------------------
    # HANDLE CLARIFICATION
    # ------------------------------------------

    if intent.needs_clarification and intent.intent not in {"create_job", "prepare_interview", "schedule_interview", "get_interview_schedule", "update_job", "send_email"}:

        message = (
            intent.clarification_question
            or "Please provide the required information."
        )

        return {
            "response": AssistantResponse(
                message=message,
                intent=intent.intent,
                jd_agent_history=jd_history,
            )
        }

    # ------------------------------------------
    # HANDLE EXECUTION ERROR
    # ------------------------------------------

    if state.get("execution_error"):

        return {
            "response": AssistantResponse(
                message=state["execution_error"],
                intent=intent.intent,
                success=False,
                jd_agent_history=jd_history,
            )
        }

    data = state.get("tool_result")

    # These screens retain their own owner checks and approval gates. Merely
    # routing a request never creates a draft, calendar event or external message.
    destinations = {
        "prepare_interview": ("Interviews", "Open interview preparation to select a shortlisted application and review its question bank."),
        "schedule_interview": ("Scheduling", "Open scheduling to review available slots and explicitly approve an invitation."),
        "get_interview_schedule": ("Scheduling", "Open scheduling to review existing proposals and bookings."),
        "update_job": ("Manage jobs", "Open job management to select and review the changes to your job."),
        "send_email": ("Recruiter email", "Open Recruiter email to compose and review the recipient, subject and message. Sending requires your explicit approval."),
    }
    if intent.intent in destinations:
        page, message = destinations[intent.intent]
        # Take IDs only from an explicit application reference, never from a
        # model guess or an unrelated number such as job ID or experience.
        match = re.search(r'\bapplication\s*(?:id\s*)?#?\s*(\d+)\b', state.get('question', ''), re.IGNORECASE)
        app_id = int(match.group(1)) if match and int(match.group(1)) > 0 else None
        if page not in {'Interviews', 'Scheduling'}:
            app_id = None
        return {"response": AssistantResponse(message=message, intent=intent.intent, success=True, next_page=page, application_id=app_id, jd_agent_history=jd_history)}

    if intent.intent in {"generate_hiring_report", "review_application_counts"}:
        if not isinstance(data, str) or not data.strip():
            return {"response": AssistantResponse(message="The hiring report could not be generated.", intent=intent.intent)}
        return {"response": AssistantResponse(message=data, intent=intent.intent, success=True, jd_agent_history=jd_history)}

    if intent.intent == "draft_email":
        fields = email_draft_fields(data)
        return {"response": AssistantResponse(message=data, intent=intent.intent, success=True,
                    next_page="Recruiter email" if fields else None, email_draft=fields, jd_agent_history=jd_history)}

    if intent.intent in {"draft_offer", "onboarding_checklist"}:
        return {"response": AssistantResponse(message=data, intent=intent.intent, success=True, next_page="Offer & onboarding", jd_agent_history=jd_history)}

    # ------------------------------------------
    # JD AGENT RESPONSE
    # ------------------------------------------

    if intent.intent == "create_job":

        if not isinstance(data, AgentReply):

            return {
                "response": AssistantResponse(
                    message="The JD assistant could not prepare a response.",
                    intent="create_job",
                    jd_agent_history=jd_history,
                )
            }

        return {
            "response": AssistantResponse(
                message=data.message,
                intent="create_job",
                success=True,
                needs_approval=data.draft is not None,
                draft=data.draft,
                jd_agent_history=jd_history,
            )
        }

    # ------------------------------------------
    # SCREENING PREVIEW RESPONSE
    # ------------------------------------------

    if intent.intent == "screen_candidates":

        if not isinstance(data, dict):

            return {
                "response": AssistantResponse(
                    message="A screening preview could not be prepared.",
                    intent="screen_candidates",
                )
            }

        preview = ScreeningPreview.model_validate(data)

        if preview.eligible_count == 0:

            skipped_text = ", ".join(
                f"{status}: {count}"
                for status, count in preview.skipped_counts.items()
            )

            message = (
                f"I found Job #{preview.job_id}, "
                f"{preview.job_title}, but there are no eligible "
                "resumes waiting for screening."
            )

            if skipped_text:
                message += f"\nAlready processed or skipped: {skipped_text}"

            return {
                "response": AssistantResponse(
                    message=message,
                    intent="screen_candidates",
                    success=True,
                    screening_preview=preview,
                )
            }

        message = (
            f"I found Job #{preview.job_id}: {preview.job_title}.\n\n"
            f"Total applications: {preview.total_applications}\n"
            f"Eligible resumes: {preview.eligible_count}\n\n"
            "The eligible resumes will be sent to your configured "
            "Azure models for parsing and evidence-based matching. "
            "Please review the screening preview and confirm before processing."
        )

        return {
            "response": AssistantResponse(
                message=message,
                intent="screen_candidates",
                success=True,
                needs_approval=True,
                screening_preview=preview,
            )
        }

    # ------------------------------------------
    # CANDIDATE COMPARISON RESPONSE
    # ------------------------------------------

    if intent.intent == "compare_candidates":

        if not isinstance(data, CandidateComparisonResult):

            return {
                "response": AssistantResponse(
                    message=(
                        "Candidate comparison could not be prepared. "
                        "Please verify that the job has at least two "
                        "valid evaluated candidates."
                    ),
                    intent="compare_candidates",
                    success=False,
                    jd_agent_history=jd_history,
                )
            }

        message = format_candidate_comparison(data)

        return {
            "response": AssistantResponse(
                message=message,
                intent="compare_candidates",
                success=True,
                comparison_result=data,
                jd_agent_history=jd_history,
            )
        }

    # ------------------------------------------
    # READ-ONLY RESPONSE FORMATTING
    # ------------------------------------------

    if intent.intent == "list_jobs":

        message = format_job_list(data)
        success = True

    elif intent.intent == "get_job_details":

        message = format_job_details(data)

        success = (
            isinstance(data, dict)
            and data.get("found") is True
        )

    elif intent.intent == "get_application_status":

        message = format_application_status(data)

        success = (
            isinstance(data, dict)
            and data.get("found") is True
        )

    elif intent.intent == "general_question":

        message = (
            "I am HireFlow AI. I can retrieve hiring jobs, "
            "job requirements and application status. "
            "I can also generate job descriptions, prepare "
            "resume screening previews and compare evaluated candidates."
        )

        success = True

    else:

        message = (
            f"The '{intent.intent}' operation has been identified, "
            "but it is not enabled yet. No action was performed."
        )

        success = False

    return {
        "response": AssistantResponse(
            message=message,
            intent=intent.intent,
            success=success,
            jd_agent_history=jd_history,
        )
    }


# --------------------------------------------------
# 9. BUILD LANGGRAPH WORKFLOW
# --------------------------------------------------

def build_assistant_workflow():

    graph = StateGraph(AssistantWorkflowState)

    graph.add_node("classify", classify_step)
    graph.add_node("execute", execute_step)
    graph.add_node("respond", respond_step)

    graph.add_edge(START, "classify")
    graph.add_edge("classify", "execute")
    graph.add_edge("execute", "respond")
    graph.add_edge("respond", END)

    return graph.compile()


# --------------------------------------------------
# 10. PUBLIC ASSISTANT FUNCTION
# --------------------------------------------------

async def run_assistant_workflow(
    question: str,
    conversation_history=None,
    jd_agent_history=None,
    owner_email: str | None = None,
) -> AssistantResponse:

    if not isinstance(question, str) or not question.strip():

        raise ValueError("Please enter a valid question.")

    if len(question) > 2000:

        raise ValueError("Question cannot exceed 2000 characters.")

    history = get_recent_history(
        conversation_history or [],
        max_messages=12,
    )

    workflow = build_assistant_workflow()

    result = await workflow.ainvoke(
        {
            "question": question.strip(),
            "history": history,
            "jd_agent_history": jd_agent_history or [],
            "owner_email": owner_email,
        },
        config={
            "recursion_limit": 10,
        },
    )

    return result["response"]
