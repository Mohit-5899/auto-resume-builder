"""Discover local git repos under a root directory."""

from __future__ import annotations

import subprocess
from pathlib import Path

# Subdirs we never descend into; node_modules / venvs are notorious noise sources.
_PRUNE_NAMES = {
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "dist",
    "build",
    ".next",
    "target",
    ".terraform",
}


def discover_repos(root: Path) -> list[Path]:
    """Return absolute paths to every git repo (containing .git/) under `root`.

    Uses Python `os.walk` with manual pruning so we never descend into
    `node_modules` etc. — much faster than naive `find` for big project trees.
    """
    if not root.exists() or not root.is_dir():
        return []

    repos: list[Path] = []
    import os

    for current, dirs, _files in os.walk(root, followlinks=False):
        # Modify dirs in-place to prune the walk
        if ".git" in dirs:
            repos.append(Path(current).resolve())
            dirs.clear()  # don't descend into a repo's subdirs
            continue
        dirs[:] = [d for d in dirs if d not in _PRUNE_NAMES and not d.startswith(".")]

    return sorted(repos)


def get_remote_url(repo: Path, remote: str = "origin") -> str | None:
    """Return the URL of `origin` (or specified remote), or None if missing."""
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), "remote", "get-url", remote],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None

    if result.returncode != 0:
        return None
    return result.stdout.strip() or None


def canonical_url(remote_url: str | None) -> str | None:
    """Normalize a git remote URL to `github.com/owner/repo` style.

    Examples:
        https://github.com/Mohit-5899/foo.git → github.com/mohit-5899/foo
        git@github.com:Mohit-5899/foo.git     → github.com/mohit-5899/foo
        ssh://git@github.com/Mohit-5899/foo   → github.com/mohit-5899/foo
    """
    if not remote_url:
        return None

    s = remote_url.strip()

    # SSH form: git@host:owner/repo
    if "@" in s and ":" in s and not s.startswith(("http", "ssh")):
        s = s.split("@", 1)[1]
        host, _, path = s.partition(":")
        s = f"{host}/{path}"
    else:
        # Strip scheme
        for proto in ("https://", "http://", "ssh://", "git://"):
            if s.startswith(proto):
                s = s[len(proto) :]
                break
        # Strip user@ if present
        if "@" in s.split("/", 1)[0]:
            s = s.split("@", 1)[1]

    # Strip .git suffix and trailing slash
    if s.endswith(".git"):
        s = s[:-4]
    s = s.rstrip("/")

    return s.lower() or None
