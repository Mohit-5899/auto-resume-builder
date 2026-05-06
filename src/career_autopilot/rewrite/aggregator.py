"""Collect every signal we have about the user's recent activity for the rewrite prompt."""

from __future__ import annotations

import json
from pathlib import Path

from career_autopilot.scan import load_snapshot
from career_autopilot.scan.discover import canonical_url, discover_repos, get_remote_url
from career_autopilot.scan.privacy import load_privacy_config

SCANS_DIR = Path.home() / ".career-autopilot" / "scans"


def gather_activity_corpus(coding_root: Path | None = None) -> dict:
    """Aggregate weekly snapshots + opted-in repo READMEs into one prompt-ready dict.

    The output is intentionally compact — we want the rewrite LLM to see signal,
    not noise. README excerpts are capped at 1500 chars per repo.
    """
    coding_root = coding_root or (Path.home() / "Coding")

    # 1. All weekly snapshots — chronologically sorted
    snapshots: list[dict] = []
    if SCANS_DIR.exists():
        for path in sorted(SCANS_DIR.glob("20*-W*.json")):
            try:
                snap = load_snapshot(path)
            except Exception:
                continue
            snapshots.append(
                {
                    "iso_week": snap.iso_week,
                    "totals": snap.totals,
                    "projects": [
                        {
                            "name": p.name,
                            "tags": list(p.tags),
                            "primary_language": p.primary_language,
                            "commit_count": len(p.commits),
                            "pr_count": len(p.pull_requests),
                            "commit_subjects": [c.message for c in p.commits if c.message][:25],
                        }
                        for p in snap.projects
                    ],
                }
            )

    # 2. README excerpts for every opted-in local repo
    readmes: list[dict] = []
    for repo in discover_repos(coding_root):
        cfg, err = load_privacy_config(repo)
        if err or not cfg.include:
            continue
        readme = _read_readme(repo)
        if not readme:
            continue
        remote = get_remote_url(repo)
        c_url = canonical_url(remote) or f"local:{repo.name}"
        readmes.append(
            {
                "name": repo.name,
                "canonical_url": c_url,
                "tags": list(cfg.tags),
                "visibility": cfg.visibility.value,
                "readme_excerpt": readme[:1500],
            }
        )

    return {
        "weekly_snapshots": snapshots[-12:],  # last 12 weeks max
        "active_repos": readmes,
    }


def gather_full_corpus(
    coding_root: Path | None = None,
    *,
    github_login: str | None = None,
    deep_github: bool = False,
    top_n_repos: int = 30,
) -> dict:
    """Activity corpus + (optionally) full GitHub corpus across all repos."""
    base = gather_activity_corpus(coding_root=coding_root)
    if not deep_github or not github_login:
        return base

    # Lazy import — keeps the deep loader optional.
    from career_autopilot.rewrite.github_corpus import gather_github_corpus

    try:
        gh_data = gather_github_corpus(github_login, top_n=top_n_repos)
        base["github"] = gh_data
    except Exception as e:
        base["github_error"] = str(e)

    return base


def _read_readme(repo_path: Path) -> str | None:
    for name in ("README.md", "readme.md", "README.MD", "README.rst", "README.txt"):
        p = repo_path / name
        if p.exists():
            try:
                text = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            return _strip_frontmatter(text).strip()
    return None


def _strip_frontmatter(text: str) -> str:
    """Strip YAML frontmatter if present."""
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[end + 5 :]
    return text


def summarize_corpus(corpus: dict) -> str:
    """Compact human-readable summary of how much signal we have."""
    weeks = len(corpus.get("weekly_snapshots", []))
    repos = len(corpus.get("active_repos", []))
    total_commits = sum(
        sum(p.get("commit_count", 0) for p in snap.get("projects", []))
        for snap in corpus.get("weekly_snapshots", [])
    )
    parts = [
        f"{weeks} weeks of snapshots",
        f"{repos} opted-in repos",
        f"{total_commits} commits seen",
    ]
    gh = corpus.get("github")
    if gh:
        parts.append(
            f"{gh.get('ranked_count', 0)} GitHub repos ({gh.get('total_repos', 0)} total)"
        )
    return " · ".join(parts)


def serialize_for_prompt(corpus: dict) -> str:
    """Render the corpus as compact JSON suitable for an LLM prompt."""
    return json.dumps(corpus, ensure_ascii=False, indent=None, separators=(",", ":"))
