"""LLM-driven profile tailoring against a job description.

Strategy:
  1. The full source profile.json is the *evidence pool* — the LLM can re-order,
     re-phrase, and select FROM IT but cannot invent new facts.
  2. The smart model (Claude Sonnet by default via OpenRouter) reads the JD plus
     the profile and returns a tailored profile dict (same JSON Resume shape).
  3. The tailored profile is then rendered and scored exactly like a normal
     `career-autopilot build`.

We don't run the prompt-cache headers explicitly; LiteLLM + OpenRouter support
Anthropic-style `cache_control` if we add it later. For v1 we just send the
whole profile.json each call — JDs are infrequent enough that cost is fine.
"""

from __future__ import annotations

import json
import os

from career_autopilot.llm.client import LLMError, call_json
from career_autopilot.llm.prompts import ACTION_VERBS

TAILOR_SYSTEM_PROMPT = f"""You are a senior resume tailor.

You will be given:
  * A job description (JD).
  * A candidate profile in JSON Resume format with x_autopilot extensions.

Return a TAILORED profile in the same JSON Resume shape, optimized for the JD.

HARD RULES:
1. NEVER invent facts. Every bullet, project, and skill in your output MUST be \
derived from the source profile. You may re-phrase, summarize, and re-order, \
but not add new employers, projects, or accomplishments.
2. NEVER invent metrics. Do not change "+20% revenue" to "+30% revenue" or \
similar.
3. Bullets must start with one of these action verbs: \
{", ".join(ACTION_VERBS)}.
4. Re-order skills[] groups so JD-aligned skills appear first.
5. Re-order work[].highlights so the JD-relevant bullets surface first.
6. Filter projects[] to the 3-5 most JD-relevant. Keep their original text.
7. Rewrite basics.summary in 2-3 sentences to lead with what matters most for \
this JD.
8. Drop any work[] item whose `x_autopilot.privacy` is "private".
9. Preserve `x_autopilot` fields exactly as-is on every item you keep — do NOT \
modify evidence_ids, sources, or metric tags.

OUTPUT: a single JSON object that is the tailored profile.json. NO prose, NO \
markdown fences, just the JSON.
"""


def tailor_profile(profile_dict: dict, jd_text: str, *, model: str | None = None) -> dict:
    """Send (profile, JD) to the LLM and return the tailored profile dict."""
    chosen = model or os.environ.get(
        "LITELLM_TAILOR_MODEL", "openrouter/anthropic/claude-3.5-sonnet"
    )

    user = (
        f"JOB DESCRIPTION:\n\n{jd_text}\n\n---\n\n"
        f"SOURCE PROFILE:\n\n{json.dumps(profile_dict, ensure_ascii=False)}\n\n"
        f"Return the tailored profile JSON only."
    )

    try:
        resp = call_json(
            model=chosen,
            system=TAILOR_SYSTEM_PROMPT,
            user=user,
            temperature=0.2,
            max_tokens=4000,
            timeout=120.0,
        )
    except LLMError as e:
        raise LLMError(f"tailoring failed: {e}") from e

    if "basics" not in resp.parsed:
        raise LLMError(
            "tailored output missing 'basics' field — likely LLM returned the "
            "wrong shape"
        )
    return resp.parsed
