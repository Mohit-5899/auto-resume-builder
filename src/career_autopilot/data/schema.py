"""Pydantic v2 models for the career-autopilot profile.

Layered on top of the JSON Resume schema with `x_autopilot` namespace extensions.
Models are strict-by-default but tolerate unknown fields (forward-compat with
upstream JSON Resume schema additions).
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl


class _Base(BaseModel):
    """Common config for all models."""

    model_config = ConfigDict(
        extra="allow",
        str_strip_whitespace=True,
        validate_assignment=True,
    )


class Provenance(str, Enum):
    MANUAL = "manual"
    GIT_LOG = "git_log"
    WAKATIME = "wakatime"
    GITHUB_API = "github_api"
    LINKEDIN_IMPORT = "linkedin_import"
    LLM_GENERATED = "llm_generated"


class Privacy(str, Enum):
    PUBLIC = "public"
    RESUME_ONLY = "resume-only"
    PRIVATE = "private"


class EvidenceKind(str, Enum):
    COMMIT = "commit"
    PR = "pr"
    README = "readme"
    ISSUE = "issue"
    WAKATIME_SUMMARY = "wakatime_summary"
    RELEASE = "release"
    DOC = "doc"


class EvidenceRef(_Base):
    id: str
    kind: EvidenceKind
    url: HttpUrl | None = None
    sha: str | None = None
    captured_at: datetime | None = None


class BulletMeta(_Base):
    """Positionally indexed metadata for a highlights[] bullet."""

    evidence_ids: list[EvidenceRef] = Field(default_factory=list)
    source: Provenance | None = None
    confidence: Annotated[float, Field(ge=0.0, le=1.0)] | None = None
    last_verified_at: datetime | None = None
    tags: list[str] = Field(default_factory=list)
    metric: str | None = None


class ItemAutopilot(_Base):
    privacy: Privacy = Privacy.RESUME_ONLY
    source: Provenance = Provenance.MANUAL
    last_verified_at: datetime | None = None
    evidence_ids: list[EvidenceRef] = Field(default_factory=list)
    highlights_meta: list[BulletMeta] = Field(default_factory=list)
    internal_notes: str | None = None


class MetaAutopilot(_Base):
    profile_id: str | None = None
    schema_version: str = "0.1"
    generated_at: datetime | None = None
    github_user: str | None = None
    git_author_emails: list[str] = Field(default_factory=list)


class Location(_Base):
    address: str | None = None
    postal_code: str | None = Field(default=None, alias="postalCode")
    city: str | None = None
    country_code: str | None = Field(default=None, alias="countryCode")
    region: str | None = None


class SocialProfile(_Base):
    network: str
    username: str | None = None
    url: HttpUrl | None = None


class Basics(_Base):
    name: str
    label: str | None = None
    image: HttpUrl | None = None
    email: EmailStr | None = None
    phone: str | None = None
    url: HttpUrl | None = None
    summary: str | None = None
    location: Location | None = None
    profiles: list[SocialProfile] = Field(default_factory=list)


class Work(_Base):
    name: str
    position: str | None = None
    location: str | None = None
    description: str | None = None
    url: HttpUrl | None = None
    start_date: str | None = Field(default=None, alias="startDate")
    end_date: str | None = Field(default=None, alias="endDate")
    summary: str | None = None
    highlights: list[str] = Field(default_factory=list)
    x_autopilot: ItemAutopilot = Field(default_factory=ItemAutopilot)


class Education(_Base):
    institution: str
    url: HttpUrl | None = None
    area: str | None = None
    study_type: str | None = Field(default=None, alias="studyType")
    start_date: str | None = Field(default=None, alias="startDate")
    end_date: str | None = Field(default=None, alias="endDate")
    score: str | None = None
    courses: list[str] = Field(default_factory=list)


class Skill(_Base):
    name: str
    level: str | None = None
    keywords: list[str] = Field(default_factory=list)


class Project(_Base):
    name: str
    description: str | None = None
    highlights: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    start_date: str | None = Field(default=None, alias="startDate")
    end_date: str | None = Field(default=None, alias="endDate")
    url: HttpUrl | None = None
    roles: list[str] = Field(default_factory=list)
    entity: str | None = None
    type: str | None = None
    x_autopilot: ItemAutopilot = Field(default_factory=ItemAutopilot)


class Award(_Base):
    title: str
    date: str | None = None
    awarder: str | None = None
    summary: str | None = None


class Certificate(_Base):
    name: str
    date: str | None = None
    issuer: str | None = None
    url: HttpUrl | None = None


class Meta(_Base):
    canonical: HttpUrl | None = None
    version: str | None = None
    last_modified: str | None = Field(default=None, alias="lastModified")
    x_autopilot: MetaAutopilot = Field(default_factory=MetaAutopilot)


class Profile(_Base):
    """Top-level profile — JSON Resume root + our extensions."""

    model_config = ConfigDict(
        extra="allow",
        populate_by_name=True,
        str_strip_whitespace=True,
    )

    schema_url: str | None = Field(
        default="https://raw.githubusercontent.com/jsonresume/resume-schema/master/schema.json",
        alias="$schema",
    )
    basics: Basics
    work: list[Work] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    skills: list[Skill] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    awards: list[Award] = Field(default_factory=list)
    certificates: list[Certificate] = Field(default_factory=list)
    meta: Meta = Field(default_factory=Meta)
