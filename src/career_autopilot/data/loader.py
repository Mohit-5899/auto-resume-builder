"""Load and save profile.json with validation against the JSON Resume schema."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from jsonschema import Draft7Validator

from career_autopilot.data.schema import Profile

_SCHEMAS_DIR = Path(__file__).resolve().parents[3] / "data" / "schemas"
_JSONRESUME_SCHEMA = _SCHEMAS_DIR / "jsonresume.schema.json"


def _load_jsonresume_validator() -> Draft7Validator:
    with _JSONRESUME_SCHEMA.open() as f:
        return Draft7Validator(json.load(f))


def validate_profile(data: dict) -> list[str]:
    """Validate a profile dict against the upstream JSON Resume schema.

    `x_autopilot` keys are tolerated because the schema declares
    additionalProperties: true. Returns a list of human-readable error strings;
    empty list means valid.
    """
    validator = _load_jsonresume_validator()
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.path))
    return [f"{'/'.join(map(str, e.path)) or '<root>'}: {e.message}" for e in errors]


def load_profile(path: str | Path) -> Profile:
    """Read profile.json from disk, validate against JSON Resume schema, and parse to Profile."""
    p = Path(path)
    with p.open() as f:
        data = json.load(f)

    errors = validate_profile(data)
    if errors:
        msg = "\n  ".join(errors[:5])
        raise ValueError(f"Profile failed JSON Resume schema validation:\n  {msg}")

    return Profile.model_validate(data)


def save_profile(profile: Profile, path: str | Path) -> None:
    """Atomically write a Profile to JSON. Uses temp file + os.rename for crash-safety."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)

    data = profile.model_dump(mode="json", by_alias=True, exclude_none=True)
    encoded = json.dumps(data, indent=2, ensure_ascii=False) + "\n"

    fd, tmp = tempfile.mkstemp(prefix=".profile.", suffix=".json.tmp", dir=p.parent)
    try:
        with os.fdopen(fd, "w") as f:
            f.write(encoded)
        os.replace(tmp, p)
    except Exception:
        Path(tmp).unlink(missing_ok=True)
        raise
