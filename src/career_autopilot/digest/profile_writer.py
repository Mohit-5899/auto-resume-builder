"""Apply confirmed bullets to profile.json.

Each confirmed bullet becomes either:
  * A new entry in `profile.projects[]`, or
  * (future) Mapped to an existing `work[]` entry by project_canonical_url.

For v1 we keep it simple: every confirmed bullet creates / updates a
`projects[]` entry keyed by `name`. The bullet's text becomes the project
description (replacing prior); evidence is recorded in `x_autopilot`.
"""

from __future__ import annotations

import subprocess
from datetime import datetime, timezone
from pathlib import Path

from career_autopilot.data import load_profile, save_profile
from career_autopilot.data.schema import (
    BulletMeta,
    EvidenceKind,
    EvidenceRef,
    ItemAutopilot,
    Privacy,
    Profile,
    Project,
    Provenance,
)
from career_autopilot.llm.models import CandidateBullet


def append_bullets_to_profile(
    profile_path: Path,
    bullets: list[CandidateBullet],
    *,
    git_commit: bool = True,
) -> tuple[Profile, list[str]]:
    """Apply confirmed bullets and return (new_profile, names_added_or_updated)."""
    profile = load_profile(profile_path)
    touched: list[str] = []

    by_name = {p.name: p for p in profile.projects}

    def _match_existing(b: CandidateBullet) -> Project | None:
        """Find an existing project entry that matches this bullet's project.

        Matches in order of confidence:
          1. Exact name match (after stripping owner/ prefix)
          2. URL substring match against project.url
          3. Slug-in-name match (e.g. bullet 'auto-resume-builder' matches
             existing project named 'career-autopilot (auto-resume-builder)')
        """
        slug = (
            b.project_name.split("/", 1)[-1] if "/" in b.project_name else b.project_name
        ).lower()

        for proj in profile.projects:
            if proj.name == slug:
                return proj
            url = str(proj.url) if proj.url else ""
            if url and slug in url.lower():
                return proj
            if slug in proj.name.lower():
                return proj
        return None

    for b in bullets:
        # Use last segment of canonical URL as the project name (e.g.,
        # github.com/mohit-5899/foo → "foo"). Strip any leading owner.
        proj_name = (
            b.project_name.split("/", 1)[-1] if "/" in b.project_name else b.project_name
        )

        evidence_refs = [
            EvidenceRef(
                id=eid,
                kind=(
                    EvidenceKind.PR
                    if str(eid).startswith("PR#")
                    else EvidenceKind.COMMIT
                ),
                sha=str(eid) if not str(eid).startswith("PR#") else None,
                captured_at=datetime.now(timezone.utc),
            )
            for eid in b.evidence_ids
        ]
        meta = BulletMeta(
            evidence_ids=evidence_refs,
            source=Provenance.LLM_GENERATED,
            confidence=b.confidence,
            last_verified_at=datetime.now(timezone.utc),
            tags=b.tech,
            metric=b.metric,
        )

        existing = _match_existing(b) or by_name.get(proj_name)
        if existing is not None:
            existing.highlights.append(b.text)
            existing.x_autopilot.highlights_meta.append(meta)
            existing.x_autopilot.last_verified_at = datetime.now(timezone.utc)
        else:
            new_proj = Project(
                name=proj_name,
                description=b.text,
                highlights=[b.text],
                keywords=b.tech,
                x_autopilot=ItemAutopilot(
                    privacy=(
                        Privacy.PRIVATE if b.is_private_project else Privacy.PUBLIC
                    ),
                    source=Provenance.LLM_GENERATED,
                    last_verified_at=datetime.now(timezone.utc),
                    highlights_meta=[meta],
                ),
            )
            profile.projects.append(new_proj)
            by_name[proj_name] = new_proj

        touched.append(proj_name)

    save_profile(profile, profile_path)

    if git_commit:
        _git_commit_profile(profile_path, touched)

    return profile, touched


def _git_commit_profile(profile_path: Path, touched: list[str]) -> None:
    """Best-effort `git add` + `git commit` of the profile change.

    Silently no-ops if the path isn't inside a git repo or git is unavailable.
    """
    repo_dir = profile_path.parent
    summary = ", ".join(sorted(set(touched))[:5])
    msg = f"chore(profile): add bullets for {summary}"

    try:
        subprocess.run(
            ["git", "-C", str(repo_dir), "add", str(profile_path)],
            capture_output=True,
            timeout=10,
            check=True,
        )
        subprocess.run(
            ["git", "-C", str(repo_dir), "commit", "-m", msg],
            capture_output=True,
            timeout=10,
            check=True,
        )
    except (FileNotFoundError, subprocess.SubprocessError):
        pass
