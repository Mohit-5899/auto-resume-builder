"""Tests for the scan package."""

from __future__ import annotations

import subprocess
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from career_autopilot.scan import save_snapshot, snapshot_path
from career_autopilot.scan.discover import canonical_url, discover_repos
from career_autopilot.scan.git_log import scan_local_repo
from career_autopilot.scan.merge import apply_privacy, attach_wakatime, merge_activity
from career_autopilot.scan.models import (
    PrivacyConfig,
    ProjectActivity,
    Visibility,
    WeeklyActivity,
)
from career_autopilot.scan.privacy import load_privacy_config
from career_autopilot.scan.snapshot import iso_week_key, week_bounds


# ----- discovery + URL canonicalization -------------------------------------


class TestCanonicalUrl:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("https://github.com/Mohit-5899/foo.git", "github.com/mohit-5899/foo"),
            ("https://github.com/Mohit-5899/foo", "github.com/mohit-5899/foo"),
            ("git@github.com:Mohit-5899/foo.git", "github.com/mohit-5899/foo"),
            ("ssh://git@github.com/Mohit-5899/foo", "github.com/mohit-5899/foo"),
            ("https://github.com/Mohit-5899/foo/", "github.com/mohit-5899/foo"),
            (None, None),
            ("", None),
        ],
    )
    def test_normalization(self, raw: str | None, expected: str | None) -> None:
        assert canonical_url(raw) == expected


class TestDiscoverRepos:
    def test_finds_git_repo(self, tmp_path: Path) -> None:
        repo = tmp_path / "myproject"
        repo.mkdir()
        (repo / ".git").mkdir()
        (repo / "src").mkdir()
        (repo / "src" / ".git").mkdir()  # nested fake — should NOT match (parent stops walk)

        found = discover_repos(tmp_path)
        assert found == [repo.resolve()]

    def test_prunes_node_modules(self, tmp_path: Path) -> None:
        nm = tmp_path / "node_modules" / "x"
        nm.mkdir(parents=True)
        (nm / ".git").mkdir()

        real = tmp_path / "real"
        real.mkdir()
        (real / ".git").mkdir()

        assert discover_repos(tmp_path) == [real.resolve()]

    def test_returns_empty_for_missing_root(self, tmp_path: Path) -> None:
        assert discover_repos(tmp_path / "does_not_exist") == []


# ----- privacy config -------------------------------------------------------


class TestPrivacyConfig:
    def test_missing_file_defaults_optout(self, tmp_path: Path) -> None:
        cfg, err = load_privacy_config(tmp_path)
        assert cfg.include is False
        assert err and "no" in err

    def test_explicit_optin(self, tmp_path: Path) -> None:
        (tmp_path / ".career-autopilot.yaml").write_text(
            "include: true\nvisibility: public\ntags: [llm]\n"
        )
        cfg, err = load_privacy_config(tmp_path)
        assert err is None
        assert cfg.include is True
        assert cfg.tags == ["llm"]

    def test_malformed_yaml(self, tmp_path: Path) -> None:
        (tmp_path / ".career-autopilot.yaml").write_text("include: : :\n")
        cfg, err = load_privacy_config(tmp_path)
        assert cfg.include is False
        assert err and "malformed" in err


# ----- git log scan against a real tmp repo ---------------------------------


@pytest.fixture()
def tiny_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Create a hermetic git repo with one commit by a known author.

    Strips GIT_AUTHOR_EMAIL / GIT_COMMITTER_EMAIL etc. from the env so a stray
    `.env` (e.g. via `import litellm` -> python-dotenv auto-load) cannot hijack
    the commit author.
    """
    for var in (
        "GIT_AUTHOR_EMAIL",
        "GIT_AUTHOR_NAME",
        "GIT_COMMITTER_EMAIL",
        "GIT_COMMITTER_NAME",
    ):
        monkeypatch.delenv(var, raising=False)

    repo = tmp_path / "tiny"
    repo.mkdir()

    def _git(*args: str) -> None:
        subprocess.run(
            ["git", "-C", str(repo), *args],
            check=True,
            capture_output=True,
        )

    _git("init", "-b", "main")
    _git("config", "user.email", "test@career.dev")
    _git("config", "user.name", "Tester")
    (repo / "README.md").write_text("# Tiny\n")
    _git("add", "README.md")
    _git("commit", "-m", "feat: initial commit")
    return repo


class TestScanLocalRepo:
    def test_finds_recent_commit(self, tiny_repo: Path) -> None:
        commits = scan_local_repo(
            tiny_repo,
            since="1970-01-01",
            until="2099-01-01",
            author_emails=["test@career.dev"],
        )
        assert len(commits) == 1
        c = commits[0]
        assert "initial commit" in c.message
        assert c.author_email == "test@career.dev"

    def test_author_filter_excludes(self, tiny_repo: Path) -> None:
        commits = scan_local_repo(
            tiny_repo,
            since="1970-01-01",
            until="2099-01-01",
            author_emails=["nobody@nowhere.com"],
        )
        assert commits == []

    def test_empty_window(self, tiny_repo: Path) -> None:
        commits = scan_local_repo(
            tiny_repo,
            since="1970-01-01",
            until="1970-01-02",
        )
        assert commits == []


# ----- merge / privacy / wakatime -------------------------------------------


class TestMerge:
    def test_local_overrides_github_commits(self) -> None:
        from career_autopilot.scan.models import CommitRecord

        url = "github.com/x/y"
        github = {
            url: ProjectActivity(
                canonical_url=url,
                name="x/y",
                commits=[
                    CommitRecord(sha="", message="", date=datetime.now())
                ],
                sources=["github"],
            )
        }
        local = {
            url: ProjectActivity(
                canonical_url=url,
                name="x/y",
                commits=[
                    CommitRecord(
                        sha="abc",
                        message="real commit",
                        date=datetime.now(),
                    )
                ],
                sources=["local"],
            )
        }

        merged = merge_activity(github, local)
        assert merged[url].commits[0].sha == "abc"
        assert set(merged[url].sources) == {"github", "local"}

    def test_github_only_kept(self) -> None:
        url = "github.com/x/y"
        github = {url: ProjectActivity(canonical_url=url, name="x/y", sources=["github"])}
        merged = merge_activity(github, {})
        assert url in merged

    def test_local_only_kept(self) -> None:
        url = "local:/tmp/foo"
        local = {url: ProjectActivity(canonical_url=url, name="foo", sources=["local"])}
        merged = merge_activity({}, local)
        assert url in merged


class TestPrivacyApply:
    def test_includes_when_optin(self) -> None:
        url = "github.com/x/y"
        projects = {url: ProjectActivity(canonical_url=url, name="x/y", sources=["github"])}
        kept, excluded = apply_privacy(
            projects,
            {url: (True, Visibility.PUBLIC, ["llm"], None)},
        )
        assert url in kept
        assert excluded == []
        assert "llm" in kept[url].tags

    def test_excludes_unknown_repo(self) -> None:
        url = "github.com/x/y"
        projects = {url: ProjectActivity(canonical_url=url, name="x/y", sources=["github"])}
        kept, excluded = apply_privacy(projects, {})
        assert kept == {}
        assert len(excluded) == 1
        assert "no .career-autopilot.yaml" in excluded[0][2]

    def test_excludes_when_optout(self) -> None:
        url = "github.com/x/y"
        projects = {url: ProjectActivity(canonical_url=url, name="x/y", sources=["github"])}
        kept, excluded = apply_privacy(
            projects,
            {url: (False, Visibility.PUBLIC, [], "manual opt-out")},
        )
        assert kept == {}
        assert excluded[0][2] == "manual opt-out"


class TestAttachWakatime:
    def test_fuzzy_name_match(self) -> None:
        url = "github.com/x/auto-resume-builder"
        projects = {
            url: ProjectActivity(
                canonical_url=url, name="x/auto-resume-builder", sources=["github"]
            )
        }
        out = attach_wakatime(projects, {"auto-resume-builder": 4200.0})
        assert out[url].wakatime_seconds == 4200.0


# ----- snapshot persistence -------------------------------------------------


class TestSnapshot:
    def test_iso_week_key(self) -> None:
        # 2026-05-04 is a Monday in ISO week 19
        assert iso_week_key(date(2026, 5, 4)) == "2026-W19"

    def test_week_bounds(self) -> None:
        monday, sunday = week_bounds(date(2026, 5, 6))  # Wednesday
        assert monday == date(2026, 5, 4)
        assert sunday == date(2026, 5, 10)

    def test_save_then_load(self, tmp_path: Path) -> None:
        from career_autopilot.scan import load_snapshot

        activity = WeeklyActivity(
            week_start=date(2026, 5, 4),
            week_end=date(2026, 5, 10),
            iso_week="2026-W19",
            scanned_at=datetime.now(),
            scanner_version="0.0.0-test",
            github_user="Mohit-5899",
        )
        path = save_snapshot(activity, scans_dir=tmp_path)
        assert path.exists()

        reloaded = load_snapshot(path)
        assert reloaded.iso_week == "2026-W19"

        # latest.json points at the new snapshot
        latest = tmp_path / "latest.json"
        assert latest.exists()

    def test_refuses_overwrite(self, tmp_path: Path) -> None:
        activity = WeeklyActivity(
            week_start=date(2026, 5, 4),
            week_end=date(2026, 5, 10),
            iso_week="2026-W19",
            scanned_at=datetime.now(),
            scanner_version="0.0.0-test",
        )
        save_snapshot(activity, scans_dir=tmp_path)
        with pytest.raises(FileExistsError):
            save_snapshot(activity, scans_dir=tmp_path)

    def test_overwrite_succeeds_with_flag(self, tmp_path: Path) -> None:
        activity = WeeklyActivity(
            week_start=date(2026, 5, 4),
            week_end=date(2026, 5, 10),
            iso_week="2026-W19",
            scanned_at=datetime.now(),
            scanner_version="0.0.0-test",
        )
        save_snapshot(activity, scans_dir=tmp_path)
        # Should not raise
        save_snapshot(activity, scans_dir=tmp_path, overwrite=True)
