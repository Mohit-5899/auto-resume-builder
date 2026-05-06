"""Orchestrate: read JD → tailor → render → score → save report."""

from __future__ import annotations

import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from career_autopilot.data import load_profile, save_profile
from career_autopilot.data.schema import Profile
from career_autopilot.data.strip import to_jsonresume
from career_autopilot.render import compile_tex, render_resume
from career_autopilot.tailor.keywords import (
    extract_jd_keywords,
    score_against_resume,
)
from career_autopilot.tailor.models import TailoredReport
from career_autopilot.tailor.tailor import tailor_profile

TAILORED_DIR = Path.home() / ".career-autopilot" / "tailored"

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def slug_from_jd(jd_text: str, jd_path: Path) -> str:
    """Make a directory-safe slug for the output folder."""
    # Try to find a "title" or "role" in the JD (first non-empty line)
    first_line = next(
        (ln.strip() for ln in jd_text.splitlines() if ln.strip()),
        jd_path.stem,
    )[:80]
    slug = _SLUG_RE.sub("-", first_line.lower()).strip("-") or "job"
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return f"{timestamp}-{slug[:50]}"


def run_tailor(
    jd_path: Path,
    profile_path: Path,
    *,
    out_root: Path | None = None,
    tailor_model: str | None = None,
    keyword_model: str | None = None,
) -> TailoredReport:
    """End-to-end JD-tailoring pipeline."""
    started = time.monotonic()
    base_dir = out_root or TAILORED_DIR

    jd_text = jd_path.read_text(encoding="utf-8").strip()
    if not jd_text:
        raise ValueError(f"JD file is empty: {jd_path}")

    profile = load_profile(profile_path)

    # 1. Strip x_autopilot metadata that doesn't help the LLM and bloats prompt
    source_dict = profile.model_dump(mode="json", by_alias=True, exclude_none=True)

    # 2. LLM tailoring
    tailored_dict = tailor_profile(source_dict, jd_text, model=tailor_model)

    # 3. Validate the tailored output as a Profile (catches malformed LLM output)
    tailored_profile = Profile.model_validate(tailored_dict)

    # 4. Strip + render LaTeX + compile PDF
    stripped = to_jsonresume(tailored_profile)
    tex = render_resume(stripped)
    result = compile_tex(tex, use_cache=True)

    # 5. Keyword extraction + ATS-style scoring
    jd_keywords = extract_jd_keywords(jd_text, model=keyword_model)
    score = score_against_resume(jd_keywords, tex)  # score against rendered .tex text

    # 6. Persist outputs
    slug = slug_from_jd(jd_text, jd_path)
    out_dir = base_dir / slug
    out_dir.mkdir(parents=True, exist_ok=True)

    profile_out = out_dir / "tailored.profile.json"
    save_profile(tailored_profile, profile_out)

    tex_out = out_dir / "resume.tex"
    tex_out.write_text(tex, encoding="utf-8")

    pdf_out = out_dir / "resume.pdf"
    pdf_out.write_bytes(result.pdf_bytes)

    elapsed = time.monotonic() - started

    report = TailoredReport(
        generated_at=datetime.now(timezone.utc),
        jd_path=str(jd_path),
        jd_slug=slug,
        model_used=tailor_model
        or __import__("os").environ.get(
            "LITELLM_TAILOR_MODEL", "openrouter/anthropic/claude-3.5-sonnet"
        ),
        score=score,
        tailored_profile_path=profile_out,
        tex_path=tex_out,
        pdf_path=pdf_out,
        elapsed_seconds=elapsed,
    )

    (out_dir / "report.json").write_text(
        json.dumps(report.model_dump(mode="json"), indent=2, ensure_ascii=False)
        + "\n"
    )

    return report
