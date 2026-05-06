"""Tests for the scheduler package — plist generation, install/uninstall (mocked)."""

from __future__ import annotations

import plistlib
from pathlib import Path
from unittest.mock import MagicMock, patch

from career_autopilot.scheduler.launchd import (
    LABEL,
    build_plist,
    install,
    status,
    uninstall,
)


class TestBuildPlist:
    def test_label_present(self) -> None:
        spec = build_plist(python_bin="/fake/python")
        assert spec["Label"] == LABEL

    def test_python_bin_used(self) -> None:
        spec = build_plist(python_bin="/fake/python")
        assert spec["ProgramArguments"][0] == "/fake/python"
        assert "career_autopilot.scheduler.weekly" in spec["ProgramArguments"]

    def test_sunday_9am_schedule(self) -> None:
        spec = build_plist()
        sched = spec["StartCalendarInterval"]
        assert sched["Weekday"] == 0
        assert sched["Hour"] == 9
        assert sched["Minute"] == 0

    def test_run_at_load_disabled(self) -> None:
        spec = build_plist()
        assert spec["RunAtLoad"] is False

    def test_log_paths_set(self) -> None:
        spec = build_plist()
        assert "stdout.log" in spec["StandardOutPath"]
        assert "stderr.log" in spec["StandardErrorPath"]

    def test_plist_serializes_round_trip(self, tmp_path: Path) -> None:
        spec = build_plist(python_bin="/fake/python")
        path = tmp_path / "test.plist"
        with path.open("wb") as f:
            plistlib.dump(spec, f)
        with path.open("rb") as f:
            loaded = plistlib.load(f)
        assert loaded["Label"] == LABEL
        assert loaded["StartCalendarInterval"]["Weekday"] == 0


class TestInstallUninstall:
    def test_install_writes_plist(self, tmp_path: Path) -> None:
        plist_path = tmp_path / "test.plist"

        with patch(
            "career_autopilot.scheduler.launchd.subprocess.run",
            return_value=MagicMock(returncode=0, stdout="", stderr=""),
        ):
            result_path = install(
                python_bin="/fake/python",
                plist_path=plist_path,
            )

        assert result_path == plist_path
        assert plist_path.exists()
        with plist_path.open("rb") as f:
            spec = plistlib.load(f)
        assert spec["Label"] == LABEL

    def test_install_calls_bootstrap(self, tmp_path: Path) -> None:
        plist_path = tmp_path / "test.plist"

        with patch(
            "career_autopilot.scheduler.launchd.subprocess.run",
            return_value=MagicMock(returncode=0, stdout="", stderr=""),
        ) as mock_run:
            install(python_bin="/fake/python", plist_path=plist_path)

        cmds = [tuple(c.args[0][:2]) for c in mock_run.call_args_list]
        assert ("launchctl", "bootout") in cmds
        assert ("launchctl", "bootstrap") in cmds

    def test_uninstall_removes_plist(self, tmp_path: Path) -> None:
        plist_path = tmp_path / "test.plist"
        plist_path.write_text("dummy")
        assert plist_path.exists()

        with patch(
            "career_autopilot.scheduler.launchd.subprocess.run",
            return_value=MagicMock(returncode=0, stdout="", stderr=""),
        ):
            uninstall(plist_path=plist_path)

        assert not plist_path.exists()

    def test_uninstall_handles_missing_plist(self, tmp_path: Path) -> None:
        plist_path = tmp_path / "absent.plist"
        with patch(
            "career_autopilot.scheduler.launchd.subprocess.run",
            return_value=MagicMock(returncode=0, stdout="", stderr=""),
        ):
            uninstall(plist_path=plist_path)  # should not raise


class TestStatus:
    def test_loaded_state_parsed(self, tmp_path: Path) -> None:
        plist_path = tmp_path / "x.plist"
        plist_path.write_text("dummy")
        fake_output = """
service = {
    last exit code = 0
    pid = 12345
}
"""
        with patch(
            "career_autopilot.scheduler.launchd.subprocess.run",
            return_value=MagicMock(
                returncode=0, stdout=fake_output, stderr=""
            ),
        ):
            s = status(plist_path=plist_path)

        assert s.plist_exists is True
        assert s.loaded is True
        assert s.last_exit_code == 0
        assert s.pid == 12345

    def test_not_loaded(self, tmp_path: Path) -> None:
        plist_path = tmp_path / "x.plist"
        with patch(
            "career_autopilot.scheduler.launchd.subprocess.run",
            return_value=MagicMock(
                returncode=113, stdout="", stderr="Could not find service"
            ),
        ):
            s = status(plist_path=plist_path)
        assert s.loaded is False
        assert s.plist_exists is False
