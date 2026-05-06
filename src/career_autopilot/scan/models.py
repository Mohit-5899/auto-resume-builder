"""Data models for weekly activity snapshots."""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class _Base(BaseModel):
    model_config = ConfigDict(extra="allow", str_strip_whitespace=True)


class Visibility(str, Enum):
    PUBLIC = "public"
    PRIVATE = "private"


class CommitRecord(_Base):
    sha: str
    message: str
    author_email: str | None = None
    author_name: str | None = None
    date: datetime
    files: list[str] = Field(default_factory=list)


class PullRequestRecord(_Base):
    number: int
    title: str
    state: str
    merged: bool = False
    created_at: datetime
    merged_at: datetime | None = None
    url: HttpUrl | None = None
    additions: int | None = None
    deletions: int | None = None


class IssueRecord(_Base):
    number: int
    title: str
    state: str
    created_at: datetime
    closed_at: datetime | None = None
    url: HttpUrl | None = None


class ReviewRecord(_Base):
    state: str
    submitted_at: datetime
    pr_number: int | None = None
    pr_title: str | None = None
    url: HttpUrl | None = None


class ProjectActivity(_Base):
    """Per-project activity for one week. Keyed by canonical URL."""

    canonical_url: str
    name: str
    github_url: HttpUrl | None = None
    local_path: str | None = None

    is_private: bool = False
    visibility: Visibility = Visibility.PUBLIC
    tags: list[str] = Field(default_factory=list)
    primary_language: str | None = None

    commits: list[CommitRecord] = Field(default_factory=list)
    pull_requests: list[PullRequestRecord] = Field(default_factory=list)
    issues: list[IssueRecord] = Field(default_factory=list)
    reviews: list[ReviewRecord] = Field(default_factory=list)

    wakatime_seconds: float | None = None
    readme_excerpt: str | None = None

    sources: list[str] = Field(default_factory=list)  # e.g. ["local", "github"]

    @property
    def total_activity(self) -> int:
        return (
            len(self.commits)
            + len(self.pull_requests)
            + len(self.issues)
            + len(self.reviews)
        )


class ExcludedProject(_Base):
    """Audit-trail entry for repos excluded from the snapshot."""

    canonical_url: str
    name: str
    reason: str
    source: str  # "local" | "github"


class WeeklyActivity(_Base):
    week_start: date
    week_end: date
    iso_week: str  # e.g. "2026-W18"
    scanned_at: datetime
    scanner_version: str
    github_user: str | None = None

    projects: list[ProjectActivity] = Field(default_factory=list)
    excluded: list[ExcludedProject] = Field(default_factory=list)

    totals: dict[str, int] = Field(default_factory=dict)


class PrivacyConfig(_Base):
    """Parsed `.career-autopilot.yaml` from a repo root."""

    include: bool = False  # opt-IN by default
    visibility: Visibility = Visibility.PUBLIC
    tags: list[str] = Field(default_factory=list)
    exclude_paths: list[str] = Field(default_factory=list)
    notes: str | None = None
    highlight_bullets: Annotated[int, Field(ge=0, le=10)] = 2
    redact: list[str] = Field(default_factory=list)
