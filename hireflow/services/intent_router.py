
"""
HireFlow AI - Intent Router

Understands the recruiter's natural-language request
and converts it into a structured assistant intent.

This module only identifies intent.
It does not execute recruitment actions.
"""

import re

from langchain_openai import ChatOpenAI

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    AIMessage,
)

from hireflow.core.azure import read_settings

from hireflow.schemas.assistant import (
    AssistantIntentResult,
)


# --------------------------------------------------
# 1. INTENT ROUTER INSTRUCTIONS
# --------------------------------------------------

INTENT_SYSTEM_PROMPT = """
You are the Intent Router for HireFlow AI.

Understand the recruiter's request and return the
correct structured intent.

SUPPORTED INTENTS:

1. list_jobs
   - Show all jobs.
   - Show active or current openings.
   - Show archived jobs.

2. get_job_details
   - Show requirements of a particular job.
   - Retrieve job description.
   - Show required skills and experience.

3. get_application_status
   - Show application counts.
   - Show processing status for a job.

4. create_job
   - Create or generate a job description.

5. update_job
   - Update existing job information.

6. publish_job
   - Publish a job opening.

7. screen_candidates
   - Prepare or request resume screening for a job.
   - Do not confuse screening with candidate comparison.

8. compare_candidates
   - Compare candidates belonging to a particular job.
   - Compare evaluated candidates against job requirements.
   - Identify supported, partial, unverified and contradicted
     evidence for different criteria.
   - Understand requests such as:
     "Compare candidates for job 3."
     "Compare all candidates."
     "Which candidate has better matching skills?"
     "Show candidate comparison for job 5."
     "Job 2 ke candidates compare karo."
     "Candidates ka comparison dikhao."
   - A job ID is required.
   - Do not make final hiring decisions.
   - Do not automatically accept or reject candidates.

9. create_assessment
10. send_assessment
11. draft_email
20. draft_offer
    - Prepare an editable offer-letter draft for recruiter review.
21. onboarding_checklist
    - Prepare a general employee onboarding checklist.
12. send_email
13. schedule_interview
    - Find slots or book an interview after the recruiter reviews it.
    - This opens the existing scheduling screen; do not claim a booking.
14. get_interview_schedule
15. generate_hiring_report
19. review_application_counts
    - Check jobs due for a seven-day application-count review.
    - This is an on-demand local check, not a scheduled notification.
18. prepare_interview
    - Prepare an interview question bank or review interview preparation.

OTHER INTENTS:

16. general_question
17. unsupported

RULES:

1. Understand the actual meaning of the recruiter's request.
2. Use conversation history for follow-up questions.
3. Never invent a job ID.
4. Extract a job ID only when clearly provided or
   unambiguously available from conversation context.
5. If job details are requested without a job ID,
   request clarification.
6. If application status is requested without a job ID,
   request clarification.
7. If candidate screening is requested without a job ID,
   request clarification.
8. If candidate comparison is requested without a job ID,
   request clarification.
9. Do not confuse screening and comparison:
   - screen_candidates means screening resumes.
   - compare_candidates means comparing evaluated candidates.
10. Job listing rules:
    - "Show all jobs" means include_archived=true.
    - "Show every job" means include_archived=true.
    - "Show all active jobs" means include_archived=false.
    - "Show current openings" means include_archived=false.
    - Never exclude archived jobs when all jobs are requested.
11. Return confidence between 0 and 1.
12. Give clarification questions in the recruiter's language.
13. Do not execute actions or call external tools.
14. Never claim that an operation has been completed.
15. Never make candidate selection or rejection decisions.
16. Intent classification does not itself grant permission
    to execute recruitment operations.

Understand the request carefully and return structured output.
"""


# --------------------------------------------------
# 2. CREATE AZURE MODEL
# --------------------------------------------------

def create_intent_model():
    """
    Create an Azure OpenAI model for intent recognition.

    Reuses existing HireFlow Azure configuration.
    """

    settings = read_settings()

    model = ChatOpenAI(
        model=settings["AZURE_OPENAI_DEPLOYMENT"],
        base_url=settings["base_url"],
        api_key=settings["AZURE_OPENAI_API_KEY"],
        temperature=0,
        timeout=45,
        max_retries=1,
    )

    structured_model = model.with_structured_output(
        AssistantIntentResult,
        method="function_calling",
    )

    return structured_model


# --------------------------------------------------
# 3. PREPARE CONVERSATION HISTORY
# --------------------------------------------------

def prepare_history(conversation_history):
    """
    Convert previous chat messages into LangChain messages.

    Only the last six valid messages are used.
    """

    messages = []

    if not isinstance(conversation_history, list):
        return messages

    for item in conversation_history[-6:]:

        if not isinstance(item, dict):
            continue

        role = item.get("role")
        content = item.get("content")

        if not isinstance(content, str):
            continue

        content = content.strip()

        if not content:
            continue

        content = content[:1500]

        if role == "user":

            messages.append(
                HumanMessage(content=content)
            )

        elif role == "assistant":

            messages.append(
                AIMessage(content=content)
            )

    return messages


# --------------------------------------------------
# 4. VALIDATE INTENT RESULT
# --------------------------------------------------

def validate_intent_result(result):
    """
    Validate model output.

    Requests clarification when a required job ID is missing.
    """

    if not isinstance(result, AssistantIntentResult):
        result = AssistantIntentResult.model_validate(result)

    required_job_id_intents = {
        "get_job_details",
        "get_application_status",
        "screen_candidates",
        "compare_candidates",
    }

    if (
        result.intent in required_job_id_intents
        and result.job_id is None
    ):

        clarification = result.clarification_question

        if not clarification:

            if result.intent == "compare_candidates":
                clarification = "Which job's candidates would you like to compare?"

            elif result.intent == "screen_candidates":
                clarification = "For which job should I prepare the screening preview?"

            else:
                clarification = "Which job ID should I use?"

        result = result.model_copy(
            update={
                "needs_clarification": True,
                "clarification_question": clarification,
            }
        )

    return result


# --------------------------------------------------
# 5. DETERMINISTIC CANDIDATE COMPARISON DETECTION
# --------------------------------------------------

def _extract_job_id(question: str) -> int | None:
    """Return an explicitly written Job ID without guessing numbers."""

    for pattern in (
        r"\bjob\s*(?:id\s*)?(?:#\s*)?(\d+)\b",
        r"\b(?:opening|role)\s*(?:id\s*)?(?:#\s*)?(\d+)\b",
    ):
        match = re.search(pattern, question, flags=re.IGNORECASE)
        if match:
            value = int(match.group(1))
            return value if value > 0 else None
    return None


def _is_candidate_comparison_request(question: str) -> bool:
    """Recognize clear English/Hinglish comparison commands safely."""

    text = re.sub(r"[^a-z0-9#]+", " ", question.casefold()).strip()
    # Combined, negated, or external actions must go to the regular router.
    # Never silently drop the second part of a recruiter's instruction.
    if re.search(
        r"\b(?:not|never|dont|don t|nahi|nahin|nhi|mat|send|email|mail|"
        r"post|publish|order|buy|bhej|bhejo|bhejna|bhejdo|kharido|khareedo|"
        r"and|aur|then|phir)\b", text
    ):
        return False

    has_candidate = bool(
        re.search(r"\b(candidates?|applicants?|applicant profiles?)\b", text)
    )
    has_comparison = bool(re.search(r"\b(compare|comparison)\b", text))
    return has_candidate and has_comparison


def _build_deterministic_comparison_intent(
    question: str,
) -> AssistantIntentResult | None:
    """Route an unambiguous comparison without an avoidable model call."""

    if not _is_candidate_comparison_request(question):
        return None

    job_id = _extract_job_id(question)
    needs_clarification = job_id is None
    return AssistantIntentResult(
        intent="compare_candidates",
        confidence=1.0,
        job_id=job_id,
        needs_clarification=needs_clarification,
        clarification_question=(
            "Which job ID's candidates would you like to compare?"
            if needs_clarification else None
        ),
        reason=(
            "Explicit candidate-comparison command detected; "
            "no hiring decision is made."
        ),
    )


def _local_read_only_intent(question: str) -> AssistantIntentResult | None:
    """Recognize a few explicit local commands without contacting a model.

    Be conservative: leave negations, combined commands and requests to send,
    post or order for the regular router. A match never performs an action.
    """
    text = re.sub(r"[^a-z0-9]+", " ", question.casefold()).strip()
    if re.search(
        r'\b(?:not|never|dont|don t|nahi|nahin|nhi|mat|send|email|mail|post|publish|order|buy|'
        r'bhej|bhejo|bhejna|bhejdo|kharido|khareedo|and|aur|then|phir)\b', text
    ):
        return None
    matches = []
    if re.search(r'\b(?:offer letter|offer letter draft)\b', text) and re.search(r'\b(?:draft|prepare|create|banao|bana|banado|banaao|bnao|bna|taiyar|tayyar)\b', text):
        matches.append('draft_offer')
    if re.search(r'\bonboarding checklist\b', text) and re.search(r'\b(?:show|draft|prepare|create|banao|bana|banado|banaao|bnao|bna|dikhao|dikha|taiyar|tayyar)\b', text):
        matches.append('onboarding_checklist')
    if re.search(r'\bhiring (?:report|summary)\b', text) and re.search(r'\b(?:show|generate|create|give|dikhao|dikha|batao|bata|banao|bana|bnao|bna)\b', text):
        matches.append('generate_hiring_report')
    if re.search(r'\b(?:seven day|7 day|7 days|seven days|7 din|saat din)\b', text) and re.search(r'\b(?:review|check|monitor|dekho|dikhao|batao)\b', text) and re.search(r'\b(?:job|jobs|application|applications)\b', text):
        matches.append('review_application_counts')
    if len(matches) != 1:
        return None
    return AssistantIntentResult(intent=matches[0], confidence=1.0, reason='Explicit local read-only request.')


# --------------------------------------------------
# 6. JOB CREATION COMMAND DETECTION
# --------------------------------------------------

def is_job_creation_request(question: str) -> bool:
    """
    Recognize English and Hinglish job creation commands.
    """

    text = re.sub(
        r"[^a-z0-9]+",
        " ",
        question.casefold(),
    ).strip()

    words = set(text.split())

    # Do not override the model for negated or multi-action requests.
    if re.search(
        r"\b(?:not|never|dont|don t|nahi|nahin|nhi|mat|send|email|mail|post|publish|"
        r"order|buy|bhej|bhejo|bhejna|bhejdo|kharido|khareedo|and|aur|then|phir)\b", text
    ):
        return False

    negative_phrases = (
        "do not create",
        "don t create",
        "do not generate",
        "don t generate",
        "do not draft",
        "don t draft",
        "dont create",
        "dont generate",
        "mat banao",
        "mat banana",
        "mat create",
        "mat generate",
        "nahi banana",
    )

    if any(
        phrase in text
        for phrase in negative_phrases
    ):
        return False

    action_words = {
        "create",
        "generate",
        "draft",
        "prepare",
        "write",
        "make",
        "banao",
        "bana",
        "banaye",
        "banado",
        "likho",
        "likh",
        "taiyar",
        "tayyar",
    }

    has_action = bool(
        words.intersection(action_words)
    )

    has_job_target = (
        "jd" in words
        or "job" in words
        or "job description" in text
        or "job opening" in text
        or "job post" in text
    )

    return has_action and has_job_target


# --------------------------------------------------
# 7. CLASSIFY RECRUITER REQUEST
# --------------------------------------------------

async def classify_intent(
    question: str,
    conversation_history=None,
) -> AssistantIntentResult:
    """
    Understand the recruiter's request and return
    a structured intent.
    """

    if not isinstance(question, str) or not question.strip():

        raise ValueError(
            "Please enter a valid recruitment request."
        )

    question = question.strip()

    if len(question) > 2000:

        raise ValueError(
            "Request is too long. Maximum 2000 characters."
        )

    comparison_intent = _build_deterministic_comparison_intent(question)
    if comparison_intent is not None:
        return comparison_intent

    local_intent = _local_read_only_intent(question)
    if local_intent is not None:
        return local_intent

    model = create_intent_model()

    messages = [
        SystemMessage(
            content=INTENT_SYSTEM_PROMPT
        )
    ]

    messages.extend(
        prepare_history(conversation_history)
    )

    messages.append(
        HumanMessage(content=question)
    )

    result = await model.ainvoke(messages)

    result = validate_intent_result(result)

    normalized_question = " ".join(
        question.casefold().split()
    )

    # ------------------------------------------
    # 1. JOB CREATION
    # ------------------------------------------

    if is_job_creation_request(question):

        result = result.model_copy(
            update={
                "intent": "create_job",
                "needs_clarification": False,
                "clarification_question": None,
                "reason": (
                    "Job creation command detected from "
                    "English or Hinglish request."
                ),
            }
        )

    # ------------------------------------------
    # 2. JOB LISTING
    # ------------------------------------------

    elif result.intent == "list_jobs":

        active_phrases = (
            "active jobs",
            "current jobs",
            "current openings",
            "open jobs",
            "non-archived jobs",
        )

        all_job_phrases = (
            "all jobs",
            "all the jobs",
            "every job",
            "every hiring job",
            "all job openings",
            "all jobs including archived",
        )

        if any(
            phrase in normalized_question
            for phrase in active_phrases
        ):

            result = result.model_copy(
                update={
                    "include_archived": False
                }
            )

        elif any(
            phrase in normalized_question
            for phrase in all_job_phrases
        ):

            result = result.model_copy(
                update={
                    "include_archived": True
                }
            )

    return result
