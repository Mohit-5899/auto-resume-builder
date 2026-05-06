"""Orchestrator: snapshot → per-project LLM call → WeeklyProposals."""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from pathlib import Path

from career_autopilot.llm.client import LLMError, call_json
from career_autopilot.llm.models import CandidateBullet, WeeklyProposals
from career_autopilot.llm.prompts import (
    ACTION_VERBS,
    SYSTEM_PROMPT,
    build_user_prompt,
)
from career_autopilot.scan.models import ProjectActivity, WeeklyActivity

PROPOSALS_DIR = Path.home() / ".career-autopilot" / "proposals"

# Regex gate for the "starts with action verb" rule.
_VERB_RE = re.compile(rf"^({'|'.join(ACTION_VERBS)})\b")
# Word-count regex for length gate.
_WORD_RE = re.compile(r"\b\w+\b")


def generate_bullets_for_project(
    project: ProjectActivity,
    *,
    model: str,
) -> list[CandidateBullet]:
    """Single-project LLM call. Returns 0-3 candidate bullets, all gate-passed."""
    if project.total_activity == 0:
        return []

    user_prompt = build_user_prompt(project)

    try:
        resp = call_json(model=model, system=SYSTEM_PROMPT, user=user_prompt)
    except LLMError:
        return []

    raw_bullets = resp.parsed.get("bullets") or []
    skip_reason = resp.parsed.get("skip_reason")

    bullets: list[CandidateBullet] = []
    for item in raw_bullets:
        text = (item.get("text") or "").strip()
        if not text:
            continue
        if not _passes_gates(text, item.get("evidence_ids") or []):
            continue

        bullets.append(
            CandidateBullet(
                text=text,
                project_canonical_url=project.canonical_url,
                project_name=project.name,
                verb=(item.get("verb") or text.split(" ", 1)[0]).strip(),
                tech=list(item.get("tech") or []),
                metric=item.get("metric"),
                evidence_ids=list(item.get("evidence_ids") or []),
                confidence=float(item.get("confidence") or 0.5),
                is_private_project=(project.visibility.value == "private"),
            )
        )

    if not bullets and skip_reason:
        bullets.append(
            CandidateBullet(
                text="",
                project_canonical_url=project.canonical_url,
                project_name=project.name,
                verb="",
                evidence_ids=[],
                skip_reason=skip_reason,
            )
        )

    return bullets


def _passes_gates(text: str, evidence_ids: list[str]) -> bool:
    """Action-verb + length + evidence gates. No regex for tech (subjective)."""
    if not _VERB_RE.match(text):
        return False
    word_count = len(_WORD_RE.findall(text))
    if word_count < 6 or word_count > 35:
        return False
    if not evidence_ids:
        return False
    return True


def generate_proposals(
    snapshot: WeeklyActivity,
    *,
    snapshot_path: Path,
    model: str | None = None,
) -> WeeklyProposals:
    """Run the LLM over every project in the snapshot."""
    chosen_model = model or os.environ.get(
        "LITELLM_DIGEST_MODEL", "openrouter/deepseek/deepseek-chat"
    )

    all_bullets: list[CandidateBullet] = []
    skipped: list[str] = []

    for project in snapshot.projects:
        proj_bullets = generate_bullets_for_project(project, model=chosen_model)

        # Separate real bullets from skip-reason placeholders
        real = [b for b in proj_bullets if b.text]
        skip_only = [b for b in proj_bullets if not b.text and b.skip_reason]

        if real:
            all_bullets.extend(real)
        if skip_only and not real:
            skipped.append(f"{project.name}: {skip_only[0].skip_reason}")

    return WeeklyProposals(
        iso_week=snapshot.iso_week,
        week_start=snapshot.week_start,
        week_end=snapshot.week_end,
        generated_at=datetime.now(timezone.utc),
        snapshot_path=str(snapshot_path),
        model_used=chosen_model,
        total_projects_in_snapshot=len(snapshot.projects),
        projects_with_bullets=len(
            {b.project_canonical_url for b in all_bullets}
        ),
        skipped_projects=skipped,
        bullets=all_bullets,
    )


def save_proposals(
    proposals: WeeklyProposals,
    *,
    out_dir: Path | None = None,
) -> Path:
    base = out_dir or PROPOSALS_DIR
    base.mkdir(parents=True, exist_ok=True)
    path = base / f"{proposals.iso_week}.json"

    data = proposals.model_dump(mode="json", exclude_none=False)
    import json
    import os
    import tempfile

    encoded = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    fd, tmp = tempfile.mkstemp(prefix=".prop.", suffix=".json.tmp", dir=base)
    try:
        with os.fdopen(fd, "w") as f:
            f.write(encoded)
        os.replace(tmp, path)
    except Exception:
        Path(tmp).unlink(missing_ok=True)
        raise
    return path
