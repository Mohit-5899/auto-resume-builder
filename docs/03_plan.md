# Phase 3 — Implementation Plan

**Date:** 2026-05-06
**Status:** Draft, awaiting Mohit's approval before Phase 4 (Implement)
**Predecessors:** `docs/01_research.md`, `docs/02_code_analysis.md`, `CLAUDE.md`

---

## 1. Architecture (one-page view)

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        Sunday 9:00 AM (launchd)                         │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │
                                     ▼
                        ┌─────────────────────────┐
                        │   weekly_digest.py      │
                        │   (one-shot Python)     │
                        └────────────┬────────────┘
                                     │
        ┌────────────────────────────┼────────────────────────────┐
        ▼                            ▼                            ▼
┌───────────────┐           ┌───────────────┐           ┌───────────────┐
│  GitHub API   │           │  local git    │           │   WakaTime    │
│  GraphQL      │           │  log scan     │           │  summaries    │
│  (gh CLI)     │           │  (~/Coding/*) │           │   (optional)  │
└───────┬───────┘           └───────┬───────┘           └───────┬───────┘
        │                           │                           │
        └───────────────┬───────────┴───────────────────────────┘
                        ▼
              ┌──────────────────────┐
              │   merge + dedup      │
              │   privacy filter     │
              │  (.career-autopilot. │
              │      yaml per repo)  │
              └──────────┬───────────┘
                         ▼
            ~/.career-autopilot/scans/2026-W18.json
                         │
                         ▼
              ┌──────────────────────┐
              │   Claude (Haiku)     │
              │   bullet generator   │
              │   + fact-check pass  │
              └──────────┬───────────┘
                         ▼
              ┌──────────────────────┐
              │   Telegram bot       │
              │   inline checklist   │
              │   to Mohit's phone   │
              └──────────┬───────────┘
                         ▼
                    [Mohit taps]
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
   "Save selected"   "Skip"          [timeout 30m]
        │                                  │
        ▼                                  ▼
┌──────────────────────┐          (week marked done,
│  append to           │           no changes)
│  profile.json        │
│  (private git repo)  │
│  + commit + diff     │
└──────────┬───────────┘
           ▼
  ┌─────────────────────────────┐
  │   On-demand pipelines:      │
  │                             │
  │   $ career-autopilot build  │
  │     → render LaTeX          │
  │     → tectonic compile      │
  │     → ATS round-trip check  │
  │     → resume.pdf            │
  │                             │
  │   $ career-autopilot tailor │
  │     <jd.txt>                │
  │     → Claude (Sonnet,       │
  │       cached profile)       │
  │     → tailored profile      │
  │     → tailored.pdf          │
  │     → ATS keyword score     │
  └─────────────────────────────┘
```

**Out of v1:** Next.js portfolio (v2), MCP server (v2), cover letters (v2+).

---

## 2. Tech Stack (locked)

| Concern | Choice | Why |
|---|---|---|
| Language (backend) | Python 3.13 | Mohit's strongest stack; best Claude SDK + Telegram lib ecosystem |
| Pkg manager | `uv` | 10x faster than pip, Mohit has it installed |
| Schema | JSON Resume + `x_autopilot` namespace | Standard, extensible |
| Validator | `jsonschema` (Draft-07) + `pydantic` v2 | Two-layer: official spec + Python types |
| Templating | `jinja2` with custom delimiters | Canonical LaTeX-safe pattern |
| LaTeX engine | `tectonic` | Single binary, zero TeX-Live install hell |
| LLM SDK | **`litellm` + OpenRouter** | Single API for all providers; swap Claude/DeepSeek/GPT via config string; no vendor lock-in; prompt caching passes through |
| GitHub | `gh` CLI shellout via `subprocess` | Auth already wired, retry/pagination free |
| Local git | `subprocess` git log | No deps |
| Language stats | `tokei` (single binary) | Fastest, most accurate |
| Telegram | `python-telegram-bot` v21+ | Largest community, best examples |
| Scheduler | macOS `launchd` (`gui/$(id -u)`) | Survives sleep, modern |
| Activity source | GitHub GraphQL + git log | Catches unpushed work, 1 round trip remote |
| WakaTime | `httpx` (**v1 first-class**) | Required signal; install CLI + editor plugin during M0 |
| ATS check | `pyresparser` for round-trip + `srbhr/Resume-Matcher` patterns | Validates LaTeX→PDF→parse round-trip |
| CLI | `typer` | Type-hint-driven, clean UX |
| Tests | `pytest` + `hypothesis` (escape fuzz) + golden snapshots | TDD where it matters |
| Lint/format | `ruff` + `ruff format` | One tool replaces black+isort+flake8 |

### Required system installs (one-time)
```bash
brew install tectonic tokei
# Already have: gh, node, python3, uv, cargo, go
```

### Python deps (initial — refine in Phase 4)
```toml
[project]
dependencies = [
  "litellm>=1.50",
  "jinja2>=3.1",
  "jsonschema>=4.20",
  "pydantic>=2.6",
  "python-telegram-bot>=21",
  "typer>=0.12",
  "rich>=13",
  "httpx>=0.27",
  "pyyaml>=6",
  "platformdirs>=4",
]
[project.optional-dependencies]
dev = ["pytest>=8", "hypothesis>=6", "ruff>=0.6", "mypy>=1.10", "pyresparser"]
```

---

## 3. Phased Build Order — 8 Milestones (M0–M7)

Each milestone is a vertical slice. Each ends in a working demo + tests + commit.

### M0 — Bootstrap (target: 1 evening)
**Goal:** Empty Python package compiles, CI sanity, all secrets in place.

- Initialize `uv` project (`uv init`, `uv add ...`)
- Create `pyproject.toml`, `.env.example`, `.gitignore`
- Set up `~/.career-autopilot/` directory tree (`scans/`, `state/`, `logs/`, `cache/`)
- `brew install tectonic tokei`
- Create empty `src/career_autopilot/` package + `cli.py` with stub `version` command
- Set up `tests/` with one trivial passing test
- Configure `ruff`, `mypy`, `pytest` in `pyproject.toml`
- Commit: `chore: bootstrap v1 project`

**Acceptance:** `uv run career-autopilot version` prints `0.1.0`. `uv run pytest` passes.

---

### M1 — Data Layer (target: 1–2 days)
**Goal:** `profile.json` validates, loads into Pydantic, round-trips clean.

- Vendor `jsonresume/resume-schema/master/schema.json` at `data/schemas/jsonresume.schema.json` (pin SHA in comment)
- Write `data/schemas/profile.schema.json` (our `x_autopilot` extension, `allOf` over upstream)
- Write Pydantic v2 models in `src/.../data/schema.py`:
  - `Profile`, `Work`, `Project`, `Education`, `Skill`, `Basics`
  - `XAutopilot`, `BulletMeta`, `EvidenceRef`, `Provenance` enum, `Privacy` enum
- Write `loader.py` — `load_profile(path) -> Profile`, `save_profile(p, path) -> None` with atomic-write
- Write `strip.py` — `to_jsonresume(profile) -> dict` (drops `x_autopilot.*`, filters `privacy != "public"`)
- Hand-author `data/profile.example.json` from Mohit's resume (skeleton only — no `highlights[]` yet, those come from M4)
- Tests: validate fixture, round-trip Profile↔JSON, strip preserves vanilla JSON Resume validity
- Commit: `feat(data): JSON Resume + x_autopilot schema and Pydantic loader`

**Acceptance:** `career-autopilot validate data/profile.example.json` outputs ✓. Round-trip preserves bytes.

---

### M2 — LaTeX Renderer + PDF Compile (target: 1–2 days)
**Goal:** `profile.json` → tailored Jake-style `resume.pdf`.

- Convert `templates/resume_master.tex` to `templates/jake.tex.j2` with Jinja2 placeholders (`\VAR{basics.name}`, `\BLOCK{ for job in work }`, etc.)
- Implement `render/escape.py` (escape_latex, escape_url, escape_tree) — fuzz-test with `hypothesis`
- Implement `render/renderer.py` — Jinja2 env + `render_resume(profile_dict) -> str`
- Implement `render/compile.py` — `compile_tex(tex, cache_dir) -> bytes` with two-layer cache
- Add `career-autopilot build [--out resume.pdf]` CLI command
- Tests: golden-file snapshots (rendered `.tex` matches fixture), integration test compiles real PDF + checks `%PDF-` magic
- Commit: `feat(render): JSON → Jinja2 → tectonic → resume.pdf pipeline`

**Acceptance:** `career-autopilot build` produces a PDF byte-identical to the original Mohit resume given `profile.example.json`.

---

### M3 — Activity Scanner (target: 2–3 days)
**Goal:** Sunday-style scan produces a deterministic `2026-Wxx.json` snapshot.

- `scan/discover.py` — find all local `.git` dirs under `~/Coding/` (excluding `node_modules`, `.venv`)
- `scan/git_log.py` — per-repo weekly log parser (`\x1f`/`\x1e` delimiters)
- `scan/github.py` — `gh api graphql` wrapper for `contributionsCollection`
- `scan/privacy.py` — read `.career-autopilot.yaml`, opt-IN logic
- `scan/wakatime.py` — optional `WAKATIME_API_KEY`-gated summary fetch
- `scan/merge.py` — canonical-URL dedup, immutable merge
- `scan/snapshot.py` — atomic write to `~/.career-autopilot/scans/2026-Wxx.json` (refuse overwrite)
- Add `career-autopilot scan [--week 2026-W18]` CLI
- Bootstrap `.career-autopilot.yaml` in 5–10 of Mohit's known-resume-worthy repos manually so M3 produces real output
- Tests: mock `gh` shellout, fake git repos in tmpdir, snapshot match
- Commit: `feat(scan): dual-source activity scanner with privacy filter`

**Acceptance:** `career-autopilot scan --week 2026-W18` produces a JSON file with ≥3 of Mohit's actual repos and excludes those without `.career-autopilot.yaml`.

---

### M4 — LLM Bullet Generator (target: 2 days)
**Goal:** Weekly snapshot → Claude → list of `BulletMeta` candidates with evidence trails.

- `llm/prompts.py` — system prompt with action-verb whitelist + bullet schema + anti-hallucination rules
- `llm/tailor.py` — Anthropic SDK with prompt caching:
  - System block (cached): persona + rules + `profile.json` skeleton
  - User block (uncached): this week's activity JSON
  - Output: structured JSON `{candidates: [BulletMeta, ...]}` via tool use with `strict: true`
- `llm/verify.py` — two-pass fact-check: per bullet, separate Claude call asks "is this strictly supported by [evidence]? yes/no", drop "no"
- Add `career-autopilot generate-bullets --week 2026-W18` CLI (writes to `~/.career-autopilot/proposals/2026-W18.json`)
- Tests: stub Anthropic client, schema validation on outputs, regex gates (action verb + tech token + metric)
- Commit: `feat(llm): bullet generator with anti-hallucination two-pass verify`

**Acceptance:** Given a real M3 snapshot, M4 outputs 3–8 candidate bullets, each with valid `evidence_ids` pointing to real commits.

---

### M5 — Telegram Digest (target: 2 days)
**Goal:** Mohit gets a Sunday checklist on his phone, taps to confirm, `profile.json` updates.

- `digest/compose.py` — convert M4 proposals → Telegram-friendly checklist payload (truncate long bullets, group by repo)
- `digest/telegram.py` — one-shot bot:
  - Setup: read `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID` from env
  - On run: send checklist, register `CallbackQueryHandler`, JobQueue 30-min timeout
  - On Save: append selected bullets to `profile.json`, commit to private data repo with diff message, edit message to "Saved N items + git SHA"
  - On Skip: write marker file `~/.career-autopilot/state/2026-Wxx.done`, exit
- Add `career-autopilot digest --week 2026-W18` CLI
- Document one-time bot setup (BotFather flow) in `docs/SETUP.md`
- Tests: mock `Bot`, simulate callback queries, verify state transitions
- Commit: `feat(digest): Telegram one-shot weekly checklist`

**Acceptance:** `career-autopilot digest` sends Mohit a real message, his taps modify `profile.json`, git commit shows diff.

---

### M6 — Scheduler (launchd) + End-to-End Wire-up (target: 1 day)
**Goal:** Sunday 9:00 AM, everything happens automatically.

- `scheduler/launchd.py` — `install(python_bin) / uninstall() / status() / run_now()` (uses `launchctl bootstrap`/`bootout`/`kickstart`)
- `scripts/weekly_entry.py` — orchestrator: `scan → generate-bullets → digest`
- Add `career-autopilot install-cron` / `uninstall-cron` / `status` CLI commands
- Add idempotency: check `~/.career-autopilot/state/<isoweek>.done`, exit early if already run
- Add `--dry-run` for everything (no Telegram, no git commit, no API calls — just print)
- Run `kickstart -k` to test the full pipeline end-to-end
- Tests: mock launchctl, verify plist serialization
- Commit: `feat(scheduler): launchd installer + Sunday cron entry point`

**Acceptance:** `launchctl kickstart -k gui/$(id -u)/com.mohit.career-autopilot` runs the full pipeline. Mohit gets the Telegram message within 1 minute.

---

### M7 — Tailor for Specific JD (target: 1–2 days)
**Goal:** Paste a JD, get a tailored resume PDF in <30 seconds.

- `llm/tailor.py` — second mode: given full `profile.json` + JD text, produce a tailored variant with re-ordered/re-worded bullets (still grounded in evidence)
- ATS round-trip: compile to PDF → run `pyresparser` → diff extracted vs source — fail if dates/companies missing
- Keyword match score: `len(jd_keywords ∩ resume_tokens) / len(jd_keywords)` weighted by TF-IDF
- Add `career-autopilot tailor <jd.txt> [--out tailored.pdf]` CLI
- Tests: stub LLM, ATS round-trip on golden fixtures
- Commit: `feat(tailor): JD-driven tailoring + ATS round-trip validation`

**Acceptance:** `career-autopilot tailor jd.txt` produces a `tailored.pdf` with ATS score printed; output includes matched/missing keyword report.

---

## 4. Risk Register

| # | Risk | Mitigation |
|---|---|---|
| R1 | Tectonic font cache is huge / slow first compile | Pre-warm at install time with stub `.tex` |
| R2 | Anthropic API outages on Sunday morning | Retry with exponential backoff; if still fails, send Telegram message anyway with "manual entry" option |
| R3 | Telegram rate limits if many items in checklist | Cap at 20 items per digest; spillover to next week |
| R4 | Mohit's two GitHub accounts cause confusion | v1 hardcodes `Mohit-5899` only; `MohitGrovio` deferred |
| R5 | LLM hallucinates a fact not in evidence | Two-pass verify + regex gate + temperature 0.2 + structured output strict mode |
| R6 | `profile.json` private repo gets accidentally pushed to public | `.gitignore` strict, separate repo entirely, pre-commit hook checks for known PII patterns |
| R7 | `.career-autopilot.yaml` per-repo config doesn't scale to 120 repos | Build a one-time `bulk-add-config` command in M3 that proposes configs and Mohit batch-confirms |
| R8 | launchd plist gets stale after Python venv path changes | Re-run `install-cron` after any `uv sync` that changes `.venv` |
| R9 | Mohit forgets to message bot first → bot can't DM him | `install-cron` checks bot can reach chat_id, refuses to install if not |
| R10 | Two writes to `profile.json` race (manual edit + Sunday digest) | File-lock via `flock`; Sunday digest aborts if lock can't be acquired |

---

## 5. Open Questions (need Mohit's answers before M0)

1. **Where does `profile.json` live?** Same repo (`auto-resume-builder`) but gitignored, OR separate private repo (`career-autopilot-data`) cloned next to this one? **My recommendation: separate repo.** Cleaner separation, can be made public-readable later if Mohit wants.
2. **Two GitHub accounts — `Mohit-5899` confirmed for v1.** Should `MohitGrovio` activity be ignored entirely or just flagged in the audit log?
3. **How aggressive should the privacy default be?** Right now I have "no `.career-autopilot.yaml` = excluded". Alternative: "Public repos with README → included by default; private always opt-IN". Less work for Mohit, slightly less safe.
4. **Telegram bot username preference?** `mohit_career_bot`, `career_autopilot_bot`, or something else?
5. **Should M7 (tailor) be a v1 milestone or move to v1.1?** I have it in v1, but if you want to dogfood weeks of digests first, defer it.
6. **Time commitment** — these 8 milestones at ~1–2 days each is ~10–14 days of focused work. Want me to compress (skip ATS, skip tests on some milestones) or stretch (more polish per step)?

---

## 6. Success Criteria for v1 Done

- [ ] Sunday 9 AM → Mohit gets Telegram on his phone within 5 minutes
- [ ] He taps 2-3 items, hits Save, gets confirmation
- [ ] `profile.json` shows the new bullets with evidence trails
- [ ] `career-autopilot build` produces a PDF that visually matches his current resume + has the new bullets
- [ ] `career-autopilot tailor jd.txt` produces a tailored PDF in <30s with ATS score >70%
- [ ] All this runs locally, no cloud server, no recurring costs except Anthropic API (~$1–5/month at his scale with prompt caching)

---

## 7. Phase 4 Execution Recommendation

When approved, I'll execute **M0 immediately** (1 evening), and after each milestone show you:
1. The diff
2. A demo command + output
3. The tests passing
4. A 2-line note on what's next

You hit 👍 to proceed, or push back. No batching — milestone by milestone.

---

**Phase 3 plan complete. Approve to proceed to Phase 4 — M0: Bootstrap?**

Reply `go` (and answer the 6 open questions in §5), or push back on the plan.
