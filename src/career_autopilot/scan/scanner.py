"""Orchestrator — runs the full weekly scan pipeline."""

from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path

from career_autopilot import __version__
from career_autopilot.scan.discover import canonical_url, discover_repos, get_remote_url
from career_autopilot.scan.git_log import scan_local_repo
from career_autopilot.scan.github import GitHubScanError, fetch_weekly_activity
from career_autopilot.scan.merge import apply_privacy, attach_wakatime, merge_activity
from career_autopilot.scan.models import (
    ExcludedProject,
    ProjectActivity,
    Visibility,
    WeeklyActivity,
)
from career_autopilot.scan.privacy import load_privacy_config
from career_autopilot.scan.snapshot import iso_week_key, week_bounds
from career_autopilot.scan.wakatime import fetch_weekly_seconds


def scan_week(
    *,
    week_start: date,
    week_end: date,
    coding_root: Path,
    github_user: str,
    git_author_emails: list[str] | None = None,
    use_github: bool = True,
    use_wakatime: bool = True,
) -> WeeklyActivity:
    """Run the complete weekly scan pipeline."""
    iso = f"{week_start.isoformat()}T00:00:00"
    until = f"{week_end.isoformat()}T23:59:59"

    # 1. Discover local repos and their privacy configs
    repos = discover_repos(coding_root)
    privacy_lookup: dict[
        str, tuple[bool, Visibility, list[str], str | None]
    ] = {}
    local_projects: dict[str, ProjectActivity] = {}

    for repo in repos:
        cfg, err = load_privacy_config(repo)
        remote = get_remote_url(repo)
        c_url = canonical_url(remote) or f"local:{repo}"

        if err:
            privacy_lookup[c_url] = (False, Visibility.PUBLIC, [], err)
            continue

        privacy_lookup[c_url] = (cfg.include, cfg.visibility, list(cfg.tags), None)

        if not cfg.include:
            continue

        commits = scan_local_repo(
            repo, since=iso, until=until, author_emails=git_author_emails
        )
        if not commits and not remote:
            continue  # no activity, no remote — skip

        local_projects[c_url] = ProjectActivity(
            canonical_url=c_url,
            name=repo.name if not remote else _name_from_remote(remote),
            github_url=remote if remote and remote.startswith("http") else None,
            local_path=str(repo),
            visibility=cfg.visibility,
            tags=list(cfg.tags),
            commits=commits,
            sources=["local"],
        )

    # 2. GitHub contributions
    github_projects: dict[str, ProjectActivity] = {}
    if use_github:
        try:
            github_projects = fetch_weekly_activity(
                github_user, week_start, week_end
            )
        except GitHubScanError:
            github_projects = {}

    # 3. Merge
    merged = merge_activity(github_projects, local_projects)

    # 4. WakaTime enrichment (optional)
    if use_wakatime:
        waka = fetch_weekly_seconds(week_start, week_end)
        merged = attach_wakatime(merged, waka)

    # 5. Apply privacy
    kept, excluded_pairs = apply_privacy(merged, privacy_lookup)

    # 6. Build final WeeklyActivity
    activity = WeeklyActivity(
        week_start=week_start,
        week_end=week_end,
        iso_week=iso_week_key(week_start),
        scanned_at=datetime.now(timezone.utc),
        scanner_version=__version__,
        github_user=github_user,
        projects=sorted(kept.values(), key=lambda p: -p.total_activity),
        excluded=[
            ExcludedProject(
                canonical_url=u,
                name=n,
                reason=r,
                source="local" if u.startswith("local:") else "github",
            )
            for (u, n, r) in excluded_pairs
        ],
        totals={
            "projects": len(kept),
            "commits": sum(len(p.commits) for p in kept.values()),
            "pull_requests": sum(len(p.pull_requests) for p in kept.values()),
            "issues": sum(len(p.issues) for p in kept.values()),
            "reviews": sum(len(p.reviews) for p in kept.values()),
            "excluded": len(excluded_pairs),
        },
    )

    return activity


def _name_from_remote(remote: str) -> str:
    """Extract the repo name from a remote URL — never raises."""
    s = remote.rstrip("/")
    if s.endswith(".git"):
        s = s[:-4]
    return s.rsplit("/", 1)[-1] or remote


def default_week() -> tuple[date, date]:
    """Return the (start, end) of the most recently completed Mon-Sun week."""
    today = date.today()
    monday, sunday = week_bounds(today)
    if today <= sunday:
        # Mid-week: use the previous full week
        from datetime import timedelta

        monday = monday - timedelta(days=7)
        sunday = sunday - timedelta(days=7)
    return monday, sunday
