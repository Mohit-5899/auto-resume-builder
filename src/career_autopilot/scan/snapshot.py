"""Atomic write of weekly activity snapshots to disk."""

from __future__ import annotations

import json
import os
import tempfile
from datetime import date, timedelta
from pathlib import Path

from career_autopilot.scan.models import WeeklyActivity

SCANS_DIR = Path.home() / ".career-autopilot" / "scans"


def iso_week_key(week_start: date) -> str:
    """Return e.g. '2026-W18' for the ISO week containing `week_start`."""
    iso_year, iso_week, _ = week_start.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


def week_bounds(reference: date) -> tuple[date, date]:
    """Return (Monday, Sunday) bounding the ISO week containing `reference`."""
    monday = reference - timedelta(days=reference.weekday())
    sunday = monday + timedelta(days=6)
    return monday, sunday


def snapshot_path(week_start: date, *, scans_dir: Path | None = None) -> Path:
    base = scans_dir or SCANS_DIR
    return base / f"{iso_week_key(week_start)}.json"


def save_snapshot(
    activity: WeeklyActivity,
    *,
    scans_dir: Path | None = None,
    overwrite: bool = False,
) -> Path:
    """Atomically write a snapshot. Refuses to overwrite by default.

    Returns the on-disk path. Also updates `latest.json` symlink.
    """
    base = scans_dir or SCANS_DIR
    base.mkdir(parents=True, exist_ok=True)

    path = snapshot_path(activity.week_start, scans_dir=base)
    if path.exists() and not overwrite:
        raise FileExistsError(
            f"Snapshot already exists at {path}. Pass overwrite=True or "
            f"rename the existing file."
        )

    data = activity.model_dump(mode="json", exclude_none=True)
    encoded = json.dumps(data, indent=2, ensure_ascii=False) + "\n"

    fd, tmp = tempfile.mkstemp(prefix=".snap.", suffix=".json.tmp", dir=base)
    try:
        with os.fdopen(fd, "w") as f:
            f.write(encoded)
        os.replace(tmp, path)
    except Exception:
        Path(tmp).unlink(missing_ok=True)
        raise

    # Update `latest.json` symlink (or copy on filesystems without symlinks)
    latest = base / "latest.json"
    try:
        if latest.is_symlink() or latest.exists():
            latest.unlink()
        latest.symlink_to(path.name)
    except OSError:
        # Filesystem doesn't support symlinks — fall back to a regular file.
        latest.write_text(encoded)

    return path


def load_snapshot(path: Path) -> WeeklyActivity:
    with path.open() as f:
        data = json.load(f)
    return WeeklyActivity.model_validate(data)
