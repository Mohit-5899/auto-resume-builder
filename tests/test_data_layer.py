"""Tests for the data layer — schema validation, round-trip, privacy strip."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from career_autopilot.data import (
    Profile,
    load_profile,
    save_profile,
    to_jsonresume,
    validate_profile,
)
from career_autopilot.data.schema import Privacy, Provenance

PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_PROFILE = PROJECT_ROOT / "data" / "profile.example.json"


@pytest.fixture()
def example_dict() -> dict:
    with EXAMPLE_PROFILE.open() as f:
        return json.load(f)


@pytest.fixture()
def example_profile(example_dict: dict) -> Profile:
    return Profile.model_validate(example_dict)


class TestSchemaValidation:
    def test_example_profile_validates(self, example_dict: dict) -> None:
        errors = validate_profile(example_dict)
        assert errors == [], f"Schema errors: {errors}"

    def test_load_profile_returns_profile(self) -> None:
        profile = load_profile(EXAMPLE_PROFILE)
        assert isinstance(profile, Profile)
        assert profile.basics.name == "Mohit Mandawat"

    def test_invalid_email_raises(self, tmp_path: Path) -> None:
        bad = {"basics": {"name": "X", "email": "not-an-email"}}
        path = tmp_path / "bad.json"
        path.write_text(json.dumps(bad))
        with pytest.raises(ValueError, match="email"):
            load_profile(path)


class TestProfileShape:
    def test_basics_parsed(self, example_profile: Profile) -> None:
        b = example_profile.basics
        assert b.name == "Mohit Mandawat"
        assert b.email == "mohitmandawat16@gmail.com"
        assert len(b.profiles) == 3
        assert {p.network for p in b.profiles} == {"LinkedIn", "GitHub", "HuggingFace"}

    def test_work_history_complete(self, example_profile: Profile) -> None:
        assert len(example_profile.work) == 3
        names = [w.name for w in example_profile.work]
        assert names == ["Grovio AI", "Quanta AI Labs", "Kantar India"]

    def test_x_autopilot_defaults(self) -> None:
        from career_autopilot.data.schema import Work

        w = Work(name="Test", highlights=["did stuff"])
        assert w.x_autopilot.privacy == Privacy.RESUME_ONLY
        assert w.x_autopilot.source == Provenance.MANUAL

    def test_meta_autopilot(self, example_profile: Profile) -> None:
        assert example_profile.meta.x_autopilot.github_user == "Mohit-5899"
        assert "mohitmandawat16@gmail.com" in example_profile.meta.x_autopilot.git_author_emails


class TestRoundTrip:
    def test_save_then_load_preserves_data(
        self, example_profile: Profile, tmp_path: Path
    ) -> None:
        out = tmp_path / "round_trip.json"
        save_profile(example_profile, out)

        # File exists and is non-empty JSON
        assert out.exists()
        data = json.loads(out.read_text())
        assert data["basics"]["name"] == "Mohit Mandawat"

        # Reload validates against the schema
        reloaded = load_profile(out)
        assert reloaded.basics.name == example_profile.basics.name
        assert len(reloaded.work) == len(example_profile.work)

    def test_save_is_atomic(self, example_profile: Profile, tmp_path: Path) -> None:
        out = tmp_path / "atomic.json"
        save_profile(example_profile, out)
        # No leftover .tmp files in the dir
        leftovers = [p.name for p in tmp_path.iterdir() if p.suffix == ".tmp"]
        assert leftovers == []


class TestPrivacyStrip:
    def test_strip_removes_all_x_autopilot(self, example_profile: Profile) -> None:
        stripped = to_jsonresume(example_profile)

        def assert_no_autopilot(node: object) -> None:
            if isinstance(node, dict):
                assert "x_autopilot" not in node
                for v in node.values():
                    assert_no_autopilot(v)
            elif isinstance(node, list):
                for item in node:
                    assert_no_autopilot(item)

        assert_no_autopilot(stripped)

    def test_default_keeps_public_and_resume_only(self, example_profile: Profile) -> None:
        stripped = to_jsonresume(example_profile)
        # Kantar (resume-only) should still appear — default allows public + resume-only
        names = [w["name"] for w in stripped["work"]]
        assert "Kantar India" in names
        assert "Grovio AI" in names

    def test_public_only_drops_resume_only(self, example_profile: Profile) -> None:
        stripped = to_jsonresume(example_profile, allow=frozenset({Privacy.PUBLIC}))
        names = [w["name"] for w in stripped["work"]]
        assert "Kantar India" not in names  # was resume-only
        assert "Grovio AI" in names  # public

    def test_stripped_output_validates_as_jsonresume(self, example_profile: Profile) -> None:
        stripped = to_jsonresume(example_profile)
        errors = validate_profile(stripped)
        assert errors == [], f"Stripped output broke JSON Resume schema: {errors}"
