"""Tests for the llm package — gates, prompts, generation, verify."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch

import pytest

from career_autopilot.llm import (
    CandidateBullet,
    WeeklyProposals,
    generate_bullets_for_project,
    generate_proposals,
    save_proposals,
    verify_bullet,
)
from career_autopilot.llm.client import LLMResponse
from career_autopilot.llm.generate import _passes_gates
from career_autopilot.llm.prompts import (
    ACTION_VERBS,
    SYSTEM_PROMPT,
    build_user_prompt,
    build_verify_user_prompt,
)
from career_autopilot.scan.models import (
    CommitRecord,
    ProjectActivity,
    Visibility,
    WeeklyActivity,
)


class TestGates:
    @pytest.mark.parametrize(
        ("text", "evidence", "expected"),
        [
            ("Built a Python service handling 1M req/day.", ["abc1234"], True),
            ("built a python service.", ["abc1234"], False),
            ("Did stuff with Python.", ["abc1234"], False),
            ("Built X.", ["abc1234"], False),
            ("Built " + "x " * 50, ["abc1234"], False),
            ("Built a Python thing.", [], False),
            ("Engineered scalable Python pipeline using FastAPI.", ["abc"], True),
        ],
    )
    def test_gate_combinations(
        self, text: str, evidence: list[str], expected: bool
    ) -> None:
        assert _passes_gates(text, evidence) is expected

    def test_all_action_verbs_pass(self) -> None:
        for verb in ACTION_VERBS:
            text = f"{verb} a Python service using FastAPI and PostgreSQL."
            assert _passes_gates(text, ["abc"]) is True


class TestPrompts:
    def test_user_prompt_contains_commits(self) -> None:
        proj = ProjectActivity(
            canonical_url="github.com/x/y",
            name="x/y",
            primary_language="Python",
            tags=["llm"],
            commits=[
                CommitRecord(
                    sha="abc1234567",
                    message="feat: add cache layer",
                    date=datetime.now(),
                ),
            ],
            sources=["local"],
        )
        prompt = build_user_prompt(proj)
        assert "abc1234" in prompt
        assert "add cache layer" in prompt
        assert "x/y" in prompt
        assert "Python" in prompt

    def test_verify_prompt_includes_bullet_and_evidence(self) -> None:
        prompt = build_verify_user_prompt(
            "Built a thing.", {"commit_messages": ["feat: thing"]}
        )
        assert "Built a thing." in prompt
        assert "feat: thing" in prompt

    def test_system_prompt_lists_all_verbs(self) -> None:
        for verb in ACTION_VERBS:
            assert verb in SYSTEM_PROMPT


@pytest.fixture()
def project() -> ProjectActivity:
    return ProjectActivity(
        canonical_url="github.com/mohit-5899/auto-resume-builder",
        name="Mohit-5899/auto-resume-builder",
        github_url="https://github.com/Mohit-5899/auto-resume-builder",
        local_path="/tmp/foo",
        visibility=Visibility.PUBLIC,
        tags=["python", "llm"],
        primary_language="Python",
        commits=[
            CommitRecord(
                sha="abc1234567",
                message="feat: M0-M3 bootstrap",
                date=datetime(2026, 5, 6),
            ),
        ],
        sources=["local"],
    )


def _mock_response(parsed: dict) -> LLMResponse:
    import json

    return LLMResponse(
        parsed=parsed,
        raw_text=json.dumps(parsed),
        model="mock",
        input_tokens=100,
        output_tokens=50,
    )


class TestGenerate:
    def test_valid_bullet_passes_gates(self, project: ProjectActivity) -> None:
        mock_payload = {
            "bullets": [
                {
                    "text": "Built a JSON-Resume-driven LaTeX renderer in Python with Jinja2 and Tectonic.",
                    "verb": "Built",
                    "tech": ["Python", "Jinja2", "Tectonic"],
                    "metric": None,
                    "evidence_ids": ["abc1234"],
                    "confidence": 0.85,
                }
            ],
            "skip_reason": None,
        }
        with patch(
            "career_autopilot.llm.generate.call_json",
            return_value=_mock_response(mock_payload),
        ):
            bullets = generate_bullets_for_project(project, model="x")
        assert len(bullets) == 1
        assert bullets[0].verb == "Built"
        assert "Python" in bullets[0].tech

    def test_invalid_bullet_filtered_out(self, project: ProjectActivity) -> None:
        mock_payload = {
            "bullets": [{"text": "did stuff", "verb": "did", "evidence_ids": []}],
        }
        with patch(
            "career_autopilot.llm.generate.call_json",
            return_value=_mock_response(mock_payload),
        ):
            bullets = generate_bullets_for_project(project, model="x")
        assert bullets == []

    def test_skip_reason_creates_placeholder(self, project: ProjectActivity) -> None:
        mock_payload = {"bullets": [], "skip_reason": "only one trivial commit"}
        with patch(
            "career_autopilot.llm.generate.call_json",
            return_value=_mock_response(mock_payload),
        ):
            bullets = generate_bullets_for_project(project, model="x")
        assert len(bullets) == 1
        assert bullets[0].text == ""
        assert bullets[0].skip_reason == "only one trivial commit"

    def test_zero_activity_short_circuits(self) -> None:
        empty = ProjectActivity(
            canonical_url="github.com/x/y", name="x/y", sources=["github"]
        )
        with patch("career_autopilot.llm.generate.call_json") as mock_call:
            result = generate_bullets_for_project(empty, model="x")
        assert result == []
        mock_call.assert_not_called()


class TestProposalsPipeline:
    def test_full_pipeline_aggregates(
        self, project: ProjectActivity, tmp_path: Path
    ) -> None:
        snapshot = WeeklyActivity(
            week_start=date(2026, 5, 4),
            week_end=date(2026, 5, 10),
            iso_week="2026-W19",
            scanned_at=datetime.now(),
            scanner_version="0.1.0",
            github_user="Mohit-5899",
            projects=[project],
        )
        mock_payload = {
            "bullets": [
                {
                    "text": "Built career-autopilot's data and render layers in Python with Pydantic and Jinja2.",
                    "verb": "Built",
                    "tech": ["Python", "Pydantic", "Jinja2"],
                    "evidence_ids": ["abc1234"],
                    "confidence": 0.9,
                }
            ]
        }
        with patch(
            "career_autopilot.llm.generate.call_json",
            return_value=_mock_response(mock_payload),
        ):
            proposals = generate_proposals(
                snapshot, snapshot_path=tmp_path / "fake.json"
            )

        assert proposals.iso_week == "2026-W19"
        assert proposals.total_projects_in_snapshot == 1
        assert proposals.projects_with_bullets == 1
        assert len(proposals.bullets) == 1

    def test_save_proposals_round_trip(self, tmp_path: Path) -> None:
        proposals = WeeklyProposals(
            iso_week="2026-W19",
            week_start=date(2026, 5, 4),
            week_end=date(2026, 5, 10),
            generated_at=datetime.now(),
            snapshot_path="x.json",
            model_used="mock",
            total_projects_in_snapshot=1,
            projects_with_bullets=1,
            bullets=[],
        )
        path = save_proposals(proposals, out_dir=tmp_path)
        assert path.exists()
        import json

        data = json.loads(path.read_text())
        assert data["iso_week"] == "2026-W19"


class TestVerify:
    def test_passed_bullet_kept(self, project: ProjectActivity) -> None:
        bullet = CandidateBullet(
            text="Built a Python renderer.",
            project_canonical_url=project.canonical_url,
            project_name=project.name,
            verb="Built",
            evidence_ids=["abc"],
        )
        with patch(
            "career_autopilot.llm.verify.call_json",
            return_value=_mock_response({"passed": True, "reason": "supported"}),
        ):
            verified = verify_bullet(bullet, project, model="x")
        assert verified.fact_check_passed is True

    def test_failed_bullet_flagged(self, project: ProjectActivity) -> None:
        bullet = CandidateBullet(
            text="Built a Python renderer.",
            project_canonical_url=project.canonical_url,
            project_name=project.name,
            verb="Built",
            evidence_ids=["abc"],
        )
        with patch(
            "career_autopilot.llm.verify.call_json",
            return_value=_mock_response(
                {"passed": False, "reason": "metric not in evidence"}
            ),
        ):
            verified = verify_bullet(bullet, project, model="x")
        assert verified.fact_check_passed is False
        assert "metric" in verified.fact_check_reason
