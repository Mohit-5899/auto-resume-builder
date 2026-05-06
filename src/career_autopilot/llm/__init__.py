"""LLM bullet generation + anti-hallucination verifier."""

from career_autopilot.llm.client import LLMError, LLMResponse, call_json
from career_autopilot.llm.generate import (
    generate_bullets_for_project,
    generate_proposals,
    save_proposals,
)
from career_autopilot.llm.models import CandidateBullet, WeeklyProposals
from career_autopilot.llm.verify import verify_bullet, verify_proposals

__all__ = [
    "CandidateBullet",
    "LLMError",
    "LLMResponse",
    "WeeklyProposals",
    "call_json",
    "generate_bullets_for_project",
    "generate_proposals",
    "save_proposals",
    "verify_bullet",
    "verify_proposals",
]
