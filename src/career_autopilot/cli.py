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
def digest(
    week: str | None = typer.Option(
        None, "--week", "-w", help="ISO date inside target week."
    ),
    profile_path: Path = typer.Option(
        Path("data/profile.example.json"),
        "--profile",
        "-p",
        help="Path to profile.json — confirmed bullets are appended here.",
    ),
    timeout_seconds: int = typer.Option(
        1800, "--timeout", help="Seconds to wait for user response."
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Show what would be sent to Telegram without actually sending.",
    ),
) -> None:
    """Send the weekly checklist to Telegram, apply confirmations to profile.json."""
    from datetime import date

    from dotenv import load_dotenv

    from career_autopilot.digest.compose import compose_checklist, header_message
    from career_autopilot.llm import WeeklyProposals
    from career_autopilot.scan import default_week, week_bounds

    load_dotenv()

    if week:
        ws, _ = week_bounds(date.fromisoformat(week))
    else:
        ws, _ = default_week()

    iso_week = f"{ws.isocalendar()[0]}-W{ws.isocalendar()[1]:02d}"
    proposals_path = Path.home() / ".career-autopilot" / "proposals" / f"{iso_week}.json"

    if not proposals_path.exists():
        console.print(
            f"[red]✗[/] No proposals at {proposals_path}. Run "
            f"[cyan]career-autopilot generate-bullets --week {ws.isoformat()}[/] first."
        )
        raise typer.Exit(1)

    import json

    with proposals_path.open() as f:
        proposals = WeeklyProposals.model_validate(json.load(f))

    items = compose_checklist(proposals)

    if dry_run:
        console.print("[yellow]DRY RUN[/] — would send to Telegram:")
        console.print()
        console.print(header_message(proposals, items))
        for it in items:
            console.print(f"  [{it.index}] {it.label}")
        return

    if not items:
        console.print(f"[yellow]No candidate bullets for {iso_week} — skipping send.[/]")
        return

    from career_autopilot.digest.telegram_bot import run_digest

    console.print(f"[dim]Sending {len(items)} bullets to Telegram…[/]")
    result = run_digest(
        proposals,
        profile_path,
        timeout_seconds=timeout_seconds,
    )
    if result.timed_out:
        console.print("[yellow]⏱ Timed out — no response.[/]")
    elif result.skipped:
        console.print("[dim]Week skipped by user.[/]")
    else:
        console.print(f"[green]✓ Saved {result.saved} bullet(s) to profile.[/]")


@app.command(name="install-cron")
def install_cron() -> None:
    """Install the macOS LaunchAgent that fires the weekly digest every Sunday 9 AM."""
    from career_autopilot.scheduler import install

    path = install()
    console.print(f"[green]✓ installed[/] → {path}")
    console.print(
        "  Test fire:  [cyan]career-autopilot run-now[/]\n"
        "  Status:     [cyan]career-autopilot cron-status[/]\n"
        "  Uninstall:  [cyan]career-autopilot uninstall-cron[/]"
    )


@app.command(name="uninstall-cron")
def uninstall_cron() -> None:
    """Remove the launchd agent."""
    from career_autopilot.scheduler import uninstall

    uninstall()
    console.print("[green]✓ uninstalled[/]")


@app.command(name="cron-status")
def cron_status() -> None:
    """Show whether the launchd agent is installed and loaded."""
    from career_autopilot.scheduler import status

    s = status()
    plist = "[green]exists[/]" if s.plist_exists else "[red]missing[/]"
    loaded = "[green]loaded[/]" if s.loaded else "[yellow]not loaded[/]"
    console.print(f"  label:  [bold]{s.label}[/]")
    console.print(f"  plist:  {plist} at {s.plist_path}")
    console.print(f"  agent:  {loaded}")
    if s.last_exit_code is not None:
        color = "green" if s.last_exit_code == 0 else "red"
        console.print(f"  last exit: [{color}]{s.last_exit_code}[/]")
    if s.pid is not None:
        console.print(f"  pid:    {s.pid}")


@app.command(name="run-now")
def run_now_cmd() -> None:
    """Fire the launchd agent immediately (no Sunday wait)."""
    from career_autopilot.scheduler import run_now

    run_now()
    console.print(
        "[green]✓ kickstarted[/] — tail logs: "
        "[dim]tail -f ~/.career-autopilot/logs/stderr.log[/]"
    )


@app.command()
def refresh(
    week: str | None = typer.Option(
        None, "--week", "-w", help="ISO date inside target week. Default: previous full week."
    ),
    profile_path: Path = typer.Option(
        Path("data/profile.example.json"),
        "--profile",
        "-p",
        help="Source profile.json — confirmed bullets are appended here.",
    ),
    skip_telegram: bool = typer.Option(
        False,
        "--skip-telegram",
        help="Skip the Telegram approval step (just refresh the PDF from current profile.json).",
    ),
    no_open: bool = typer.Option(
        False, "--no-open", help="Don't open the PDF after building."
    ),
    timeout_seconds: int = typer.Option(
        1800, "--timeout", help="Seconds to wait for Telegram response."
    ),
) -> None:
    """End-to-end one-shot: scan → LLM bullets → Telegram → build PDF → open it."""
    import subprocess
    from datetime import date

    from dotenv import load_dotenv

    from career_autopilot.data import load_profile, to_jsonresume
    from career_autopilot.llm import (
        generate_proposals,
        save_proposals,
        verify_proposals,
    )
    from career_autopilot.render import compile_tex, render_resume
    from career_autopilot.scan import (
        default_week,
        save_snapshot,
        scan_week,
        week_bounds,
    )

    load_dotenv()

    if not skip_telegram:
        # 1. Scan
        if week:
            ws, we = week_bounds(date.fromisoformat(week))
        else:
            ws, we = default_week()

        console.print(f"[bold]→ scanning[/] {ws} → {we}…")
        activity = scan_week(
            week_start=ws,
            week_end=we,
            coding_root=Path.home() / "Coding",
            github_user="Mohit-5899",
        )
        snap_path = save_snapshot(activity, overwrite=True)
        console.print(
            f"  [dim]{activity.totals.get('projects', 0)} projects · "
            f"{activity.totals.get('commits', 0)} commits · "
            f"{activity.totals.get('excluded', 0)} excluded[/]"
        )

        if activity.projects:
            # 2. LLM drafts + verify
            console.print(f"[bold]→ drafting bullets…[/]")
            proposals = generate_proposals(activity, snapshot_path=snap_path)
            if proposals.bullets:
                console.print(
                    f"  [dim]verifying {len(proposals.bullets)} bullets…[/]"
                )
                proj_lookup = {p.canonical_url: p for p in activity.projects}
                verified = verify_proposals(proposals.bullets, proj_lookup)
                proposals = proposals.model_copy(update={"bullets": verified})
            save_proposals(proposals)
            console.print(
                f"  [dim]{len(proposals.bullets)} candidate bullets[/]"
            )

            # 3. Telegram digest (blocks)
            if proposals.bullets:
                from career_autopilot.digest.telegram_bot import run_digest

                console.print(f"[bold]→ telegram[/] (waiting up to {timeout_seconds // 60}m)…")
                try:
                    result = run_digest(
                        proposals,
                        profile_path,
                        timeout_seconds=timeout_seconds,
                    )
                    if result.timed_out:
                        console.print("  [yellow]⏱ no response, skipped[/]")
                    elif result.skipped:
                        console.print("  [dim]skipped[/]")
                    else:
                        console.print(
                            f"  [green]✓ saved {result.saved} bullet(s)[/]"
                        )
                except RuntimeError as e:
                    console.print(f"  [yellow]⚠ telegram skipped: {e}[/]")
            else:
                console.print("  [yellow]no bullets to confirm[/]")
        else:
            console.print(
                "  [yellow]no projects with activity this week — skipping LLM[/]"
            )

    # 4. Build PDF (always)
    console.print(f"[bold]→ rendering PDF…[/]")
    profile = load_profile(profile_path)
    stripped = to_jsonresume(profile)
    tex = render_resume(stripped)
    result = compile_tex(tex, use_cache=True)
    out = Path("outputs/resume.pdf")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(result.pdf_bytes)
    cached = " [cyan](cached)[/]" if result.cached else ""
    console.print(
        f"  [green]✓ PDF[/] → {out} ({len(result.pdf_bytes):,} bytes){cached}"
    )

    # 5. Open it
    if not no_open:
        try:
            subprocess.Popen(["open", str(out)])
            console.print(f"  [dim]opened in Preview[/]")
        except FileNotFoundError:
            pass


@app.command()
def rewrite(
    profile_path: Path = typer.Option(
        Path("data/profile.example.json"),
        "--profile",
        "-p",
        help="Path to the master profile.json that will be rewritten in place.",
        exists=True,
    ),
    apply: bool = typer.Option(
        False,
        "--apply",
        help="Skip the diff confirmation prompt and apply the rewrite immediately.",
    ),
    no_open: bool = typer.Option(False, "--no-open", help="Don't open the PDF after rewriting."),
    max_iter: int = typer.Option(
        3,
        "--max-iter",
        help="How many times to ask the LLM to retry if the page is too long.",
    ),
    deep: bool = typer.Option(
        False,
        "--deep",
        help="Pull every repo on your GitHub account (with READMEs) for the rewrite — slower (~2-3 min) but uses your complete codebase as evidence.",
    ),
    top_n: int = typer.Option(
        30,
        "--top-n",
        help="With --deep, how many top-ranked repos to feed the LLM.",
    ),
) -> None:
    """Holistic LLM rewrite: profile + skills + work bullets + projects, capped at one page."""
    import subprocess

    from dotenv import load_dotenv

    from career_autopilot.data import load_profile
    from career_autopilot.rewrite import (
        apply_rewrite,
        gather_activity_corpus,
        rewrite_profile,
        summarize_change,
        summarize_corpus,
    )

    load_dotenv()

    console.print("[bold]→ aggregating activity corpus…[/]")
    if deep:
        from career_autopilot.rewrite.aggregator import gather_full_corpus
        import os as _os

        login = _os.environ.get("GITHUB_USER", "Mohit-5899")
        console.print(f"  [dim]pulling all repos for @{login} (top {top_n} by recency × signal)…[/]")
        corpus = gather_full_corpus(
            github_login=login, deep_github=True, top_n_repos=top_n
        )
    else:
        corpus = gather_activity_corpus()
    console.print(f"  [dim]{summarize_corpus(corpus)}[/]")

    before = load_profile(profile_path)

    eta = "~2-3 min" if deep else "~30-60s"
    console.print(f"[bold]→ asking the LLM to rewrite (this can take {eta})…[/]")
    result = rewrite_profile(
        profile_path,
        max_iterations=max_iter,
        deep_github=deep,
        top_n_repos=top_n,
    )
    console.print(
        f"  [green]✓ rewritten[/] in {result.iterations} iteration(s)   "
        f"[bold]{result.page_count}[/] page · {result.word_count} words"
    )

    diff = summarize_change(before, result.rewritten)
    console.print("\n[bold cyan]Change summary:[/]")
    console.print(diff)

    if not apply:
        confirm = typer.confirm("\nApply this rewrite to your master profile?", default=False)
        if not confirm:
            console.print("[yellow]Aborted.[/] Profile not modified.")
            raise typer.Exit(0)

    pdf_path = apply_rewrite(profile_path, result.rewritten, result.pdf_bytes)
    console.print(
        f"\n[green]✓ master profile rewritten[/]\n"
        f"  backup:   {profile_path.with_suffix('.prev.json')}\n"
        f"  PDF:      {pdf_path}"
    )

    if not no_open:
        try:
            subprocess.Popen(["open", str(pdf_path)])
        except FileNotFoundError:
            pass


@app.command()
def tailor(
    jd_path: Path = typer.Argument(
        ...,
        help="Path to a job description text file.",
        exists=True,
        readable=True,
    ),
    profile_path: Path = typer.Option(
        Path("data/profile.example.json"),
        "--profile",
        "-p",
        help="Source profile.json.",
        exists=True,
    ),
    open_pdf: bool = typer.Option(
        False, "--open", help="Open the resulting PDF after generating."
    ),
) -> None:
    """Generate a JD-tailored resume PDF with an ATS keyword-match score."""
    from dotenv import load_dotenv

    from career_autopilot.tailor import run_tailor

    load_dotenv()
    console.print(f"[bold]Tailoring[/] resume against [cyan]{jd_path}[/]…")

    report = run_tailor(jd_path, profile_path)

    pct = report.score.percent
    score_color = "green" if pct >= 70 else "yellow" if pct >= 50 else "red"
    console.print(
        f"\n[green]✓[/] tailored in [bold]{report.elapsed_seconds:.1f}s[/]\n"
        f"  [bold]ATS score:  [{score_color}]{pct}%[/]"
        f" ({len(report.score.matched)}/{len(report.score.jd_keywords)} keywords)[/]\n"
        f"  PDF:        {report.pdf_path}\n"
        f"  TeX:        {report.tex_path}\n"
        f"  Profile:    {report.tailored_profile_path}"
    )

    if report.score.matched:
        console.print(
            f"\n  [green]matched[/] ({len(report.score.matched)}): "
            f"{', '.join(report.score.matched[:15])}"
        )
    if report.score.missing:
        console.print(
            f"  [yellow]missing[/] ({len(report.score.missing)}): "
            f"{', '.join(report.score.missing[:15])}"
        )

    if open_pdf:
        import subprocess

        subprocess.Popen(["open", str(report.pdf_path)])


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
