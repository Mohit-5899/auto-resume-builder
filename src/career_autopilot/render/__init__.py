"""LaTeX rendering pipeline — JSON Resume dict → Jinja2 → .tex → tectonic → PDF."""

from career_autopilot.render.compile import LatexCompileError, compile_tex
from career_autopilot.render.escape import escape_latex, escape_tree, escape_url
from career_autopilot.render.renderer import render_resume

__all__ = [
    "LatexCompileError",
    "compile_tex",
    "escape_latex",
    "escape_tree",
    "escape_url",
    "render_resume",
]
