"""CLI entry point for career-autopilot."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from career_autopilot import __version__

app = typer.Typer(
    name="career-autopilot",
    help="Personal career autopilot. Auto-updates resume + portfolio from your coding activity.",
    no_args_is_help=True,
)
console = Console()


@app.command()
def version() -> None:
    """Print the installed version."""
    console.print(f"career-autopilot [bold cyan]{__version__}[/]")


@app.command()
def doctor() -> None:
    """Check that required tools are installed and configured."""
    import shutil
    from pathlib import Path

    checks: list[tuple[str, bool, str]] = []

    for tool in ("gh", "git", "tectonic", "tokei", "wakatime-cli"):
        found = shutil.which(tool)
        checks.append((tool, found is not None, found or "not found"))

    runtime_dir = Path.home() / ".career-autopilot"
    checks.append(("~/.career-autopilot/", runtime_dir.exists(), str(runtime_dir)))

    for name, ok, detail in checks:
        mark = "[green]OK[/]" if ok else "[red]MISSING[/]"
        console.print(f"  {mark}  {name:<24} {detail}")

    missing = [n for n, ok, _ in checks if not ok]
    if missing:
        console.print(
            f"\n[yellow]Missing:[/] {', '.join(missing)}. "
            "Run [cyan]./scripts/install.sh[/] to install system tools."
        )


@app.command()
def validate(
    path: Path = typer.Argument(
        Path("data/profile.example.json"),
        help="Path to a profile.json file to validate.",
        exists=True,
        readable=True,
    ),
) -> None:
    """Validate a profile.json against the JSON Resume schema + our extensions."""
    from career_autopilot.data import load_profile

    try:
        profile = load_profile(path)
    except ValueError as e:
        console.print(f"[red]✗ Invalid:[/] {e}")
        raise typer.Exit(1) from None

    console.print(f"[green]✓ Valid[/] — {path}")
    console.print(f"  name:     [bold]{profile.basics.name}[/]")
    console.print(f"  label:    {profile.basics.label}")
    console.print(f"  work:     {len(profile.work)} entries")
    console.print(f"  projects: {len(profile.projects)} entries")
    console.print(f"  skills:   {len(profile.skills)} groups")


@app.command()
def build(
    profile_path: Path = typer.Option(
        Path("data/profile.example.json"),
        "--profile",
        "-p",
        help="Source profile.json.",
        exists=True,
    ),
    out: Path = typer.Option(
        Path("outputs/resume.pdf"),
        "--out",
        "-o",
        help="Output PDF path.",
    ),
    tex_out: Path | None = typer.Option(
        None,
        "--tex",
        help="If set, also write the rendered .tex to this path.",
    ),
    no_cache: bool = typer.Option(False, "--no-cache", help="Bypass the PDF cache."),
    public_only: bool = typer.Option(
        False, "--public-only", help="Strip resume-only items (portfolio export)."
    ),
) -> None:
    """Render profile.json → LaTeX → PDF."""
    from career_autopilot.data import load_profile, to_jsonresume
    from career_autopilot.data.schema import Privacy
    from career_autopilot.render import compile_tex, render_resume

    profile = load_profile(profile_path)

    allow = frozenset({Privacy.PUBLIC}) if public_only else None
    stripped = (
        to_jsonresume(profile) if allow is None else to_jsonresume(profile, allow=allow)
    )

    tex = render_resume(stripped)
    if tex_out:
        tex_out.parent.mkdir(parents=True, exist_ok=True)
        tex_out.write_text(tex, encoding="utf-8")
        console.print(f"[dim]wrote .tex →[/] {tex_out}")

    console.print("[dim]compiling with tectonic…[/]")
    result = compile_tex(tex, use_cache=not no_cache)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(result.pdf_bytes)
    cached = " [cyan](from cache)[/]" if result.cached else ""
    console.print(f"[green]✓ PDF[/] → {out} ({len(result.pdf_bytes):,} bytes){cached}")


@app.command()
def scan(
    week: str | None = typer.Option(
        None,
        "--week",
        "-w",
        help="ISO date inside the target week (YYYY-MM-DD). Default: previous full week.",
    ),
    coding_root: Path = typer.Option(
        Path.home() / "Coding",
        "--root",
        help="Root directory containing your local repos.",
    ),
    github_user: str = typer.Option(
        "Mohit-5899", "--github-user", "-u", help="GitHub login to scan."
    ),
    no_github: bool = typer.Option(False, "--no-github", help="Skip GitHub fetch."),
    no_wakatime: bool = typer.Option(
        False, "--no-wakatime", help="Skip WakaTime enrichment."
    ),
    overwrite: bool = typer.Option(
        False, "--overwrite", help="Overwrite an existing snapshot for the week."
    ),
) -> None:
    """Scan local + GitHub activity for the week and write a snapshot."""
    from datetime import date

    from career_autopilot.scan import default_week, save_snapshot, scan_week, week_bounds

    if week:
        ref = date.fromisoformat(week)
        ws, we = week_bounds(ref)
    else:
        ws, we = default_week()

    console.print(f"[bold]Scanning[/] {ws} → {we} [dim]({github_user})[/]")
    activity = scan_week(
        week_start=ws,
        week_end=we,
        coding_root=coding_root,
        github_user=github_user,
        use_github=not no_github,
        use_wakatime=not no_wakatime,
    )

    path = save_snapshot(activity, overwrite=overwrite)
    t = activity.totals
    console.print(
        f"[green]✓ snapshot[/] → {path}\n"
        f"  projects: [bold]{t.get('projects', 0)}[/]"
        f"   commits: {t.get('commits', 0)}"
        f"   PRs: {t.get('pull_requests', 0)}"
        f"   issues: {t.get('issues', 0)}"
        f"   reviews: {t.get('reviews', 0)}"
        f"   excluded: [yellow]{t.get('excluded', 0)}[/]"
    )

    if activity.projects:
        console.print("\n[bold]Top projects this week:[/]")
        for p in activity.projects[:10]:
            console.print(
                f"  [cyan]{p.name}[/] — "
                f"{len(p.commits)} commits, "
                f"{len(p.pull_requests)} PRs, "
                f"{len(p.issues)} issues  "
                f"[dim]({', '.join(p.sources)})[/]"
            )


@app.command(name="generate-bullets")
def generate_bullets(
    week: str | None = typer.Option(
        None, "--week", "-w", help="ISO date inside target week (YYYY-MM-DD)."
    ),
    snapshot_path: Path | None = typer.Option(
        None,
        "--snapshot",
        "-s",
        help="Path to a specific snapshot JSON. Defaults to ~/.career-autopilot/scans/<iso-week>.json",
    ),
    verify: bool = typer.Option(
        True, "--verify/--no-verify", help="Run anti-hallucination second-pass."
    ),
    model: str | None = typer.Option(None, "--model", help="LiteLLM model override."),
) -> None:
    """Run the LLM over a weekly snapshot to draft candidate resume bullets."""
    from datetime import date

    from dotenv import load_dotenv

    from career_autopilot.llm import (
        generate_proposals,
        save_proposals,
        verify_proposals,
    )
    from career_autopilot.scan import (
        default_week,
        iso_week_key,
        load_snapshot,
        snapshot_path as compute_snapshot_path,
        week_bounds,
    )

    load_dotenv()  # picks up .env in project root

    if snapshot_path:
        path = snapshot_path
    else:
        if week:
            ws, _ = week_bounds(date.fromisoformat(week))
        else:
            ws, _ = default_week()
        path = compute_snapshot_path(ws)

    if not path.exists():
        console.print(f"[red]✗[/] No snapshot at {path}. Run `scan` first.")
        raise typer.Exit(1)

    snapshot = load_snapshot(path)
    console.print(
        f"[bold]Generating bullets[/] for {snapshot.iso_week} "
        f"([dim]{len(snapshot.projects)} projects[/])"
    )

    proposals = generate_proposals(snapshot, snapshot_path=path, model=model)

    if verify and proposals.bullets:
        console.print(f"[dim]verifying {len(proposals.bullets)} bullets…[/]")
        proj_lookup = {p.canonical_url: p for p in snapshot.projects}
        verified = verify_proposals(proposals.bullets, proj_lookup, model=model)
        proposals = proposals.model_copy(update={"bullets": verified})

    out_path = save_proposals(proposals)

    n = len(proposals.bullets)
    n_passed = sum(1 for b in proposals.bullets if b.fact_check_passed is not False)

    console.print(
        f"[green]✓ proposals[/] → {out_path}\n"
        f"  [bold]{n}[/] candidate bullets   "
        f"[green]{n_passed}[/] passed verify   "
        f"[yellow]{n - n_passed}[/] flagged   "
        f"skipped: [yellow]{len(proposals.skipped_projects)}[/]"
    )

    if proposals.bullets:
        console.print("\n[bold]Drafts:[/]")
        for b in proposals.bullets:
            mark = (
                "[green]✓[/]"
                if b.fact_check_passed is True
                else "[red]✗[/]"
                if b.fact_check_passed is False
                else "[dim]?[/]"
            )
            console.print(f"  {mark} [cyan]{b.project_name}[/]: {b.text}")
            if b.fact_check_reason and b.fact_check_passed is False:
                console.print(f"      [dim]reason: {b.fact_check_reason}[/]")


@app.command()
def show(
    path: Path = typer.Argument(
        Path("data/profile.example.json"),
        help="Path to a profile.json file.",
        exists=True,
        readable=True,
    ),
    public_only: bool = typer.Option(
        False, "--public-only", help="Drop resume-only items (e.g., portfolio export)."
    ),
) -> None:
    """Show the profile after stripping x_autopilot extensions and applying privacy filter."""
    import json

    from career_autopilot.data import load_profile, to_jsonresume
    from career_autopilot.data.schema import Privacy

    profile = load_profile(path)
    allow = frozenset({Privacy.PUBLIC}) if public_only else None
    stripped = to_jsonresume(profile) if allow is None else to_jsonresume(profile, allow=allow)
    console.print_json(json.dumps(stripped))


if __name__ == "__main__":
    app()
