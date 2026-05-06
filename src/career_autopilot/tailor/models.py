"""Data models for JD-tailored resume output."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


class _Base(BaseModel):
    model_config = ConfigDict(extra="allow", str_strip_whitespace=True)


class KeywordScore(_Base):
    """Keyword-overlap ATS-style score."""

    score: float = Field(ge=0.0, le=1.0)
    jd_keywords: list[str] = Field(default_factory=list)
    matched: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)

    @property
    def percent(self) -> int:
        return int(round(self.score * 100))


class TailoredReport(_Base):
    """Full output of `career-autopilot tailor`."""

    generated_at: datetime
    jd_path: str
    jd_slug: str
    model_used: str

    score: KeywordScore

    tailored_profile_path: Path
    tex_path: Path
    pdf_path: Path

    elapsed_seconds: float
