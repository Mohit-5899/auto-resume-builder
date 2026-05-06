"""Fetch a user's weekly contributions from GitHub via the `gh` CLI.

We shell out to `gh api graphql` because:
  * Auth is already wired (gh auth status ✓)
  * Pagination, retry, rate-limit handling come for free
  * Zero extra deps in the cron environment
"""

from __future__ import annotations

import json
import shutil
import subprocess
from datetime import date, datetime, timezone
from typing import Any

from career_autopilot.scan.discover import canonical_url
from career_autopilot.scan.models import (
    CommitRecord,
    IssueRecord,
    ProjectActivity,
    PullRequestRecord,
    ReviewRecord,
    Visibility,
)

# Single round trip — returns commits/PRs/issues/reviews per repo for a window.
_QUERY = """
query WeeklyActivity($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
      commitContributionsByRepository(maxRepositories: 100) {
        repository {
          nameWithOwner
          url
          isPrivate
          primaryLanguage { name }
        }
        contributions(first: 100) {
          totalCount
          nodes { occurredAt commitCount }
        }
      }
      pullRequestContributionsByRepository(maxRepositories: 100) {
        repository { nameWithOwner url isPrivate }
        contributions(first: 50) {
          nodes {
            pullRequest {
              number title state merged mergedAt createdAt url additions deletions
            }
          }
        }
      }
      issueContributionsByRepository(maxRepositories: 100) {
        repository { nameWithOwner url isPrivate }
        contributions(first: 50) {
          nodes {
            issue { number title state createdAt closedAt url }
          }
        }
      }
      pullRequestReviewContributionsByRepository(maxRepositories: 100) {
        repository { nameWithOwner url isPrivate }
        contributions(first: 50) {
          nodes {
            pullRequestReview {
              state submittedAt url
              pullRequest { number title }
            }
          }
        }
      }
    }
  }
}
""".strip()


class GitHubScanError(RuntimeError):
    pass


def _gh_available() -> str:
    p = shutil.which("gh")
    if not p:
        raise GitHubScanError("gh CLI not found; install with `brew install gh`")
    return p


def fetch_weekly_activity(
    login: str,
    week_start: date,
    week_end: date,
    *,
    timeout: int = 60,
) -> dict[str, ProjectActivity]:
    """Fetch a user's contributions and return `{canonical_url: ProjectActivity}`.

    `week_start` / `week_end` are inclusive. They get sent to GitHub as
    UTC midnight bounds.
    """
    gh = _gh_available()
    from_ts = datetime.combine(week_start, datetime.min.time()).replace(
        tzinfo=timezone.utc
    )
    to_ts = datetime.combine(week_end, datetime.max.time()).replace(
        tzinfo=timezone.utc
    )

    cmd = [
        gh,
        "api",
        "graphql",
        "-f",
        f"query={_QUERY}",
        "-F",
        f"login={login}",
        "-f",
        f"from={from_ts.isoformat()}",
        "-f",
        f"to={to_ts.isoformat()}",
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as e:
        raise GitHubScanError(f"gh graphql timeout after {timeout}s") from e

    if result.returncode != 0:
        raise GitHubScanError(
            f"gh graphql failed (exit {result.returncode}):\n{result.stderr}"
        )

    payload = json.loads(result.stdout)
    if "errors" in payload:
        raise GitHubScanError(f"GraphQL errors: {payload['errors']}")

    data = payload["data"]["user"]
    if data is None:
        raise GitHubScanError(f"GitHub user '{login}' not found")

    return _parse_contributions(data["contributionsCollection"])


def _parse_contributions(coll: dict[str, Any]) -> dict[str, ProjectActivity]:
    projects: dict[str, ProjectActivity] = {}

    def _ensure(repo: dict[str, Any]) -> ProjectActivity:
        url = repo["url"]
        c_url = canonical_url(url) or url
        if c_url not in projects:
            primary = (repo.get("primaryLanguage") or {}).get("name")
            projects[c_url] = ProjectActivity(
                canonical_url=c_url,
                name=repo["nameWithOwner"],
                github_url=url,
                is_private=repo.get("isPrivate", False),
                visibility=(
                    Visibility.PRIVATE if repo.get("isPrivate") else Visibility.PUBLIC
                ),
                primary_language=primary,
                sources=["github"],
            )
        return projects[c_url]

    # Commits — daily aggregates only (GraphQL doesn't return SHAs cheaply)
    for entry in coll.get("commitContributionsByRepository", []):
        proj = _ensure(entry["repository"])
        for node in entry["contributions"]["nodes"]:
            count = node.get("commitCount", 0)
            for _ in range(count):
                proj.commits.append(
                    CommitRecord(
                        sha="",  # GraphQL daily aggregate has no SHA
                        message="",
                        date=datetime.fromisoformat(node["occurredAt"]),
                    )
                )

    # PRs
    for entry in coll.get("pullRequestContributionsByRepository", []):
        proj = _ensure(entry["repository"])
        for node in entry["contributions"]["nodes"]:
            pr = node["pullRequest"]
            proj.pull_requests.append(
                PullRequestRecord(
                    number=pr["number"],
                    title=pr["title"],
                    state=pr["state"],
                    merged=pr.get("merged", False),
                    created_at=datetime.fromisoformat(pr["createdAt"]),
                    merged_at=(
                        datetime.fromisoformat(pr["mergedAt"])
                        if pr.get("mergedAt")
                        else None
                    ),
                    url=pr.get("url"),
                    additions=pr.get("additions"),
                    deletions=pr.get("deletions"),
                )
            )

    # Issues
    for entry in coll.get("issueContributionsByRepository", []):
        proj = _ensure(entry["repository"])
        for node in entry["contributions"]["nodes"]:
            iss = node["issue"]
            proj.issues.append(
                IssueRecord(
                    number=iss["number"],
                    title=iss["title"],
                    state=iss["state"],
                    created_at=datetime.fromisoformat(iss["createdAt"]),
                    closed_at=(
                        datetime.fromisoformat(iss["closedAt"])
                        if iss.get("closedAt")
                        else None
                    ),
                    url=iss.get("url"),
                )
            )

    # Reviews
    for entry in coll.get("pullRequestReviewContributionsByRepository", []):
        proj = _ensure(entry["repository"])
        for node in entry["contributions"]["nodes"]:
            rev = node["pullRequestReview"]
            pr = rev.get("pullRequest") or {}
            proj.reviews.append(
                ReviewRecord(
                    state=rev["state"],
                    submitted_at=datetime.fromisoformat(rev["submittedAt"]),
                    pr_number=pr.get("number"),
                    pr_title=pr.get("title"),
                    url=rev.get("url"),
                )
            )

    return projects
