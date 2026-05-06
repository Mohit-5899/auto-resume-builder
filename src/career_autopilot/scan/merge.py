"""Merge per-repo activity from local + GitHub + WakaTime sources by canonical URL."""

from __future__ import annotations

from career_autopilot.scan.models import ProjectActivity, Visibility


def merge_activity(
    github_projects: dict[str, ProjectActivity],
    local_projects: dict[str, ProjectActivity],
) -> dict[str, ProjectActivity]:
    """Merge GitHub and local results into one keyed-by-canonical-URL dict.

    Local commits supersede GitHub's daily aggregates (richer: SHAs + files).
    """
    merged: dict[str, ProjectActivity] = {}

    for url, proj in github_projects.items():
        merged[url] = proj

    for url, local in local_projects.items():
        existing = merged.get(url)
        if existing is None:
            merged[url] = local
            continue

        # Replace GitHub's empty-SHA daily aggregates with real local commits.
        merged[url] = existing.model_copy(
            update={
                "commits": local.commits,
                "local_path": local.local_path,
                "sources": sorted(set(existing.sources + local.sources)),
                "tags": sorted(set(existing.tags + local.tags)),
            }
        )

    return merged


def attach_wakatime(
    projects: dict[str, ProjectActivity],
    wakatime_seconds: dict[str, float],
) -> dict[str, ProjectActivity]:
    """Attach WakaTime seconds to projects by fuzzy name match."""
    if not wakatime_seconds:
        return projects

    out: dict[str, ProjectActivity] = {}
    for url, proj in projects.items():
        # WakaTime project names are usually the repo basename, lower-cased.
        candidates = {
            proj.name.lower(),
            proj.name.split("/")[-1].lower(),
            url.split("/")[-1].lower(),
        }
        seconds: float | None = None
        for cand in candidates:
            if cand in wakatime_seconds:
                seconds = wakatime_seconds[cand]
                break
        out[url] = proj.model_copy(update={"wakatime_seconds": seconds})
    return out


def apply_privacy(
    projects: dict[str, ProjectActivity],
    privacy_lookup: dict[str, tuple[bool, Visibility, list[str], str | None]],
) -> tuple[dict[str, ProjectActivity], list[tuple[str, str, str]]]:
    """Apply privacy decisions to merged projects.

    Args:
        projects: merged project dict
        privacy_lookup: {canonical_url: (include, visibility, tags, exclusion_reason)}

    Returns:
        (kept_projects, excluded_audit_entries)
    """
    kept: dict[str, ProjectActivity] = {}
    excluded: list[tuple[str, str, str]] = []  # (url, name, reason)

    for url, proj in projects.items():
        decision = privacy_lookup.get(url)
        if decision is None:
            # No local checkout: opt-IN means GitHub-only repos are excluded too
            excluded.append(
                (url, proj.name, "no .career-autopilot.yaml (no local checkout)")
            )
            continue

        include, visibility, tags, reason = decision
        if not include:
            excluded.append(
                (url, proj.name, reason or "include: false in .career-autopilot.yaml")
            )
            continue

        kept[url] = proj.model_copy(
            update={
                "visibility": visibility,
                "tags": sorted(set(proj.tags + tags)),
            }
        )

    return kept, excluded
