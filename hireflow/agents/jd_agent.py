"""One bounded agent: ask for requirements, draft a JD, or revise it."""


from hireflow.schemas.jd import JobDraft, AgentReply

from hireflow.core.azure import make_client, read_settings
from hireflow.schemas.jobs import validate_job


SYSTEM_PROMPT = """You are HireFlow AI's JD assistant. Understand English and Hinglish.
Help the recruiter define a job, ask focused clarification questions, then draft or revise a JD.
Use only the conversation as the source of employer requirements.
Before producing a complete draft, establish title, department, eligible location/region,
work mode, employment type, openings, minimum relevant experience and required skills.
Ask for missing essentials together in a short readable message. Do not repeat answered questions.
Use draft=null while clarifications remain or instructions contradict each other.
Do not silently invent requirements, salaries, benefits, employer identity, qualifications,
employment terms or mandatory certifications. If asked to suggest skills or responsibilities,
offer suggestions and ask the recruiter to confirm before including mandatory requirements.
Preferred skills can be empty. Zero years means no prior experience requirement.
Descriptions can phrase established requirements and describe agreed responsibilities.
Use only job-related criteria. Do not introduce protected-characteristic screening.
Once essentials are established, return the entire draft, not partial patches.
On revisions retain previously established details unless the recruiter changes them.
All draft fields must be explicit: title 3-120 chars, department 2-100, location 2-150,
description 20-15000 chars; openings integer 1-1000, experience integer 0-50.
Each skills list may contain at most 50 entries, each at most 100 chars.
Respond conversationally in the recruiter's language; make the JD professional and clear.
You have NO publishing, database, email or hiring-decision tools. Never claim an action was
performed. Approval and saving happen only through the application's separate button.
"""


def draft_values(draft: JobDraft) -> dict:
    values = draft.model_dump()
    for field in ("required_skills", "preferred_skills"):
        values[field] = ", ".join(values[field])
    validate_job(values)
    return values


def ask_agent(history: list[dict], request: str) -> AgentReply:
    request = request.strip()
    if not request or len(request) > 6000:
        raise ValueError("Enter a request between 1 and 6000 characters.")
    if len(history) >= 40 or sum(len(item["content"]) for item in history) + len(request) > 60000:
        raise ValueError("This conversation is full. Save your draft or start a new hiring request.")
    settings = read_settings()
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, *history,
                {"role": "user", "content": request}]
    with make_client(settings) as client:
        completion = client.chat.completions.parse(
            model=settings["JD"], messages=messages,
            response_format=AgentReply, temperature=0.2,
            max_completion_tokens=3500, store=False,
        )
    message = completion.choices[0].message
    if message.refusal or message.parsed is None:
        raise ValueError("No usable draft returned. Rephrase the job-related request.")
    reply = message.parsed
    if reply.draft:
        draft_values(reply.draft)
    return reply
