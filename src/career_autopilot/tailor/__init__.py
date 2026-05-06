"""JD-tailoring pipeline — JD + profile → tailored PDF + ATS score."""

from career_autopilot.tailor.keywords import (
    extract_jd_keywords,
    score_against_resume,
)
from career_autopilot.tailor.models import KeywordScore, TailoredReport
from career_autopilot.tailor.orchestrator import run_tailor, slug_from_jd
from career_autopilot.tailor.tailor import tailor_profile

__all__ = [
    "KeywordScore",
    "TailoredReport",
    "extract_jd_keywords",
    "run_tailor",
    "score_against_resume",
    "slug_from_jd",
    "tailor_profile",
]
