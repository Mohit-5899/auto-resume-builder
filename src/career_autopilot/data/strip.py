"""Strip x_autopilot extensions and apply privacy filters before rendering.

Render-time middleware. Always run this before handing data to the LaTeX renderer
or any external theme. Never trust the renderer to filter.
"""

from __future__ import annotations

from typing import Any

from career_autopilot.data.schema import Privacy, Profile

_DEFAULT_VISIBLE: frozenset[Privacy] = frozenset({Privacy.PUBLIC, Privacy.RESUME_ONLY})


def _drop_autopilot(d: Any) -> Any:
    """Recursively remove every `x_autopilot` key in nested dicts/lists."""
    if isinstance(d, dict):
        return {k: _drop_autopilot(v) for k, v in d.items() if k != "x_autopilot"}
    if isinstance(d, list):
        return [_drop_autopilot(x) for x in d]
    return d


def to_jsonresume(
    profile: Profile,
    *,
    allow: frozenset[Privacy] = _DEFAULT_VISIBLE,
) -> dict:
    """Convert a Profile to a vanilla JSON Resume dict suitable for any theme.

    Filters out `work[]` and `projects[]` items whose privacy is NOT in `allow`,
    then strips every `x_autopilot` namespace so the output is byte-clean
    JSON Resume.

    Args:
        profile: the source Profile (Pydantic model)
        allow: set of Privacy values that should be retained. Default keeps
            public + resume-only; pass `{Privacy.PUBLIC}` to make it
            portfolio-safe.
    """
    raw = profile.model_dump(mode="json", by_alias=True, exclude_none=True)

    raw["work"] = [
        w for w in raw.get("work", []) if Privacy(_get_privacy(w)) in allow
    ]
    raw["projects"] = [
        p for p in raw.get("projects", []) if Privacy(_get_privacy(p)) in allow
    ]

    return _drop_autopilot(raw)


def _get_privacy(item: dict) -> str:
    """Extract privacy from x_autopilot.privacy with a sensible default."""
    autopilot = item.get("x_autopilot") or {}
    return autopilot.get("privacy", Privacy.RESUME_ONLY.value)
