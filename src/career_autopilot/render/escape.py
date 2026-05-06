"""LaTeX-safe escaping for user-supplied strings.

Two flavors:
  * `escape_latex(s)` — body text. Backslash MUST be escaped first.
  * `escape_url(s)`   — URL fragments inside `\\href{...}`; only `%` and `#` need escaping
    because `\\href` swallows the rest.

`escape_tree(d)` walks a JSON-Resume-shaped dict recursively and applies
the right escape per leaf, picking `escape_url` for known URL keys.
"""

from __future__ import annotations

from typing import Any

# Backslash MUST be first or it will double-escape subsequent replacements.
_LATEX_SPECIAL: dict[str, str] = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\^{}",
    "\xA0": "~",  # non-breaking space → LaTeX nbsp
}


def escape_latex(s: str) -> str:
    """Escape every LaTeX-special character in body text."""
    if not isinstance(s, str):
        return s
    return "".join(_LATEX_SPECIAL.get(ch, ch) for ch in s)


def escape_url(s: str) -> str:
    """Minimal escape for inside `\\href{...}{}`. Only `%` and `#` need escaping."""
    if not isinstance(s, str):
        return s
    return s.replace("%", r"\%").replace("#", r"\#")


_URL_KEYS: frozenset[str] = frozenset(
    {"url", "website", "link", "homepage", "image", "canonical"}
)


def escape_tree(data: Any) -> Any:
    """Recursively LaTeX-escape every string leaf in a dict/list tree.

    Strings under known URL keys (`url`, `website`, ...) use `escape_url`
    so links inside `\\href{...}` don't break.
    """
    if isinstance(data, dict):
        return {
            k: (
                escape_url(v)
                if k in _URL_KEYS and isinstance(v, str)
                else escape_tree(v)
            )
            for k, v in data.items()
        }
    if isinstance(data, list):
        return [escape_tree(x) for x in data]
    if isinstance(data, str):
        return escape_latex(data)
    return data
