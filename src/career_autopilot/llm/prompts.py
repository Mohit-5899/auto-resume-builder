"""Prompt templates for bullet generation and fact-checking.

Anti-hallucination rules:
  1. Strong action verb whitelist — first token must match
  2. Tech token requirement — at least one capitalized tech term
  3. Evidence_ids requirement — every bullet must cite a real commit/PR
  4. No invented metrics — only quote numbers present in input
  5. Privacy: if `is_private` projects, paraphrase generically (no name)
"""

from __future__ import annotations

import json

from career_autopilot.scan.models import ProjectActivity

ACTION_VERBS: list[str] = [
    "Built",
    "Architected",
    "Designed",
    "Implemented",
    "Shipped",
    "Reduced",
    "Improved",
    "Optimized",
    "Migrated",
    "Refactored",
    "Integrated",
    "Automated",
    "Scaled",
    "Debugged",
    "Resolved",
    "Launched",
    "Deployed",
    "Created",
    "Engineered",
    "Developed",
]


SYSTEM_PROMPT = f"""You are a resume-bullet generator for a senior AI engineer.

Given one week of coding activity for a single project, produce 0-3 candidate \
resume bullets that the user will tap-confirm before they're added to a real \
resume.

HARD RULES (your output will be regex-validated and rejected if it fails):

1. Each bullet MUST start with one of these action verbs (case-sensitive):
   {", ".join(ACTION_VERBS)}.

2. Each bullet MUST include at least one specific technology, framework, or \
language (e.g., "Python", "FastAPI", "PostgreSQL", "Claude", "LangChain"). \
Capitalize tech tokens.

3. Each bullet MUST cite at least one evidence_id (commit SHA prefix or \
PR number) drawn from the input. NEVER invent SHAs.

4. NEVER invent metrics. Only quote a number if it appears verbatim in the \
input commit messages or PR titles. If no metric is available, set "metric": null.

5. Bullets must be 12-25 words. Concise, active voice, past tense.

6. If `is_private` is true: do NOT include the project name in the bullet. \
Describe the work generically using the tags/skills only.

7. If the week's activity is too thin (e.g., only 1 trivial commit, no PR), \
return {{"bullets": []}} with a `skip_reason`.

OUTPUT FORMAT — return ONLY valid JSON, no prose:

{{
  "bullets": [
    {{
      "text": "Built X using Y, reducing Z by N%.",
      "verb": "Built",
      "tech": ["Y", "Z"],
      "metric": "N%" or null,
      "evidence_ids": ["abc1234", "PR#42"],
      "confidence": 0.0-1.0
    }}
  ],
  "skip_reason": null or "string explaining why no bullets"
}}
"""


VERIFY_SYSTEM_PROMPT = """You are a fact-checker for resume bullets.

Given a bullet and the supporting evidence (commit messages, PR titles, README \
excerpts), decide whether the bullet is STRICTLY supported by the evidence.

- Reject bullets that invent metrics, scope, or impact not present in the evidence.
- Reject bullets where the technology mentioned is not present in the evidence.
- Accept bullets that paraphrase reasonably — exact wording is not required.

OUTPUT ONLY JSON:

{
  "passed": true or false,
  "reason": "one-sentence explanation"
}
"""


def build_user_prompt(project: ProjectActivity) -> str:
    """Per-project prompt with this week's activity in compact form."""
    commits_summary = "\n".join(
        f"  - {c.sha[:7] or '(github)'}: {c.message}"
        for c in project.commits[:50]
        if c.message
    ) or "  (no commit messages)"

    prs_summary = "\n".join(
        f"  - PR#{pr.number} ({pr.state}{', merged' if pr.merged else ''}): {pr.title}"
        for pr in project.pull_requests[:20]
    ) or "  (no PRs)"

    issues_summary = "\n".join(
        f"  - Issue#{i.number} ({i.state}): {i.title}"
        for i in project.issues[:20]
    ) or "  (no issues)"

    payload = {
        "project_name": project.name,
        "primary_language": project.primary_language,
        "tags": project.tags,
        "is_private": project.visibility.value == "private",
        "commit_count": len(project.commits),
        "pr_count": len(project.pull_requests),
        "issue_count": len(project.issues),
        "wakatime_seconds": project.wakatime_seconds,
    }

    return f"""Project metadata:
{json.dumps(payload, indent=2)}

Commits this week:
{commits_summary}

Pull requests:
{prs_summary}

Issues:
{issues_summary}

Generate candidate bullets per the rules in your system prompt.
"""


def build_verify_user_prompt(bullet_text: str, evidence: dict) -> str:
    return f"""BULLET:
{bullet_text}

EVIDENCE (commit messages, PR titles, README excerpts):
{json.dumps(evidence, indent=2)}

Is this bullet strictly supported? Return JSON only.
"""
