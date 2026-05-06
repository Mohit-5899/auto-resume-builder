# career-autopilot

> Your career, on autopilot.

A local-first agent that watches your code, drafts weekly resume bullets via LLM with anti-hallucination guardrails, asks you to confirm via Telegram, and produces JD-tailored LaTeX PDFs with ATS scoring.

```text
Sun 09:00  ─►  Scan local + GitHub activity
                       │
                       ▼
            Draft bullets via LLM
            (action-verb + evidence + 2-pass verify)
                       │
                       ▼
            Telegram checklist on your phone
                       │
                       ▼
            Tap "Save"  →  profile.json + git commit
                       │
                       ▼
            On demand:  career-autopilot tailor jd.txt
                       │
                       ▼
            Tailored PDF + ATS keyword report (~40s)
```

---

## Why

Resumes go stale between job hunts. You ship something real on a Tuesday and forget what it was by Friday. When the recruiter pings, you spend three hours scrolling commit messages, half-remembering metrics, and hand-jiggling LaTeX margins at midnight — and the resume still misses 40% of the keywords.

This tool watches the work you actually do, drafts honest resume bullets the same week, lets you confirm them on your phone, and turns any job description into a tailored PDF without inventing a single metric.

---

## Pipeline

| Phase | What happens |
|---|---|
| **I. Scan** | A `launchd` agent fires every Sunday at 09:00. It walks `~/Coding/**/.git`, hits the GitHub GraphQL `contributionsCollection` endpoint, and (optionally) pulls WakaTime summaries for richer signal. Snapshot lands at `~/.career-autopilot/scans/<iso-week>.json`. |
| **II. Draft** | A cheap LLM (DeepSeek via OpenRouter by default) reads commit subjects + READMEs and proposes resume bullets. Every bullet must start with an action verb, contain a tech token, cite a commit SHA / PR number, and be 6–35 words — or it is dropped before you ever see it. |
| **III. Verify** | A second LLM call asks: *"is this bullet strictly supported by the cited evidence?"* Anything that returns `passed: false` is flagged. |
| **IV. Confirm** | The remaining bullets are pushed to your Telegram bot as an inline-keyboard checklist with a 30-minute timeout. You tap which to keep, then *Save*. The selected bullets are appended to `data/profile.json` as a git commit. |
| **V. Tailor** | Run `career-autopilot tailor <jd.txt>` and the smart model (Claude Sonnet 4.6 via OpenRouter) re-orders, re-words, and selects from your master profile to match the JD — without inventing facts. Output: tailored `.tex` → `tectonic` → PDF, plus a printed ATS keyword report. |

---

## Quick start

```bash
# 1. System tools (one-time)
brew install tectonic tokei wakatime-cli

# 2. Install Python deps
uv sync --extra dev

# 3. Configure secrets
cp .env.example .env  &&  $EDITOR .env
# Required: OPENROUTER_API_KEY
# For digests:  TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
# Optional:     WAKATIME_API_KEY

# 4. Verify
uv run career-autopilot doctor
uv run pytest                      # 95 tests, all should pass

# 5. Per-repo opt-in (privacy by default)
echo 'include: true
visibility: public
tags: [llm, infra]' > ~/Coding/<your-repo>/.career-autopilot.yaml

# 6. Try it
uv run career-autopilot scan                  # scan previous full week
uv run career-autopilot generate-bullets      # LLM drafts
uv run career-autopilot digest --dry-run      # preview Telegram payload
uv run career-autopilot build                 # render master resume PDF
uv run career-autopilot tailor jd.txt         # JD-tailored variant + ATS score

# 7. Schedule the Sunday digest
uv run career-autopilot install-cron          # macOS launchd, fires Sun 09:00
uv run career-autopilot run-now               # fire immediately for a smoke test
```

---

## CLI reference

| Command | Purpose |
|---|---|
| `career-autopilot version` | Print version |
| `career-autopilot doctor` | Check `gh`, `git`, `tectonic`, `tokei`, `wakatime-cli`, runtime dirs |
| `career-autopilot validate [path]` | Validate a `profile.json` against JSON Resume schema + extensions |
| `career-autopilot show [--public-only]` | Render the privacy-stripped JSON Resume to stdout |
| `career-autopilot build [--public-only]` | Render `profile.json` → tailored `.tex` → PDF |
| `career-autopilot scan [--week 2026-05-06]` | Walk local + GitHub for the target week |
| `career-autopilot generate-bullets [--week ...] [--no-verify]` | LLM bullet drafting + 2-pass verify |
| `career-autopilot digest [--week ...] [--dry-run]` | Send Telegram checklist; on Save, append bullets to profile.json |
| `career-autopilot tailor <jd.txt> [--open]` | JD-tailored resume + ATS keyword report |
| `career-autopilot install-cron` / `uninstall-cron` / `cron-status` | Manage the launchd agent |
| `career-autopilot run-now` | Fire the launchd agent immediately |

---

## Architecture

```
auto-resume-builder/
├── CLAUDE.md                       # working agreement / persona
├── README.md                       # you are here
├── pyproject.toml
├── .env.example                    # OpenRouter, Telegram, WakaTime keys
├── data/
│   ├── profile.example.json        # JSON Resume + x_autopilot extensions
│   └── schemas/                    # vendored JSON Resume schema
├── docs/
│   ├── 01_research.md              # Phase 1: build-vs-buy research
│   ├── 02_code_analysis.md         # Phase 2: deep-reads of OSS references
│   └── 03_plan.md                  # Phase 3: 8-milestone implementation plan
├── templates/
│   ├── resume_master.tex           # original Jake Gutierrez LaTeX
│   └── jake.tex.j2                 # Jinja2-driven version
├── src/career_autopilot/
│   ├── cli.py                      # typer entry point
│   ├── data/                       # Pydantic models, loader, privacy strip
│   ├── render/                     # Jinja2 → LaTeX → tectonic pipeline
│   ├── scan/                       # local git_log + GitHub GraphQL + WakaTime
│   ├── llm/                        # LiteLLM client, prompts, generate, verify
│   ├── digest/                     # compose, Telegram bot, profile_writer
│   ├── scheduler/                  # launchd plist install/uninstall + weekly entry
│   └── tailor/                     # keyword extraction, JD tailoring, ATS scoring
├── tests/                          # pytest, hypothesis fuzzers, 95 tests
├── outputs/                        # generated PDFs (gitignored)
├── scripts/
│   ├── install.sh                  # brew install + uv sync + doctor
│   └── setup_telegram.py           # one-time bot token + chat_id setup
└── portfolio/                      # Next.js 16 landing page (deploys to Vercel)
    └── src/{app,components,lib}/
```

```
~/.career-autopilot/                # local runtime data, never committed
├── scans/<iso-week>.json           # weekly snapshots
├── proposals/<iso-week>.json       # LLM bullet drafts
├── tailored/<slug>/                # per-JD tailored output
├── state/<iso-week>.done           # idempotency markers
├── logs/{stdout,stderr}.log        # launchd output
└── cache/                          # tectonic font + PDF cache
```

---

## Anti-hallucination contract

Six gates protect against fabricated content. *Skipping a week is always cheaper than shipping a lie.*

1. **Action verb required** — first token must match a curated whitelist (Built, Architected, Shipped, Reduced, Optimized, …).
2. **Evidence ID cited** — every bullet links to one or more commit SHAs or PR numbers.
3. **Two-pass fact check** — a separate LLM call asks "is this strictly supported?" Bullets failing this are flagged before Telegram.
4. **Privacy by default** — repos without a `.career-autopilot.yaml` opt-in file are silently excluded.
5. **Closed-book tailoring** — the JD-tailoring prompt forbids inventing employers, projects, or metrics.
6. **Reversible diffs** — every confirmed batch is a git commit on `profile.json`. `git revert` is the only undo you ever need.

---

## Per-repo `.career-autopilot.yaml`

Drop this in a repo to opt it into scanning:

```yaml
include: true
visibility: public         # public | private — private repos are scanned but never named
tags: [llm, agents]        # passed to the LLM as hints
exclude_paths: [secrets/]  # commit files matching these are dropped
notes: "Client work — paraphrase only"
```

Default policy: **opt-IN.** A repo without this file is silently skipped, with the reason logged for audit.

---

## Tech stack

- **Language:** Python 3.13, `uv` package manager
- **Schema:** [JSON Resume](https://jsonresume.org) + `x_autopilot` namespace extensions, validated by `jsonschema` + Pydantic v2
- **Templating:** Jinja2 with custom delimiters (`\VAR{}`, `\BLOCK{}`) so the source file stays a valid `.tex`
- **PDF compile:** [`tectonic`](https://tectonic-typesetting.github.io) — single binary, zero TeX-Live install pain
- **LLM router:** [LiteLLM](https://github.com/BerriAI/litellm) over [OpenRouter](https://openrouter.ai). DeepSeek for cheap weekly digests; Claude Sonnet 4.6 for JD tailoring with prompt caching
- **Activity sources:** local `git log`, GitHub GraphQL `contributionsCollection`, optional WakaTime summaries
- **Approval UI:** [`python-telegram-bot`](https://github.com/python-telegram-bot/python-telegram-bot) v22+ inline keyboard
- **Scheduler:** macOS `launchd` (`gui/<uid>` domain) — survives sleep, fires on next wake when missed
- **Tests:** pytest + hypothesis fuzzing on the LaTeX escape function

---

## Cost

| Item | Cost |
|---|---|
| Software | $0 — MIT |
| Hosting | $0 — runs on your laptop |
| Weekly Sunday digest | < $0.001 (DeepSeek tokens) |
| Per JD tailoring | ≈ $0.05 (Claude Sonnet 4.6) |
| Typical month | ≈ $1 |

No subscriptions, no telemetry, no funnel.

---

## Roadmap

### v1 (shipped)
- Scan, draft, verify, confirm, tailor — all working
- launchd Sunday agent, Telegram digest, JSON Resume schema, ATS scoring

### v1.x
- WakaTime native pulse correlation (sub-project granularity)
- Cover letter generation
- DOCX export via Pandoc
- Multi-version resume profiles (different "career identities")

### v2
- MCP server exposing `get_full_resume` / `get_tailored_resume(jd)` / `list_projects(filter)` so external AI agents can consume your live profile
- Next.js portfolio site that auto-pulls from `profile.json` + GitHub GraphQL
- Optional self-hosted Wakapi backend for full data sovereignty

### Deferred indefinitely
- Auto-apply / recruiter outreach automation
- Multi-tenant SaaS

---

## License

MIT © Mohit Mandawat. See [LICENSE](./LICENSE) (todo).

---

## Acknowledgements

- [Jake Gutierrez](https://github.com/jakegut/resume) — the LaTeX template that this whole pipeline renders into
- [JSON Resume](https://jsonresume.org) — the open data spec
- [Tectonic](https://tectonic-typesetting.github.io) — the LaTeX engine that just works
- [`lowlighter/metrics`](https://github.com/lowlighter/metrics) — pattern inspiration for "activity → artifact, on cron"
