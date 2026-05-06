"""Jinja2 → LaTeX renderer.

Uses LaTeX-friendly Jinja2 delimiters (`\\VAR{}`, `\\BLOCK{}`, `\\#{}`) so the
template file is still visually a `.tex` file and most LaTeX editors don't
choke on it.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import jinja2

from career_autopilot.render.escape import escape_tree

PROJECT_ROOT = Path(__file__).resolve().parents[3]
TEMPLATE_DIR = PROJECT_ROOT / "templates"


def _build_env() -> jinja2.Environment:
    env = jinja2.Environment(
        block_start_string=r"\BLOCK{",
        block_end_string="}",
        variable_start_string=r"\VAR{",
        variable_end_string="}",
        comment_start_string=r"\#{",
        comment_end_string="}",
        # NOTE: no `line_statement_prefix`/`line_comment_prefix` — they collide
        # with LaTeX `%---...` dividers and `%# ...` author comments.
        trim_blocks=True,
        lstrip_blocks=True,
        autoescape=False,
        loader=jinja2.FileSystemLoader(str(TEMPLATE_DIR)),
        # Jinja2 default Undefined: missing attrs are falsy in conditionals,
        # so optional JSON Resume fields (e.g., education[].location) Just Work.
        undefined=jinja2.ChainableUndefined,
    )
    env.filters["fmt_date_range"] = _fmt_date_range
    env.filters["join_keywords"] = _join_keywords
    return env


def _fmt_date_range(start: str | None, end: str | None) -> str:
    """Render `2025-06 -- Present` style ranges, tolerating None and partial dates."""
    if not start and not end:
        return ""
    s = start or ""
    e = end or "Present"
    return f"{s} -- {e}"


def _join_keywords(keywords: list[str] | None) -> str:
    if not keywords:
        return ""
    return ", ".join(keywords)


_env: jinja2.Environment | None = None


def _env_singleton() -> jinja2.Environment:
    global _env
    if _env is None:
        _env = _build_env()
    return _env


def render_resume(profile_dict: dict[str, Any], template_name: str = "jake.tex.j2") -> str:
    """Render a JSON Resume dict (already stripped of x_autopilot) to a LaTeX string."""
    safe = escape_tree(profile_dict)
    template = _env_singleton().get_template(template_name)
    return template.render(**safe, profile=safe)
