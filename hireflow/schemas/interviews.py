"""Interview preparation output, with traceable source references."""
from pydantic import BaseModel, ConfigDict, Field


class InterviewQuestion(BaseModel):
    model_config = ConfigDict(extra='forbid')
    criterion_id: str
    question: str
    evidence_ids: list[str]
    listen_for: list[str]
    minutes: int = Field(ge=1, le=20)


class InterviewPlan(BaseModel):
    model_config = ConfigDict(extra='forbid')
    questions: list[InterviewQuestion] = Field(min_length=3, max_length=10)
    interviewer_notes: list[str]
