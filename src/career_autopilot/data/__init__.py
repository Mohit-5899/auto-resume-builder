"""Data layer — JSON Resume + x_autopilot models, loader, validator, strip."""

from career_autopilot.data.schema import (
    Basics,
    BulletMeta,
    Education,
    EvidenceRef,
    ItemAutopilot,
    Location,
    Profile,
    Project,
    Skill,
    SocialProfile,
    Work,
)
from career_autopilot.data.loader import load_profile, save_profile, validate_profile
from career_autopilot.data.strip import to_jsonresume

__all__ = [
    "Basics",
    "BulletMeta",
    "Education",
    "EvidenceRef",
    "ItemAutopilot",
    "Location",
    "Profile",
    "Project",
    "Skill",
    "SocialProfile",
    "Work",
    "load_profile",
    "save_profile",
    "validate_profile",
    "to_jsonresume",
]
