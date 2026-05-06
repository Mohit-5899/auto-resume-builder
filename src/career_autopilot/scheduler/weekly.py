"""Sunday weekly entry point — fired by launchd at 9 AM.

Pipeline:
  1. Check idempotency marker (skip if this ISO week already done)
  2. scan_week — produces a snapshot
  3. generate_proposals + verify — produces candidate bullets
  4. Telegram digest — interactive checklist; user taps Save/Skip
  5. Mark week done

Run manually:
  uv run python -m career_autopilot.scheduler.weekly [--week YYYY-MM-DD]
"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import date, datetime
from pathlib import Path

from dotenv import load_dotenv

STATE_DIR = Path.home() / ".career-autopilot" / "state"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("career-autopilot.weekly")


def _marker(iso_week: str) -> Path:
    return STATE_DIR / f"{iso_week}.done"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Weekly digest entry point.")
    parser.add_argument(
        "--week", help="ISO date inside target week (YYYY-MM-DD). Default: previous full week."
    )
    parser.add_argument(
        "--profile",
        default="data/profile.example.json",
        help="Path to profile.json (relative to working dir).",
    )
    parser.add_argument(
        "--coding-root",
        default=str(Path.home() / "Coding"),
        help="Root directory containing local repos.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Run even if the week's marker file exists.",
    )
    parser.add_argument(
        "--no-digest",
        action="store_true",
        help="Skip the Telegram step (useful for offline test runs).",
    )
    args = parser.parse_args(argv)

    load_dotenv()
    STATE_DIR.mkdir(parents=True, exist_ok=True)

    # Lazy imports so the parser stays cheap.
    from career_autopilot.llm import (
        generate_proposals,
        save_proposals,
        verify_proposals,
    )
    from career_autopilot.scan import (
        default_week,
        save_snapshot,
        scan_week,
        week_bounds,
    )

    if args.week:
        ws, we = week_bounds(date.fromisoformat(args.week))
    else:
        ws, we = default_week()

    iso = f"{ws.isocalendar()[0]}-W{ws.isocalendar()[1]:02d}"
    marker = _marker(iso)

    if marker.exists() and not args.force:
        log.info("Week %s already done at %s — exiting.", iso, marker.read_text().strip())
        return 0

    log.info("Starting weekly run for %s (%s → %s)", iso, ws, we)

    # 1. Scan
    activity = scan_week(
        week_start=ws,
        week_end=we,
        coding_root=Path(args.coding_root),
        github_user=__import__("os").environ.get("GITHUB_USER", "Mohit-5899"),
    )
    snap_path = save_snapshot(activity, overwrite=True)
    log.info(
        "Scan: %d projects, %d commits, %d excluded",
        activity.totals.get("projects", 0),
        activity.totals.get("commits", 0),
        activity.totals.get("excluded", 0),
    )

    # 2. LLM bullet generation + verify
    proposals = generate_proposals(activity, snapshot_path=snap_path)
    if proposals.bullets:
        proj_lookup = {p.canonical_url: p for p in activity.projects}
        verified = verify_proposals(proposals.bullets, proj_lookup)
        proposals = proposals.model_copy(update={"bullets": verified})
    save_proposals(proposals)
    log.info("Generated %d candidate bullets", len(proposals.bullets))

    # 3. Telegram digest (blocks until user responds or 30-min timeout)
    if args.no_digest:
        log.info("--no-digest: skipping Telegram step.")
    else:
        from career_autopilot.digest.telegram_bot import run_digest

        try:
            result = run_digest(
                proposals,
                Path(args.profile),
            )
            log.info(
                "Digest result: saved=%d skipped=%s timed_out=%s",
                result.saved,
                result.skipped,
                result.timed_out,
            )
        except Exception as e:  # noqa: BLE001
            log.exception("Digest failed: %s", e)

    # 4. Mark done
    marker.write_text(datetime.now().isoformat() + "\n")
    log.info("Marked %s done.", iso)
    return 0


if __name__ == "__main__":
    sys.exit(main())
