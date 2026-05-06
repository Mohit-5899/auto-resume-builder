"""Per-repo `.career-autopilot.yaml` privacy config parser.

Default policy: opt-IN. A repo without `.career-autopilot.yaml` (or with
`include: false`) is silently excluded from snapshots.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from career_autopilot.scan.models import PrivacyConfig

CONFIG_FILENAME = ".career-autopilot.yaml"


def load_privacy_config(repo_path: Path) -> tuple[PrivacyConfig, str | None]:
    """Read `<repo>/.career-autopilot.yaml`.

    Returns:
        (config, error_or_none).  When the file is missing or malformed, the
        config defaults to `include=False` and the second tuple element holds
        a human-readable reason for audit logging.
    """
    config_path = repo_path / CONFIG_FILENAME
    if not config_path.exists():
        return PrivacyConfig(), f"no {CONFIG_FILENAME}"

    try:
        with config_path.open() as f:
            data = yaml.safe_load(f) or {}
    except yaml.YAMLError as e:
        return PrivacyConfig(), f"malformed {CONFIG_FILENAME}: {e}"

    if not isinstance(data, dict):
        return PrivacyConfig(), f"{CONFIG_FILENAME} root must be a mapping"

    try:
        cfg = PrivacyConfig.model_validate(data)
    except Exception as e:
        return PrivacyConfig(), f"invalid {CONFIG_FILENAME}: {e}"

    return cfg, None
