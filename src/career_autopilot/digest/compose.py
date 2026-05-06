"""Convert WeeklyProposals into a Telegram-friendly checklist payload."""

from __future__ import annotations

from dataclasses import dataclass

from career_autopilot.llm.models import CandidateBullet, WeeklyProposals


@dataclass(frozen=True)
class ChecklistItem:
    """One row in the Telegram checklist."""

    index: int
    bullet: CandidateBullet
    label: str  # short label for the keyboard button


def compose_checklist(proposals: WeeklyProposals, *, max_items: int = 20) -> list[ChecklistItem]:
    """Sort + truncate bullets into a checklist payload.

    Bullets that failed verify are dropped here. Bullets without a fact_check
    decision (e.g., verify was skipped) are kept.
    """
    eligible = [
        b
        for b in proposals.bullets
        if b.text and b.fact_check_passed is not False
    ]

    # Stable sort: highest confidence first
    eligible.sort(key=lambda b: b.confidence, reverse=True)

    items: list[ChecklistItem] = []
    for idx, b in enumerate(eligible[:max_items]):
        # Telegram inline button text caps at ~64 chars; keep concise.
        text = b.text if len(b.text) <= 64 else b.text[:61] + "…"
        label = f"{b.project_name.split('/')[-1][:18]} — {text}"
        items.append(ChecklistItem(index=idx, bullet=b, label=label))

    return items


def header_message(proposals: WeeklyProposals, items: list[ChecklistItem]) -> str:
    """The first line above the keyboard."""
    if not items:
        return (
            f"📭 *{proposals.iso_week}* — no candidate bullets this week.\n"
            f"({proposals.total_projects_in_snapshot} projects scanned, "
            f"{len(proposals.skipped_projects)} skipped by the LLM)"
        )

    return (
        f"📋 *{proposals.iso_week}* — {len(items)} candidate bullets\n"
        f"Tap the ones to add to your resume, then *Save selected*.\n"
        f"Verified: {sum(1 for i in items if i.bullet.fact_check_passed is True)}/"
        f"{len(items)}"
    )
