"""Tests for the digest package — compose, profile_writer."""

from __future__ import annotations

import shutil
from datetime import date, datetime
from pathlib import Path

import pytest

from career_autopilot.data import load_profile
from career_autopilot.data.schema import Provenance
from career_autopilot.digest import (
    append_bullets_to_profile,
    compose_checklist,
    header_message,
)
from career_autopilot.llm.models import CandidateBullet, WeeklyProposals


def _make_proposals(bullets: list[CandidateBullet]) -> WeeklyProposals:
    return WeeklyProposals(
        iso_week="2026-W19",
        week_start=date(2026, 5, 4),
        week_end=date(2026, 5, 10),
        generated_at=datetime.now(),
        snapshot_path="x.json",
        model_used="mock",
        total_projects_in_snapshot=1,
        projects_with_bullets=1,
        bullets=bullets,
    )


def _bullet(text: str, *, name: str = "x/foo", confidence: float = 0.7, fc=None) -> CandidateBullet:
    return CandidateBullet(
        text=text,
        project_canonical_url=f"github.com/{name.lower()}",
        project_name=name,
        verb=text.split(" ", 1)[0] if text else "",
        evidence_ids=["abc1234"],
        confidence=confidence,
        fact_check_passed=fc,
    )


class TestCompose:
    def test_drops_failed_verify(self) -> None:
        prop = _make_proposals(
            [
                _bullet("Built passed.", fc=True),
                _bullet("Built failed.", fc=False),
                _bullet("Built unknown.", fc=None),
            ]
        )
        items = compose_checklist(prop)
        texts = [i.bullet.text for i in items]
        assert "Built passed." in texts
        assert "Built unknown." in texts
        assert "Built failed." not in texts

    def test_sorts_by_confidence(self) -> None:
        prop = _make_proposals(
            [
                _bullet("Built low conf.", confidence=0.3),
                _bullet("Built high conf.", confidence=0.9),
                _bullet("Built mid conf.", confidence=0.6),
            ]
        )
        items = compose_checklist(prop)
        assert items[0].bullet.text == "Built high conf."
        assert items[-1].bullet.text == "Built low conf."

    def test_truncates_to_max(self) -> None:
        prop = _make_proposals([_bullet(f"Built thing {i}.") for i in range(30)])
        items = compose_checklist(prop, max_items=5)
        assert len(items) == 5

    def test_empty_proposals(self) -> None:
        prop = _make_proposals([])
        items = compose_checklist(prop)
        assert items == []
        assert "no candidate bullets" in header_message(prop, items)

    def test_label_truncates_long_text(self) -> None:
        long = "Built " + "x" * 200 + " thing."
        prop = _make_proposals([_bullet(long)])
        items = compose_checklist(prop)
        # Label has the project name slug + truncated body
        assert len(items[0].label) <= 100  # rough sanity


class TestProfileWriter:
    @pytest.fixture()
    def profile_copy(self, tmp_path: Path) -> Path:
        src = Path(__file__).resolve().parents[1] / "data" / "profile.example.json"
        dst = tmp_path / "profile.json"
        shutil.copy(src, dst)
        return dst

    def test_appends_to_existing_project(self, profile_copy: Path) -> None:
        bullet = CandidateBullet(
            text="Built a hybrid SPLADE retrieval upgrade for ContextShop in Python.",
            project_canonical_url="github.com/x/contextshop",
            project_name="ContextShop (Agentic RAG)",
            verb="Built",
            tech=["Python", "SPLADE"],
            evidence_ids=["abc1234"],
            confidence=0.8,
        )
        before = load_profile(profile_copy)
        before_proj_count = len(before.projects)

        new_profile, touched = append_bullets_to_profile(
            profile_copy, [bullet], git_commit=False
        )

        # ContextShop is one of Mohit's existing projects — should append, not duplicate
        names = [p.name for p in new_profile.projects]
        assert names.count("ContextShop (Agentic RAG)") == 1
        assert len(new_profile.projects) == before_proj_count

        cs = next(p for p in new_profile.projects if p.name == "ContextShop (Agentic RAG)")
        assert any("SPLADE" in h for h in cs.highlights)

    def test_creates_new_project(self, profile_copy: Path) -> None:
        # Use a project name that does NOT match any existing entry in the
        # fixture (career-autopilot, ContextShop) — exercises the create-new
        # path of the writer rather than the fuzzy-match-merge path.
        bullet = CandidateBullet(
            text="Built a brand-new pipeline using Python, FastAPI, and Postgres.",
            project_canonical_url="github.com/mohit-5899/totally-new-repo",
            project_name="Mohit-5899/totally-new-repo",
            verb="Built",
            tech=["Python", "FastAPI", "Postgres"],
            evidence_ids=["abc1234"],
            confidence=0.9,
        )

        new_profile, touched = append_bullets_to_profile(
            profile_copy, [bullet], git_commit=False
        )
        assert "totally-new-repo" in touched
        new_proj = next(
            p for p in new_profile.projects if p.name == "totally-new-repo"
        )
        assert "Python" in new_proj.keywords
        assert new_proj.x_autopilot.source == Provenance.LLM_GENERATED
        assert len(new_proj.x_autopilot.highlights_meta) == 1

    def test_fuzzy_matches_existing_by_url(self, profile_copy: Path) -> None:
        # Bullet with project name 'auto-resume-builder' should merge into the
        # existing 'career-autopilot (LLM Resume Agent)' project because that
        # entry has url=github.com/Mohit-5899/auto-resume-builder.
        bullet = CandidateBullet(
            text="Refactored the renderer to support custom Jinja2 delimiters.",
            project_canonical_url="github.com/mohit-5899/auto-resume-builder",
            project_name="Mohit-5899/auto-resume-builder",
            verb="Refactored",
            tech=["Jinja2"],
            evidence_ids=["abc1234"],
            confidence=0.85,
        )

        before = load_profile(profile_copy)
        before_count = len(before.projects)

        new_profile, _ = append_bullets_to_profile(
            profile_copy, [bullet], git_commit=False
        )
        assert len(new_profile.projects) == before_count  # no duplicate
        canon = next(
            p for p in new_profile.projects
            if p.name == "career-autopilot (LLM Resume Agent)"
        )
        assert any("Jinja2" in h for h in canon.highlights)

    def test_preserves_other_data(self, profile_copy: Path) -> None:
        before = load_profile(profile_copy)
        before_basics_name = before.basics.name

        bullet = CandidateBullet(
            text="Built test thing using Python.",
            project_canonical_url="github.com/x/y",
            project_name="x/y",
            verb="Built",
            evidence_ids=["abc"],
        )
        new_profile, _ = append_bullets_to_profile(
            profile_copy, [bullet], git_commit=False
        )

        assert new_profile.basics.name == before_basics_name
        assert len(new_profile.work) == len(before.work)
