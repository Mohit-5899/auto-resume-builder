"""Deep GitHub corpus — pulls every repo on the user's account, ranks by
recency × signal, fetches READMEs for the top N. Feeds the rewrite LLM
the *full* picture, not just the local opted-in slice.
"""

from __future__ import annotations

import base64
import json
import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class GitHubRepoMeta:
    name: str
    full_name: str
    description: str
    primary_language: str | None
    stars: int
    pushed_at: str
    is_private: bool
    is_fork: bool
    is_archived: bool
    topics: list[str]
    readme_excerpt: str | None = None


def _gh() -> str:
    p = shutil.which("gh")
    if not p:
        raise RuntimeError("gh CLI not found")
    return p


def list_repos(login: str, *, max_repos: int = 200) -> list[GitHubRepoMeta]:
    """Fetch metadata for every repo owned by `login`.

    Excludes archived and forks by default. Returns sorted by `pushedAt` desc.
    """
    gh = _gh()
    fields = ",".join(
        [
            "name",
            "nameWithOwner",
            "description",
            "primaryLanguage",
            "stargazerCount",
            "pushedAt",
            "isPrivate",
            "isFork",
            "isArchived",
            "repositoryTopics",
        ]
    )

    proc = subprocess.run(
        [
            gh,
            "repo",
            "list",
            login,
            "--limit",
            str(max_repos),
            "--no-archived",
            "--source",  # excludes forks
            "--json",
            fields,
        ],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"gh repo list failed: {proc.stderr}")

    raw = json.loads(proc.stdout)
    repos: list[GitHubRepoMeta] = []
    for r in raw:
        repos.append(
            GitHubRepoMeta(
                name=r["name"],
                full_name=r["nameWithOwner"],
                description=(r.get("description") or "").strip(),
                primary_language=(r.get("primaryLanguage") or {}).get("name"),
                stars=r.get("stargazerCount", 0),
                pushed_at=r.get("pushedAt") or "",
                is_private=r.get("isPrivate", False),
                is_fork=r.get("isFork", False),
                is_archived=r.get("isArchived", False),
                topics=[t.get("name") for t in (r.get("repositoryTopics") or []) if t.get("name")],
            )
        )

    repos.sort(key=lambda r: r.pushed_at, reverse=True)
    return repos


def rank_repos(repos: list[GitHubRepoMeta]) -> list[GitHubRepoMeta]:
    """Rank by recency × stars × description-presence. Filters out junk."""
    now_ts = datetime.now().timestamp()

    def score(r: GitHubRepoMeta) -> float:
        if r.is_fork or r.is_archived:
            return -1.0
        # recency: 1.0 if pushed today, decays exponentially over 18 months
        try:
            pushed = datetime.fromisoformat(r.pushed_at.replace("Z", "+00:00")).timestamp()
            age_days = (now_ts - pushed) / 86400
        except Exception:
            age_days = 1000
        recency = max(0.0, 1.0 - (age_days / 540))  # 18 months
        return recency * 4 + (r.stars * 0.3) + (1 if r.description else 0)

    ranked = [(score(r), r) for r in repos]
    ranked.sort(key=lambda x: x[0], reverse=True)
    return [r for s, r in ranked if s > 0]


def fetch_readme_excerpt(full_name: str, *, max_chars: int = 1200) -> str | None:
    """Pull the README for a repo. Returns None on 404 / no README."""
    gh = _gh()
    proc = subprocess.run(
        [gh, "api", f"repos/{full_name}/readme"],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    if proc.returncode != 0:
        return None
    try:
        payload = json.loads(proc.stdout)
        content = payload.get("content", "")
        decoded = base64.b64decode(content).decode("utf-8", errors="replace")
    except Exception:
        return None
    return decoded.strip()[:max_chars]


def gather_github_corpus(
    login: str,
    *,
    top_n: int = 30,
    fetch_readmes: bool = True,
) -> dict:
    """Aggregate the top-N most-relevant repos with metadata + README excerpts.

    `top_n` caps the README fetch (each is one API call). 30 is a good balance
    between context coverage and request budget.
    """
    repos = list_repos(login)
    ranked = rank_repos(repos)[:top_n]

    if fetch_readmes:
        for i, r in enumerate(ranked):
            excerpt = fetch_readme_excerpt(r.full_name)
            if excerpt:
                ranked[i] = GitHubRepoMeta(
                    name=r.name,
                    full_name=r.full_name,
                    description=r.description,
                    primary_language=r.primary_language,
                    stars=r.stars,
                    pushed_at=r.pushed_at,
                    is_private=r.is_private,
                    is_fork=r.is_fork,
                    is_archived=r.is_archived,
                    topics=list(r.topics),
                    readme_excerpt=excerpt,
                )

    return {
        "github_login": login,
        "total_repos": len(repos),
        "ranked_count": len(ranked),
        "repos": [
            {
                "name": r.name,
                "full_name": r.full_name,
                "description": r.description,
                "primary_language": r.primary_language,
                "stars": r.stars,
                "pushed_at": r.pushed_at[:10],
                "private": r.is_private,
                "topics": r.topics,
                "readme": r.readme_excerpt,
            }
            for r in ranked
        ],
    }
