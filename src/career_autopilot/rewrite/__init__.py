"""Holistic master-resume rewrite — refreshes every section from real activity."""

from career_autopilot.rewrite.aggregator import (
    gather_activity_corpus,
    summarize_corpus,
)
from career_autopilot.rewrite.diff import summarize_change
from career_autopilot.rewrite.rewriter import (
    RewriteResult,
    apply_rewrite,
    rewrite_profile,
)

__all__ = [
    "RewriteResult",
    "apply_rewrite",
    "gather_activity_corpus",
    "rewrite_profile",
    "summarize_change",
    "summarize_corpus",
]
