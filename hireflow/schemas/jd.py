from typing import Literal
from pydantic import BaseModel, ConfigDict

class JobDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str
    department: str
    location: str
    work_mode: Literal["On-site", "Hybrid", "Remote"]
    employment_type: Literal["Full-time", "Part-time", "Contract", "Internship"]
    openings: int
    experience: int
    required_skills: list[str]
    preferred_skills: list[str]
    description: str


class AgentReply(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str
    draft: JobDraft | None


