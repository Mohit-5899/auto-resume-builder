# career-autopilot

> **Your career, on autopilot.** Watches your code → drafts weekly resume bullets → tap to confirm on Telegram → tailored PDFs per job description.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.13](https://img.shields.io/badge/python-3.13-blue.svg)](https://www.python.org)
[![Powered by Claude](https://img.shields.io/badge/LLM-Claude%20Sonnet%204.6-orange.svg)](https://openrouter.ai)
[![Tests: 96 passing](https://img.shields.io/badge/tests-96%20passing-brightgreen.svg)](#)

**A local-first agent that watches the code you ship, drafts honest resume bullets the same week, lets you confirm them on your phone, and turns any job description into a tailored PDF — without inventing a single metric.**

> 🌐 **Live demo:** [career-autopilot landing page](https://portfolio-five-rosy-81.vercel.app)
> 📄 **Sample PDF:** [`portfolio/public/resume-sample.pdf`](portfolio/public/resume-sample.pdf)
> 🛠 **Built by:** [Mohit Mandawat](https://github.com/Mohit-5899) · MIT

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

## ⚡ 5-minute Quick Start

> macOS only for v1 (uses `launchd`). Linux / Windows support is on the roadmap.

### 1. Install prerequisites

```bash
# System tools — one-time, ~2 min
brew install tectonic tokei wakatime-cli gh uv
```

### 2. Clone and install

```bash
git clone https://github.com/Mohit-5899/auto-resume-builder.git
cd auto-resume-builder
uv sync --extra dev
```

### 3. Get an OpenRouter API key (~30 sec, free credits to start)

1. Visit [openrouter.ai/settings/keys](https://openrouter.ai/settings/keys)
2. Sign in with GitHub
3. Create a key → copy it (`sk-or-v1-...`)

### 4. Configure secrets

```bash
cp .env.example .env
# Open .env in your editor and paste your OpenRouter key:
#   OPENROUTER_API_KEY=sk-or-v1-yourkey...
```

### 5. Verify everything

```bash
uv run career-autopilot doctor      # should show all green
uv run pytest                        # 96 tests, all should pass
uv run career-autopilot version
```

### 6. (Optional) Set up the Telegram digest

Want Sunday-morning checklists on your phone? Five minutes:

```bash
# 1. On Telegram, message @BotFather, send /newbot, follow prompts.
# 2. Paste the token into .env as TELEGRAM_BOT_TOKEN=...
# 3. Message your new bot once (any message — required by Telegram)
# 4. Auto-detect your chat_id:
uv run python scripts/setup_telegram.py
# 5. Schedule the Sunday cron:
uv run career-autopilot install-cron
```

### 7. Try the JD tailoring (the killer feature)

```bash
# Save any job description to a file
echo "Senior AI Engineer — Python, FastAPI, RAG, Claude" > jd.txt

# Tailor your resume against it
uv run career-autopilot tailor jd.txt --open
# → Outputs PDF + ATS keyword match report (~40s)
```

---

## 🎯 Common workflows

**Update your master resume from your code activity:**
```bash
uv run career-autopilot rewrite --deep    # uses ALL your GitHub repos
```

**Quick rebuild PDF after editing profile.json by hand:**
```bash
uv run career-autopilot build && open outputs/resume.pdf
```

**Roll back the last rewrite:**
```bash
cp data/profile.example.prev.json data/profile.example.json
uv run career-autopilot build
```

**Run the full Sunday flow on demand (instead of waiting for Sunday):**
```bash
uv run career-autopilot refresh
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

## 🤝 Contributing

This is a personal project that became open-source. PRs welcome for:

- **Linux / Windows support** (replace `launchd` with `systemd` / Task Scheduler)
- **WakaTime sub-project granularity** (correlate pulses with git branches)
- **Cover letter generation** (extend `tailor.py` with a cover-letter prompt)
- **DOCX export** (Pandoc bridge for `.docx` output)
- **MCP server** (expose `get_full_resume` / `get_tailored_resume(jd)` to AI agents — see [`docs/03_plan.md`](docs/03_plan.md) §7)
- **Bug fixes & docs improvements** — always welcome

```bash
# Fork the repo, then:
git clone https://github.com/<you>/auto-resume-builder.git
cd auto-resume-builder
uv sync --extra dev
uv run pytest        # baseline: 96 passing
# Make your changes, add tests, ensure pytest stays green.
# Open a PR with a clear description.
```

Run `uv run ruff check src/ tests/` and `uv run mypy src/` before committing.

---

## ❓ FAQ

**Is my profile data sent to a server?**
No. Everything runs locally. The only outbound calls are to (a) OpenRouter for LLM inference (you can self-host with Ollama if you want zero outbound), (b) Telegram (only when you opt in), (c) GitHub GraphQL for activity (only your own contributions, scoped to your token). No telemetry.

**What if I don't want to put my profile.json in the repo?**
Add `data/profile.json` to your local `.gitignore` and use that instead of `profile.example.json`. The `--profile` flag lets you point any command at a custom path.

**Why MIT and not GPL/AGPL?**
The whole point of this tool is to be a foundation that engineers can fork, self-host, and modify without legal friction. Use it however you want.

**Will this work for non-engineers (designers, PMs, etc.)?**
Not yet. v1 assumes git-based work. v2 could ingest Notion, Figma, Linear via additional scanners — that's a fork-friendly extension if anyone wants to build it.

---

## License

MIT © Mohit Mandawat. See [LICENSE](./LICENSE) (todo — adding soon).

---

<p align="center">
  <em>Built with restraint, for engineers tired of polishing their resume.</em>
</p>

---

## Acknowledgements

- [Jake Gutierrez](https://github.com/jakegut/resume) — the LaTeX template that this whole pipeline renders into
- [JSON Resume](https://jsonresume.org) — the open data spec
- [Tectonic](https://tectonic-typesetting.github.io) — the LaTeX engine that just works
- [`lowlighter/metrics`](https://github.com/lowlighter/metrics) — pattern inspiration for "activity → artifact, on cron"
