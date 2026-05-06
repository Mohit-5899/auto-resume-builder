"""Tests for the render package — escape, render, compile."""

from __future__ import annotations

import string
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from career_autopilot.data import load_profile, to_jsonresume
from career_autopilot.render import compile_tex, render_resume
from career_autopilot.render.escape import escape_latex, escape_tree, escape_url

PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_PROFILE = PROJECT_ROOT / "data" / "profile.example.json"


class TestEscapeLatex:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("hello", "hello"),
            ("100% off", r"100\% off"),
            ("a & b", r"a \& b"),
            ("$100", r"\$100"),
            ("#hashtag", r"\#hashtag"),
            ("a_b", r"a\_b"),
            ("kohya_ss", r"kohya\_ss"),
            ("a{b}c", r"a\{b\}c"),
            (r"\path\to", r"\textbackslash{}path\textbackslash{}to"),
            ("~tilde", r"\textasciitilde{}tilde"),
            ("^caret", r"\^{}caret"),
        ],
    )
    def test_known_special_chars(self, raw: str, expected: str) -> None:
        assert escape_latex(raw) == expected

    def test_empty_string(self) -> None:
        assert escape_latex("") == ""

    def test_unicode_passes_through(self) -> None:
        # Emoji and accented chars are not LaTeX-special — assume xelatex/luatex
        assert escape_latex("café") == "café"
        assert escape_latex("✓") == "✓"

    @given(st.text(alphabet=string.printable, max_size=200))
    def test_escape_latex_is_total(self, raw: str) -> None:
        # No exception, always returns a string.
        result = escape_latex(raw)
        assert isinstance(result, str)


class TestEscapeUrl:
    def test_only_percent_and_hash_escaped(self) -> None:
        url = "https://example.com/foo_bar?q=100%&t=#frag"
        assert escape_url(url) == r"https://example.com/foo_bar?q=100\%&t=\#frag"

    def test_leaves_underscore(self) -> None:
        # \href can handle _, but escape_latex would mangle it.
        assert escape_url("https://github.com/foo_bar") == "https://github.com/foo_bar"


class TestEscapeTree:
    def test_dict_url_keys_use_escape_url(self) -> None:
        d = {"name": "100% off", "url": "https://x.com/foo_bar"}
        out = escape_tree(d)
        assert out["name"] == r"100\% off"
        # URL key keeps the underscore intact for \href
        assert out["url"] == "https://x.com/foo_bar"

    def test_recursive_through_lists(self) -> None:
        d = {"work": [{"name": "AT&T", "highlights": ["did 50% better"]}]}
        out = escape_tree(d)
        assert out["work"][0]["name"] == r"AT\&T"
        assert out["work"][0]["highlights"][0] == r"did 50\% better"

    def test_non_string_passes_through(self) -> None:
        d = {"count": 5, "active": True, "meta": None}
        assert escape_tree(d) == d


class TestRenderResume:
    @pytest.fixture()
    def profile_dict(self) -> dict:
        profile = load_profile(EXAMPLE_PROFILE)
        return to_jsonresume(profile)

    def test_renders_to_string(self, profile_dict: dict) -> None:
        tex = render_resume(profile_dict)
        assert isinstance(tex, str)
        assert tex.startswith("%")  # LaTeX comment header

    def test_contains_basics(self, profile_dict: dict) -> None:
        tex = render_resume(profile_dict)
        assert "Mohit Mandawat" in tex
        assert "mohitmandawat16@gmail.com" in tex
        assert "+91-8005775075" in tex

    def test_contains_all_work_experiences(self, profile_dict: dict) -> None:
        tex = render_resume(profile_dict)
        assert "Grovio AI" in tex
        assert "Quanta AI Labs" in tex
        assert "Kantar India" in tex

    def test_special_chars_escaped(self, profile_dict: dict) -> None:
        tex = render_resume(profile_dict)
        # `&` in "Q&A" must become `\&`
        assert r"\&" in tex
        # `%` in "20%" must become `\%`
        assert r"20\%" in tex
        # `_` in `kohya_ss` must become `\_`
        assert r"kohya\_ss" in tex

    def test_skill_keywords_joined(self, profile_dict: dict) -> None:
        tex = render_resume(profile_dict)
        assert "OpenAI GPT-4, Claude" in tex

    def test_profile_links_are_clickable(self, profile_dict: dict) -> None:
        tex = render_resume(profile_dict)
        assert r"\href{https://www.linkedin.com/in/mohit-mandawat/}" in tex
        assert r"\href{https://github.com/Mohit-5899}" in tex

    def test_render_is_deterministic(self, profile_dict: dict) -> None:
        a = render_resume(profile_dict)
        b = render_resume(profile_dict)
        assert a == b


class TestCompilePipeline:
    """Slow test — actually invokes tectonic. Skipped if binary missing."""

    @pytest.fixture()
    def tex_minimal(self) -> str:
        return (
            r"\documentclass{article}\begin{document}career-autopilot test"
            r"\end{document}"
        )

    def test_compiles_minimal_pdf(self, tex_minimal: str, tmp_path: Path) -> None:
        import shutil

        if not shutil.which("tectonic"):
            pytest.skip("tectonic not installed")

        result = compile_tex(tex_minimal, cache_root=tmp_path, use_cache=True)
        assert result.pdf_bytes.startswith(b"%PDF-")
        assert len(result.pdf_bytes) > 1000

    def test_cache_hit_on_second_call(self, tex_minimal: str, tmp_path: Path) -> None:
        import shutil

        if not shutil.which("tectonic"):
            pytest.skip("tectonic not installed")

        first = compile_tex(tex_minimal, cache_root=tmp_path)
        second = compile_tex(tex_minimal, cache_root=tmp_path)
        assert first.pdf_bytes == second.pdf_bytes
        assert second.cached is True
