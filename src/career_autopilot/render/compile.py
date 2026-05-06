"""Run tectonic on a rendered .tex string and return the PDF bytes."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

DEFAULT_CACHE_ROOT = Path.home() / ".career-autopilot" / "cache"


class LatexCompileError(RuntimeError):
    """Raised when tectonic returns non-zero or no PDF was produced."""

    def __init__(
        self,
        returncode: int,
        stdout: str,
        stderr: str,
        log: str,
        tex_path: Path | None = None,
    ) -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.log = log
        self.tex_path = tex_path
        tail = (stderr + "\n" + log).strip().splitlines()[-25:]
        super().__init__(
            f"tectonic exit {returncode}"
            f"{f' on {tex_path}' if tex_path else ''}\n  "
            + "\n  ".join(tail)
        )


@dataclass(frozen=True)
class CompileResult:
    pdf_bytes: bytes
    log: str
    cached: bool


def _find_tectonic() -> str:
    p = shutil.which("tectonic")
    if not p:
        raise LatexCompileError(
            -1,
            "",
            "tectonic binary not found on PATH. Run `brew install tectonic`.",
            "",
        )
    return p


def compile_tex(
    tex: str,
    *,
    cache_root: Path | None = None,
    timeout: int = 300,
    use_cache: bool = True,
) -> CompileResult:
    """Compile a LaTeX string to PDF bytes.

    Two-layer cache (only when `use_cache` and `cache_root` writable):
      1. tectonic font/package cache → `<cache_root>/tectonic`
      2. PDF output keyed on sha256(tex) → `<cache_root>/pdf/<sha>.pdf`
    """
    cache_root = cache_root or DEFAULT_CACHE_ROOT
    pdf_cache_dir = cache_root / "pdf"
    tectonic_cache_dir = cache_root / "tectonic"

    key = hashlib.sha256(tex.encode("utf-8")).hexdigest()
    pdf_path = pdf_cache_dir / f"{key}.pdf"

    if use_cache and pdf_path.exists():
        return CompileResult(pdf_bytes=pdf_path.read_bytes(), log="", cached=True)

    tectonic = _find_tectonic()

    with tempfile.TemporaryDirectory(prefix="career-autopilot-") as td:
        td_path = Path(td)
        tex_file = td_path / "resume.tex"
        tex_file.write_text(tex, encoding="utf-8")

        cmd = [
            tectonic,
            "-X",
            "compile",
            "--outdir",
            str(td_path),
            "--keep-logs",
            "-Z",
            "search-path=" + str(td_path),
            str(tex_file),
        ]

        env = os.environ.copy()
        if use_cache:
            tectonic_cache_dir.mkdir(parents=True, exist_ok=True)
            env["TECTONIC_CACHE_DIR"] = str(tectonic_cache_dir)

        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                env=env,
                check=False,
            )
        except subprocess.TimeoutExpired as e:
            raise LatexCompileError(
                -1,
                e.stdout or "",
                "compile timeout",
                "",
                tex_file,
            ) from e

        log_path = td_path / "resume.log"
        log = log_path.read_text(errors="replace") if log_path.exists() else ""
        pdf_out = td_path / "resume.pdf"

        if proc.returncode != 0 or not pdf_out.exists():
            raise LatexCompileError(
                proc.returncode, proc.stdout, proc.stderr, log, tex_file
            )

        pdf_bytes = pdf_out.read_bytes()

        if use_cache:
            pdf_cache_dir.mkdir(parents=True, exist_ok=True)
            pdf_path.write_bytes(pdf_bytes)

        return CompileResult(pdf_bytes=pdf_bytes, log=log, cached=False)
