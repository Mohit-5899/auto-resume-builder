"""Two-pass anti-hallucination verifier.

For each candidate bullet, run a SEPARATE LLM call asking: 'is this strictly
supported by the evidence?'. Drop bullets with `passed: false`.
"""

from __future__ import annotations

import os

from career_autopilot.llm.client import LLMError, call_json
from career_autopilot.llm.models import CandidateBullet
from career_autopilot.llm.prompts import VERIFY_SYSTEM_PROMPT, build_verify_user_prompt
from career_autopilot.scan.models import ProjectActivity


def verify_bullet(
    bullet: CandidateBullet,
    project: ProjectActivity,
    *,
    model: str | None = None,
) -> CandidateBullet:
    """Mutate-by-copy: returns a new CandidateBullet with fact_check fields filled."""
    if not bullet.text:
        return bullet

    chosen_model = model or os.environ.get(
        "LITELLM_VERIFY_MODEL", "openrouter/deepseek/deepseek-chat"
    )

    evidence = {
        "commit_messages": [c.message for c in project.commits if c.message][:30],
        "pr_titles": [pr.title for pr in project.pull_requests][:15],
        "issue_titles": [i.title for i in project.issues][:15],
        "tags": project.tags,
        "primary_language": project.primary_language,
        "readme_excerpt": project.readme_excerpt,
    }

    try:
        resp = call_json(
            model=chosen_model,
            system=VERIFY_SYSTEM_PROMPT,
            user=build_verify_user_prompt(bullet.text, evidence),
            max_tokens=200,
        )
    except LLMError as e:
        return bullet.model_copy(
            update={"fact_check_passed": None, "fact_check_reason": f"verify error: {e}"}
        )

    passed = bool(resp.parsed.get("passed", False))
    reason = resp.parsed.get("reason") or ""
    return bullet.model_copy(
        update={"fact_check_passed": passed, "fact_check_reason": reason}
    )


def verify_proposals(
    bullets: list[CandidateBullet],
    project_lookup: dict[str, ProjectActivity],
    *,
    model: str | None = None,
) -> list[CandidateBullet]:
    """Verify each bullet against its project's evidence."""
    out: list[CandidateBullet] = []
    for b in bullets:
        proj = project_lookup.get(b.project_canonical_url)
        if proj is None:
            out.append(b.model_copy(update={"fact_check_passed": None}))
            continue
        out.append(verify_bullet(b, proj, model=model))
    return out
