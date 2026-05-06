"""Holistic resume rewrite — analyzes your activity and refreshes
basics.summary, skills, work[].highlights, and projects[] to fit one page.

Hard constraint: never invent. Anything in the rewritten profile must trace
back to the source profile or to evidence in the activity corpus.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from career_autopilot.data import load_profile, save_profile, to_jsonresume
from career_autopilot.data.schema import Profile
from career_autopilot.llm.client import LLMError, call_json
from career_autopilot.llm.prompts import ACTION_VERBS
from career_autopilot.render import compile_tex, render_resume
from career_autopilot.rewrite.aggregator import (
    gather_activity_corpus,
    gather_full_corpus,
    serialize_for_prompt,
    summarize_corpus,
)

REWRITE_SYSTEM_PROMPT = f"""You are rewriting a senior AI engineer's master resume.

You will receive:
  1. The CURRENT master profile in JSON Resume format with x_autopilot extensions.
  2. An ACTIVITY CORPUS — weekly snapshots and README excerpts from opted-in repos.

Your job is to produce a REWRITTEN profile (same JSON Resume shape) that:
  - Refreshes basics.summary to reflect current focus areas inferred from activity
  - Re-orders and updates skills[] groups (frequently-used tech surfaces first; add tech that appears in evidence)
  - For each work[] entry, refreshes highlights[] using activity evidence
  - Updates projects[] to feature the 3 most impactful recent projects
  - Keeps education[], certificates[], awards[] mostly intact (unless evidence supports a clear new entry)

ABSOLUTE RULES:
  1. NEVER invent employers, dates, projects, or metrics not present in source profile or activity corpus.
  2. Every work[].highlights[] item MUST start with one of these action verbs: \
{", ".join(ACTION_VERBS)}.
  3. Every bullet MUST contain at least one specific tech/framework token.
  4. Bullets are 12-25 words. Concise, active voice, past tense.
  5. basics.summary: 2-3 sentences, max 55 words.
  6. skills[]: at most 5 groups, at most 8 keywords each.
  7. projects[]: at most 3 entries, each with description (1 sentence) and 1-2 highlights.
  8. work[]: at most 4 highlights per role.
  9. PRESERVE x_autopilot fields exactly as-is on every item you keep.

WORD-COUNT BUDGET (one-page constraint):
  Total visible content (excluding x_autopilot, $schema, meta) MUST be \
under 550 words. Aim for 480-520. Drop the least-impactful bullets if you go over.

OUTPUT: a single JSON object — the rewritten profile JSON Resume. NO prose, NO markdown fences.
"""


@dataclass(frozen=True)
class RewriteResult:
    rewritten: Profile
    pdf_bytes: bytes
    page_count: int
    iterations: int
    word_count: int


def _word_count(profile_dict: dict) -> int:
    """Count visible words across user-facing text fields."""
    text_keys = (
        "summary", "name", "label", "description", "title", "highlights",
        "keywords", "position", "area", "studyType", "issuer",
    )

    def _walk(node, out: list[str]) -> None:
        if isinstance(node, dict):
            for k, v in node.items():
                if k in {"x_autopilot", "$schema", "meta", "url", "image", "phone", "email"}:
                    continue
                if isinstance(v, str) and k in text_keys:
                    out.append(v)
                elif isinstance(v, (dict, list)):
                    _walk(v, out)
        elif isinstance(node, list):
            for item in node:
                if isinstance(item, str):
                    out.append(item)
                elif isinstance(item, (dict, list)):
                    _walk(item, out)

    bag: list[str] = []
    _walk(profile_dict, bag)
    return sum(len(s.split()) for s in bag)


def _count_pdf_pages(pdf_bytes: bytes) -> int:
    try:
        from pypdf import PdfReader

        return len(PdfReader(BytesIO(pdf_bytes)).pages)
    except Exception:
        # Fallback: count occurrences of /Type /Page in raw PDF bytes — rough but OK
        return max(1, pdf_bytes.count(b"/Type /Page") - pdf_bytes.count(b"/Type /Pages"))


def rewrite_profile(
    profile_path: Path,
    *,
    coding_root: Path | None = None,
    model: str | None = None,
    max_iterations: int = 3,
    deep_github: bool = False,
    github_login: str | None = None,
    top_n_repos: int = 30,
) -> RewriteResult:
    """Run the holistic rewrite pipeline.

    Iterates up to `max_iterations` times asking the LLM to trim if the rendered
    PDF exceeds one page or the word budget.

    With `deep_github=True`, additionally pulls the user's full GitHub repo
    corpus (top N by recency × stars × description) and includes their
    READMEs in the rewrite prompt.
    """
    chosen = model or os.environ.get(
        "LITELLM_TAILOR_MODEL", "openrouter/anthropic/claude-sonnet-4.6"
    )

    profile = load_profile(profile_path)
    source_dict = profile.model_dump(mode="json", by_alias=True, exclude_none=True)

    if deep_github:
        login = github_login or os.environ.get("GITHUB_USER") or "Mohit-5899"
        corpus = gather_full_corpus(
            coding_root=coding_root,
            github_login=login,
            deep_github=True,
            top_n_repos=top_n_repos,
        )
    else:
        corpus = gather_activity_corpus(coding_root=coding_root)

    user_prompt = (
        f"CURRENT MASTER PROFILE:\n\n"
        f"{json.dumps(source_dict, ensure_ascii=False)}\n\n---\n\n"
        f"ACTIVITY CORPUS ({summarize_corpus(corpus)}):\n\n"
        f"{serialize_for_prompt(corpus)}\n\n"
        f"Return the rewritten profile JSON only."
    )

    last: Profile | None = None
    last_pdf: bytes = b""
    pages: int = 0
    words: int = 0

    for attempt in range(max_iterations):
        try:
            resp = call_json(
                model=chosen,
                system=REWRITE_SYSTEM_PROMPT,
                user=user_prompt,
                temperature=0.2,
                max_tokens=6000,
                timeout=180.0,
            )
        except LLMError as e:
            raise LLMError(f"rewrite call failed: {e}") from e

        if "basics" not in resp.parsed:
            raise LLMError("rewritten output missing 'basics' field")

        last = Profile.model_validate(resp.parsed)

        # Render to PDF and count pages + words
        stripped = to_jsonresume(last)
        tex = render_resume(stripped)
        result = compile_tex(tex, use_cache=False)
        last_pdf = result.pdf_bytes
        pages = _count_pdf_pages(last_pdf)
        words = _word_count(stripped)

        if pages <= 1 and words <= 550:
            return RewriteResult(
                rewritten=last,
                pdf_bytes=last_pdf,
                page_count=pages,
                iterations=attempt + 1,
                word_count=words,
            )

        # Ask the LLM to trim more aggressively
        user_prompt = (
            f"Your previous draft rendered to {pages} pages with {words} visible "
            f"words — too long for the one-page constraint (target 480-520, max 550 words).\n\n"
            f"Trim the lowest-impact bullets first. Drop entire highlights or projects "
            f"if needed. Re-emit the entire rewritten profile JSON.\n\n"
            f"PREVIOUS DRAFT:\n\n{json.dumps(resp.parsed, ensure_ascii=False)}"
        )

    if last is None:
        raise LLMError("rewrite produced no output")

    return RewriteResult(
        rewritten=last,
        pdf_bytes=last_pdf,
        page_count=pages,
        iterations=max_iterations,
        word_count=words,
    )


def apply_rewrite(
    profile_path: Path,
    rewritten: Profile,
    pdf_bytes: bytes,
    *,
    pdf_path: Path = Path("outputs/resume.pdf"),
    backup: bool = True,
) -> Path:
    """Persist the rewritten profile + new PDF. Backs up the previous profile by default."""
    if backup and profile_path.exists():
        backup_path = profile_path.with_suffix(".prev.json")
        backup_path.write_text(profile_path.read_text(encoding="utf-8"), encoding="utf-8")
    save_profile(rewritten, profile_path)

    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    pdf_path.write_bytes(pdf_bytes)
    return pdf_path
