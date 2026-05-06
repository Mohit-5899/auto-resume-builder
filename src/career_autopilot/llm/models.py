"""Pydantic models for LLM-generated bullet proposals."""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class _Base(BaseModel):
    model_config = ConfigDict(extra="allow", str_strip_whitespace=True)


class CandidateBullet(_Base):
    """One LLM-proposed bullet for the user to confirm or reject."""

    text: str
    project_canonical_url: str
    project_name: str

    verb: str
    tech: list[str] = Field(default_factory=list)
    metric: str | None = None
    evidence_ids: list[str] = Field(default_factory=list)
    confidence: Annotated[float, Field(ge=0.0, le=1.0)] = 0.5

    is_private_project: bool = False
    skip_reason: str | None = None  # set when LLM declined to produce bullets

    # Filled by verify.py — None means "not verified yet"
    fact_check_passed: bool | None = None
    fact_check_reason: str | None = None


class WeeklyProposals(_Base):
    """Output of the M4 generator. Consumed by M5 (Telegram digest)."""

    iso_week: str
    week_start: date
    week_end: date
    generated_at: datetime
    snapshot_path: str

    model_used: str
    total_projects_in_snapshot: int
    projects_with_bullets: int
    skipped_projects: list[str] = Field(default_factory=list)

    bullets: list[CandidateBullet] = Field(default_factory=list)
