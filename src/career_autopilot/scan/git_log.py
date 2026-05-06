"""Parse `git log` output into CommitRecord objects.

We deliberately don't enable `--name-only` here. It tangles output (file
lists interleave with custom record separators in painful ways), and for
v1 the LLM only needs commit messages + dates + author. File tracking
is a candidate for M3.1 enrichment if the LLM benefits from it.
"""

from __future__ import annotations

import subprocess
from datetime import datetime
from pathlib import Path

from career_autopilot.scan.models import CommitRecord

_FS = "\x1f"  # field separator (Unit Separator)
_PRETTY_FMT = f"%H{_FS}%aI{_FS}%ae{_FS}%an{_FS}%s"


def scan_local_repo(
    repo_path: Path,
    *,
    since: str,
    until: str,
    author_emails: list[str] | None = None,
) -> list[CommitRecord]:
    """Return commits in `repo_path` between `since` and `until` (ISO 8601)."""
    cmd = [
        "git",
        "-C",
        str(repo_path),
        "log",
        f"--since={since}",
        f"--until={until}",
        "--all",
        "--no-merges",
        f"--pretty=format:{_PRETTY_FMT}",
    ]
    for email in author_emails or []:
        cmd.append(f"--author={email}")

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return []

    if result.returncode != 0:
        return []

    return _parse(result.stdout)


def _parse(raw: str) -> list[CommitRecord]:
    """One commit per line: SHA<FS>aIso<FS>email<FS>name<FS>subject."""
    if not raw.strip():
        return []

    commits: list[CommitRecord] = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue

        parts = line.split(_FS)
        if len(parts) < 5:
            continue
        sha, iso_date, email, name, subject = parts[:5]

        try:
            dt = datetime.fromisoformat(iso_date)
        except ValueError:
            continue

        commits.append(
            CommitRecord(
                sha=sha,
                message=subject,
                author_email=email or None,
                author_name=name or None,
                date=dt,
            )
        )

    return commits
