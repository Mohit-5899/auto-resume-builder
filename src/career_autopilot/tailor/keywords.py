"""JD keyword extraction + scoring against a rendered resume.

Two-step process:
  1. Use a cheap LLM to extract technical/role keywords from the JD.
  2. Tokenize the rendered resume text and compute |JD ∩ resume| / |JD|.
"""

from __future__ import annotations

import os
import re

from career_autopilot.llm.client import LLMError, call_json
from career_autopilot.tailor.models import KeywordScore

_KEYWORD_SYSTEM_PROMPT = """You extract job-description keywords for ATS matching.

Return ONLY JSON of this shape:
{"keywords": ["Python", "FastAPI", "RAG", ...]}

Rules:
- 8 to 25 keywords.
- Prefer specific, ATS-relevant tokens: technologies, frameworks, methodologies, \
domain terms (e.g., "Kubernetes", "GraphQL", "RAG", "LoRA", "MLOps").
- Skip generic filler: "team player", "fast-paced", "passionate".
- Use canonical capitalization: "Python" not "python", "PyTorch" not "pytorch".
- Single tokens or short phrases (max 3 words).
- Do NOT include benefits, salary, or location.
"""


def extract_jd_keywords(jd_text: str, *, model: str | None = None) -> list[str]:
    """Ask the LLM to pick out the keywords that ATS bots look for."""
    chosen = model or os.environ.get(
        "LITELLM_DIGEST_MODEL", "openrouter/deepseek/deepseek-chat"
    )

    try:
        resp = call_json(
            model=chosen,
            system=_KEYWORD_SYSTEM_PROMPT,
            user=f"JOB DESCRIPTION:\n\n{jd_text}\n\nReturn JSON only.",
            max_tokens=400,
        )
    except LLMError:
        return _fallback_keywords(jd_text)

    raw = resp.parsed.get("keywords") or []
    seen: dict[str, str] = {}
    for k in raw:
        if isinstance(k, str) and k.strip():
            key = k.strip().lower()
            if key not in seen:
                seen[key] = k.strip()
    return list(seen.values())


def _fallback_keywords(jd_text: str) -> list[str]:
    """If the LLM call fails, do a naive regex pass on capitalized tokens."""
    cap_re = re.compile(r"\b([A-Z][a-zA-Z0-9+.#-]{2,})\b")
    tokens = cap_re.findall(jd_text)
    seen: dict[str, str] = {}
    for t in tokens:
        if t.lower() not in seen and len(t) > 2:
            seen[t.lower()] = t
    return list(seen.values())[:25]


def score_against_resume(
    keywords: list[str],
    resume_text: str,
) -> KeywordScore:
    """Compute |JD_keywords ∩ resume_tokens| / |JD_keywords|.

    Uses a word-boundary regex per keyword so we don't match `Python` inside
    `Pythonista` but DO match `Python.` and `Python,` in body text.
    """
    text_lc = resume_text.lower()

    matched: list[str] = []
    missing: list[str] = []
    for kw in keywords:
        kw_lc = kw.lower().strip()
        # Build a word-boundary regex; escape special chars.
        pattern = rf"(?<![A-Za-z0-9]){re.escape(kw_lc)}(?![A-Za-z0-9])"
        if re.search(pattern, text_lc):
            matched.append(kw)
        else:
            missing.append(kw)

    score = len(matched) / len(keywords) if keywords else 0.0
    return KeywordScore(
        score=score,
        jd_keywords=keywords,
        matched=matched,
        missing=missing,
    )
