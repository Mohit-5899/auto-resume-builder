"""Smoke tests for the package skeleton."""

from __future__ import annotations

from typer.testing import CliRunner

from career_autopilot import __version__
from career_autopilot.cli import app


def test_version_constant() -> None:
    assert __version__ == "0.1.0"


def test_version_command() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert "0.1.0" in result.stdout


def test_doctor_command_runs() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
