"""Typed boundaries between extraction, agents, retrieval and review."""
from typing import Literal
import re
from pydantic import BaseModel, ConfigDict


class Evidence(BaseModel):
    model_config = ConfigDict(extra='forbid')
    source_id: str
    quote: str


class Fact(BaseModel):
    model_config = ConfigDict(extra='forbid')
    category: Literal['skill', 'experience', 'education', 'project', 'certification']
    statement: str
    evidence: list[Evidence]


class ResumeProfile(BaseModel):
    model_config = ConfigDict(extra='forbid')
    facts: list[Fact]
    uncertainties: list[str]


class Assessment(BaseModel):
    model_config = ConfigDict(extra='forbid')
    criterion_id: str
    status: Literal['supported', 'partial', 'unverified', 'contradicted']
    explanation: str
    evidence: list[Evidence]


class MatchResult(BaseModel):
    model_config = ConfigDict(extra='forbid')
    assessments: list[Assessment]
    limitations: list[str]


class WorkflowError(ValueError):
    """An intentionally user-readable error (never raw provider content)."""


def check_evidence(evidence: list[Evidence], blocks: list[dict]):
    sources = {item['id']: item['text'] for item in blocks}
    for item in evidence:
        if not item.quote.strip() or item.source_id not in sources:
            raise WorkflowError('A citation has an empty quote or unknown source ID. Use an original source block ID.')
        source = sources[item.source_id]
        if item.quote in source:
            continue
        # Only whitespace may differ. Restore the exact original source span.
        # Some model outputs encode PDF non-breaking spaces as NUL. Treat it
        # as a separator only; a real whitespace span must still exist in source.
        pieces = re.split(r'\s+', item.quote.replace('\x00', ' ').strip())
        match = re.search(r'\s+'.join(re.escape(piece) for piece in pieces), source)
        if match is None:
            raise WorkflowError('An AI citation could not be verified against the resume. No new result was saved; retry or inspect the document.')
        item.quote = match.group(0)


def validate_profile(profile: ResumeProfile, blocks: list[dict]):
    if len(profile.facts) > 100:
        raise WorkflowError('The profile contains too many facts for this resume workflow.')
    for index, fact in enumerate(profile.facts):
        if not fact.statement.strip() or not fact.evidence:
            raise WorkflowError('The parser returned a fact without source evidence.')
        try:
            check_evidence(fact.evidence, blocks)
        except WorkflowError as error:
            raise WorkflowError(f'Resume parser fact {index + 1}: {error}') from None


def validate_match(result: MatchResult, criteria: list[dict], blocks: list[dict]):
    expected = {item['id'] for item in criteria}
    returned = [item.criterion_id for item in result.assessments]
    if len(returned) != len(expected) or set(returned) != expected:
        raise WorkflowError('The assessment did not cover each approved criterion exactly once.')
    for index, assessment in enumerate(result.assessments):
        if assessment.status != 'unverified' and not assessment.evidence:
            raise WorkflowError('A supported, partial or contradicted assessment needs evidence.')
        try:
            check_evidence(assessment.evidence, blocks)
        except WorkflowError as error:
            raise WorkflowError(f'Matching assessment {index + 1}: {error}') from None
