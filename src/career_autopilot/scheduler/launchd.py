"""macOS LaunchAgent installer for the Sunday weekly digest.

Why launchd > cron on macOS:
  * cron silently skips runs when the laptop is asleep at trigger time.
  * launchd coalesces missed runs and fires once on next wake.
  * launchd handles env, working dir, logging, supervision natively.

Modern API (post-Catalina):
  * `launchctl bootstrap gui/<uid> <plist>`  (replaces deprecated `load`)
  * `launchctl bootout    gui/<uid>/<label>` (replaces `unload`)
  * `launchctl kickstart -k gui/<uid>/<label>` to fire-now for testing
"""

from __future__ import annotations

import os
import plistlib
import subprocess
from dataclasses import dataclass
from pathlib import Path

LABEL = "com.mohit.career-autopilot"
PLIST_PATH = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
LOG_DIR = Path.home() / ".career-autopilot" / "logs"


@dataclass(frozen=True)
class CronStatus:
    plist_exists: bool
    plist_path: Path
    label: str
    loaded: bool
    last_exit_code: int | None
    pid: int | None


def _domain() -> str:
    return f"gui/{os.getuid()}"


def _label_target() -> str:
    return f"{_domain()}/{LABEL}"


def _python_bin() -> str:
    """Return the path to the venv's Python interpreter."""
    import sys

    return sys.executable


def build_plist(*, python_bin: str | None = None) -> dict:
    """Generate the plist dict. Pure function — used by tests."""
    return {
        "Label": LABEL,
        "ProgramArguments": [
            python_bin or _python_bin(),
            "-m",
            "career_autopilot.scheduler.weekly",
        ],
        "StartCalendarInterval": {
            "Weekday": 0,  # 0 or 7 = Sunday
            "Hour": 9,
            "Minute": 0,
        },
        "RunAtLoad": False,
        "StandardOutPath": str(LOG_DIR / "stdout.log"),
        "StandardErrorPath": str(LOG_DIR / "stderr.log"),
        "EnvironmentVariables": {
            "PATH": "/usr/local/bin:/usr/bin:/bin:/opt/homebrew/bin:" + os.environ.get("PATH", ""),
        },
        "WorkingDirectory": str(Path.cwd()),
        "ProcessType": "Background",
    }


def install(
    *,
    python_bin: str | None = None,
    plist_path: Path | None = None,
) -> Path:
    """Write the plist and bootstrap the launchd agent (idempotent)."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    target = plist_path or PLIST_PATH
    target.parent.mkdir(parents=True, exist_ok=True)

    spec = build_plist(python_bin=python_bin)
    with target.open("wb") as f:
        plistlib.dump(spec, f)
    target.chmod(0o644)

    # Bootout any existing agent (ignore failure — it may not be loaded)
    subprocess.run(
        ["launchctl", "bootout", _label_target()],
        capture_output=True,
        check=False,
    )
    subprocess.run(
        ["launchctl", "bootstrap", _domain(), str(target)],
        capture_output=True,
        text=True,
        check=True,
    )
    subprocess.run(
        ["launchctl", "enable", _label_target()],
        capture_output=True,
        check=False,
    )
    return target


def uninstall(*, plist_path: Path | None = None) -> None:
    """Bootout + remove the plist."""
    target = plist_path or PLIST_PATH
    subprocess.run(
        ["launchctl", "bootout", _label_target()],
        capture_output=True,
        check=False,
    )
    if target.exists():
        target.unlink()


def run_now() -> None:
    """Fire the agent immediately for testing (skips Sunday wait)."""
    subprocess.run(
        ["launchctl", "kickstart", "-k", _label_target()],
        capture_output=True,
        check=True,
    )


def status(*, plist_path: Path | None = None) -> CronStatus:
    """Return current state of the agent."""
    target = plist_path or PLIST_PATH
    plist_exists = target.exists()

    result = subprocess.run(
        ["launchctl", "print", _label_target()],
        capture_output=True,
        text=True,
        check=False,
    )

    loaded = result.returncode == 0
    last_exit: int | None = None
    pid: int | None = None

    for line in result.stdout.splitlines():
        line = line.strip()
        if line.startswith("last exit code"):
            try:
                last_exit = int(line.split("=")[-1].strip())
            except ValueError:
                pass
        elif line.startswith("pid"):
            try:
                pid = int(line.split("=")[-1].strip())
            except ValueError:
                pass

    return CronStatus(
        plist_exists=plist_exists,
        plist_path=target,
        label=LABEL,
        loaded=loaded,
        last_exit_code=last_exit,
        pid=pid,
    )
