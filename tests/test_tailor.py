"""Tests for the tailor package — keywords, scoring, orchestrator."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from career_autopilot.llm.client import LLMResponse
from career_autopilot.tailor import (
    extract_jd_keywords,
    run_tailor,
    score_against_resume,
    slug_from_jd,
    tailor_profile,
)
from career_autopilot.tailor.keywords import _fallback_keywords


def _mock_response(parsed: dict) -> LLMResponse:
    return LLMResponse(
        parsed=parsed,
        raw_text=json.dumps(parsed),
        model="mock",
        input_tokens=200,
        output_tokens=100,
    )


SAMPLE_JD = """Senior AI Engineer

We are looking for a Senior AI Engineer with expertise in:
- Python, FastAPI, PostgreSQL
- LLM-based agents (LangChain, LangGraph)
- RAG architectures with vector databases (Qdrant, Pinecone)
- Prompt engineering and prompt caching with Anthropic Claude
- LoRA fine-tuning and Stable Diffusion
- AWS deployment, Docker, Kubernetes

Bonus: experience with multimodal AI (TTS, ASR, video generation), Mem0 memory systems.
"""


class TestKeywords:
    def test_llm_extraction_normalizes_dups(self) -> None:
        mock_payload = {
            "keywords": [
                "Python",
                "python",
                "FastAPI",
                "LangChain",
                "RAG",
                "Qdrant",
                "Claude",
            ]
        }
        with patch(
            "career_autopilot.tailor.keywords.call_json",
            return_value=_mock_response(mock_payload),
        ):
            kws = extract_jd_keywords(SAMPLE_JD)
        # 'python' dedupe vs 'Python'
        assert "Python" in kws
        assert "python" not in kws
        assert "RAG" in kws

    def test_fallback_when_llm_fails(self) -> None:
        from career_autopilot.llm.client import LLMError

        with patch(
            "career_autopilot.tailor.keywords.call_json",
            side_effect=LLMError("api unavailable"),
        ):
            kws = extract_jd_keywords(SAMPLE_JD)
        # Fallback regex pulls capitalized tokens
        assert any(k.lower() == "python" for k in kws)
        assert len(kws) > 0
        assert len(kws) <= 25

    def test_score_perfect_match(self) -> None:
        keywords = ["Python", "FastAPI", "RAG"]
        resume_text = "Built a Python service with FastAPI and RAG architecture."
        score = score_against_resume(keywords, resume_text)
        assert score.score == 1.0
        assert score.matched == ["Python", "FastAPI", "RAG"]
        assert score.missing == []

    def test_score_partial(self) -> None:
        keywords = ["Python", "FastAPI", "Kubernetes", "GraphQL"]
        resume_text = "Built a Python service with FastAPI."
        score = score_against_resume(keywords, resume_text)
        assert 0.0 < score.score < 1.0
        assert "Python" in score.matched
        assert "Kubernetes" in score.missing

    def test_score_empty_jd(self) -> None:
        score = score_against_resume([], "anything")
        assert score.score == 0.0

    def test_multi_word_keyword(self) -> None:
        keywords = ["machine learning", "Python"]
        resume_text = "Used machine learning techniques in Python."
        score = score_against_resume(keywords, resume_text)
        assert "machine learning" in score.matched
        assert "Python" in score.matched

    def test_fallback_keywords_capitalized(self) -> None:
        kws = _fallback_keywords("Build with Python and FastAPI on AWS using Docker.")
        assert "Python" in kws
        assert "FastAPI" in kws


class TestSlug:
    def test_slug_includes_first_line(self) -> None:
        slug = slug_from_jd("Senior AI Engineer\n\nWe need...", Path("jd.txt"))
        assert "senior-ai-engineer" in slug
        # YYYYMMDD-HHMMSS prefix
        assert slug[8] == "-"

    def test_slug_uses_path_when_jd_blank(self) -> None:
        slug = slug_from_jd("", Path("acme-corp.txt"))
        # Empty first line falls back to file stem
        assert "acme-corp" in slug or "job" in slug


class TestTailorLLMCall:
    def test_passes_through_basics(self) -> None:
        source = {
            "basics": {"name": "Test User", "summary": "old summary"},
            "work": [{"name": "X", "highlights": ["did stuff"]}],
        }
        mock_response = {
            "basics": {"name": "Test User", "summary": "tailored summary"},
            "work": [{"name": "X", "highlights": ["did stuff better"]}],
            "skills": [],
            "projects": [],
            "education": [],
        }
        with patch(
            "career_autopilot.tailor.tailor.call_json",
            return_value=_mock_response(mock_response),
        ):
            result = tailor_profile(source, "JD text here")
        assert result["basics"]["name"] == "Test User"
        assert result["basics"]["summary"] == "tailored summary"

    def test_raises_on_malformed_output(self) -> None:
        from career_autopilot.llm.client import LLMError

        with patch(
            "career_autopilot.tailor.tailor.call_json",
            return_value=_mock_response({"work": []}),  # missing basics
        ):
            with pytest.raises(LLMError, match="basics"):
                tailor_profile({"basics": {"name": "X"}}, "JD")


class TestRunTailor:
    @pytest.fixture()
    def jd_file(self, tmp_path: Path) -> Path:
        path = tmp_path / "jd.txt"
        path.write_text(SAMPLE_JD)
        return path

    @pytest.fixture()
    def profile_copy(self, tmp_path: Path) -> Path:
        import shutil

        src = (
            Path(__file__).resolve().parents[1]
            / "data"
            / "profile.example.json"
        )
        dst = tmp_path / "profile.json"
        shutil.copy(src, dst)
        return dst

    def test_end_to_end_with_mocks(
        self, jd_file: Path, profile_copy: Path, tmp_path: Path
    ) -> None:
        # Load real profile to use as the "tailored" mock response
        with profile_copy.open() as f:
            profile_dict = json.load(f)

        # Add a tailored summary so we can verify it propagated
        profile_dict["basics"]["summary"] = "Senior AI Engineer focused on RAG."

        keyword_payload = {"keywords": ["Python", "FastAPI", "RAG", "Qdrant", "Claude"]}

        def call_router(*args, **kwargs):
            system = kwargs.get("system", "")
            if "extract" in system.lower() or "ATS" in system:
                return _mock_response(keyword_payload)
            return _mock_response(profile_dict)

        with (
            patch(
                "career_autopilot.tailor.tailor.call_json",
                side_effect=call_router,
            ),
            patch(
                "career_autopilot.tailor.keywords.call_json",
                side_effect=call_router,
            ),
            patch(
                "career_autopilot.tailor.orchestrator.compile_tex"
            ) as mock_compile,
        ):
            from career_autopilot.render.compile import CompileResult

            mock_compile.return_value = CompileResult(
                pdf_bytes=b"%PDF-FAKE\n", log="", cached=False
            )

            report = run_tailor(jd_file, profile_copy, out_root=tmp_path / "out")

        assert report.pdf_path.exists()
        assert report.tex_path.exists()
        assert report.tailored_profile_path.exists()
        assert (report.pdf_path.parent / "report.json").exists()
        assert 0.0 <= report.score.score <= 1.0
        assert len(report.score.jd_keywords) == 5
