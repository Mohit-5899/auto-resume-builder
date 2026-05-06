# Phase 1 — Research

**Date:** 2026-05-06
**Status:** Complete, awaiting Mohit's review
**Method:** 3 parallel web/GitHub research agents + local system scan

---

## TL;DR — The Headline Findings

1. **No OSS project does the full loop end-to-end** (passive activity → weekly confirmation → resume + portfolio update). The Sunday-digest human-in-the-loop confirmation gate is genuinely novel. We are NOT competing — we're synthesizing.
2. **Adopt 3 things, build the rest.** Adopt: (a) **JSON Resume schema** as canonical data, (b) the **`lowlighter/metrics` cron-pattern** for activity → artifact, (c) **WakaTime API + GitHub GraphQL `contributionsCollection`** as activity sources. Build: the orchestration, JSON→LaTeX renderer, Telegram digest UX, MCP server.
3. **Mohit's data scale is significant** — 120 GitHub repos, 8+ local git repos under `~/Coding/`, two GitHub accounts (`Mohit-5899` personal, `MohitGrovio` work). Privacy/allowlist is critical from day one.
4. **Existing prior art for v2 (MCP):** at least 4 OSS MCP-resume servers exist (`michaelwybraniec/mcp-resume`, `shuklaji28/MCP_Resume`, `run-llama/mcp_resume_screening`, `slashadarshttn/mcp-resume-scanner`). Concrete tool-surface precedent.
5. **`Mohit-5899/career-ops` exists already** — flagged for inspection in Phase 2; might be related prior work of yours.

---

## 1. Local System Inventory

### Dev tools available
| Tool | Status | Path |
|---|---|---|
| `gh` (GitHub CLI) | ✅ v2.89.0, authed as `Mohit-5899` (also `MohitGrovio`) | `/opt/homebrew/bin/gh` |
| `node` | ✅ | `/opt/homebrew/bin/node` |
| `python3` | ✅ | `/usr/local/bin/python3` |
| `uv` (Python pkg mgr) | ✅ | `/opt/homebrew/bin/uv` |
| `cargo` / `rustc` | ✅ | `~/.cargo/bin/` |
| `go` | ✅ | `/opt/homebrew/bin/go` |
| `tectonic` / `pdflatex` / `xelatex` | ❌ — **must install LaTeX engine** | — |

**Action:** `brew install tectonic` (single binary, zero TeX-Live install pain).

### GitHub accounts
- **`Mohit-5899`** (personal) — 120 repos total, mix of public/private
- **`MohitGrovio`** (Grovio work) — needs separate token / scope handling

### Local code base structure
```
/Users/mohitmandawat/Coding/
├── 2. QuantaAILabs-Personal Projects/   (27 subfolders, 5+ git repos)
├── 3. Logline OS/                       (2 git repos: logline-agent, logline.ai)
├── _plugin-forks/                       (1 git repo)
├── auto-resume-builder/                 (this project)
└── hoichoi-works/                       (1 folder)
```

Notable subfolders worth deep-scanning later:
- `MiliPortfoliowebsite` — possible existing portfolio
- `career-ops` (on GitHub, public, JS) — possible prior attempt at this exact problem
- `metatrader-mcp-server`, `AI-Youtube-Shorts-Generator`, `notebooklm-py`, `mindframe` — solid resume-worthy projects buried in the pile

### Recent GitHub activity (top 20 repos by `pushedAt`)
Heavy bias toward Python (~70%), TypeScript (~25%), with active work across trading, AI agents, content generation, and education domains. ~6 repos updated in the last 30 days — confirms continuous activity that the autopilot can mine.

---

## 2. OSS Resume + Portfolio Landscape

### Decision matrix

| Layer | Decision | Source / Repo |
|---|---|---|
| **Data schema** | **ADOPT** | [`jsonresume/resume-schema`](https://github.com/jsonresume/resume-schema) (MIT, 2.4k★, active) |
| **LaTeX renderer (JSON → Jake-style `.tex`)** | **BUILD** thin layer (~200 LOC, Jinja2) | Inspired by [`saadq/resumake.io`](https://github.com/saadq/resumake.io) templates |
| **PDF compile** | **ADOPT** | `tectonic` (single binary) |
| **Portfolio shell** | **ADOPT + extend** | [`RyanFitzgerald/devportfolio`](https://github.com/RyanFitzgerald/devportfolio) (Astro, 4.9k★, MIT) — but might also pivot to Next.js for Vercel-native fit |
| **GitHub data fetcher** | **BUILD** ~50 LOC | Pattern from [`lowlighter/metrics`](https://github.com/lowlighter/metrics) (16.6k★) |
| **Activity scheduler (Sunday cron)** | **ADOPT** macOS launchd | Coalesces missed runs on wake — [`launchd.info`](https://launchd.info/) |
| **Approval UI v1** | **BUILD** CLI (`questionary` + `rich`) | — |
| **Approval UI v2** | **ADOPT** [`python-telegram-bot`](https://github.com/python-telegram-bot/python-telegram-bot) | InlineKeyboard pattern |
| **AI-assisted bullet rewrites** | **BUILD** with Claude SDK | Copy prompt patterns from [`AmruthPillai/Reactive-Resume`](https://github.com/AmruthPillai/Reactive-Resume) (36.6k★) |
| **ATS scoring** | **ADOPT** [`srbhr/Resume-Matcher`](https://github.com/srbhr/Resume-Matcher) | Spacy + vector similarity |
| **MCP server (v2)** | **BUILD** | Tool surface inspired by [`michaelwybraniec/mcp-resume`](https://github.com/michaelwybraniec/mcp-resume) |

### Why NOT fork the big builders
- **Reactive Resume** (36.6k★) — full SaaS app w/ NestJS + Postgres + auth. Massive inheritance for a one-person tool.
- **OpenResume** (8.6k★, AGPL-3.0) — license forces source-share if hosted; the only valuable artifact is the ATS parser, which is reimplementable.
- **Resumake** (3.6k★) — UX-first, not data-first; we want headless.

---

## 3. Activity Tracking Architecture

### Primary signal: dual source
1. **GitHub GraphQL `contributionsCollection`** — single round trip returns commits, PRs, issues, reviews per repo for any date range (5,000 pts/hr personal limit, ~1pt per call). Captures all *pushed* work across all repos including private.
2. **Local `git log` scan** of `/Users/mohitmandawat/Coding/**/.git` — captures unpushed work and gives commit-message detail GraphQL omits.

### Optional Phase-2 enrichment
- **WakaTime API** (`/users/current/summaries`) — adds time-spent + language-mix signal that git log can't see. Free tier sufficient (data stored forever, only UI is 14-day-limited).
- **`muety/wakapi`** — self-hosted WakaTime backend if Mohit wants full data sovereignty.

### Skipped (not worth the complexity)
- ActivityWatch — broader scope (window titles, browser) but noisier; needs custom watchers
- File watchers (`watchdog`, `fswatch`, `chokidar`) — long-running daemon, FSEvents quirks, battery drain. Periodic scan wins.
- `git-quick-stats`, `onefetch`, `gitstats` — redundant w/ direct `git log` parsing

---

## 4. Scheduler — `launchd` is the only correct answer

cron skips runs when laptop is asleep. APScheduler needs a live process. **launchd coalesces missed runs and fires on next wake** — exactly the "laptop closed at 9am Sunday" scenario.

```xml
<!-- ~/Library/LaunchAgents/com.mohit.career-autopilot.plist -->
<key>StartCalendarInterval</key>
<dict>
  <key>Weekday</key><integer>0</integer>  <!-- Sunday -->
  <key>Hour</key><integer>9</integer>
  <key>Minute</key><integer>0</integer>
</dict>
```

Load via `launchctl load`. Production-ready in ~20 lines of XML.

---

## 5. LLM Prompting Patterns (Resume Bullet Generation)

### Prior art worth copying from
- **[`IvanIsCoding/ResuLLMe`](https://github.com/IvanIsCoding/ResuLLMe)** (~465★) — closest analog: freeform → JSON → LaTeX, OpenAI/Gemini.
- **[`olyaiy/resume-lm`](https://github.com/olyaiy/resume-lm)** — Next.js 15/React 19 tailoring app, good UI patterns reference.
- **[`Ztrimus/ResumeFlow`](https://github.com/Ztrimus/ResumeFlow)** — full pipeline JD→tailor→cover letter.
- **[`isjiajia01/job-ops`](https://github.com/isjiajia01/job-ops)** — most complete reference architecture.

### Bullet schema we'll use
```json
{
  "experience_id": "grovio_ai",
  "verb": "Built",
  "text": "Built LLM-driven multi-agent system serving Nk users...",
  "tech": ["GPT-4", "Claude", "LangChain"],
  "metric": "Nk users",
  "evidence_ids": ["commit:a1b2c3", "readme:grovio_repo#L42"]
}
```

### Anti-hallucination rules
1. **Closed-book grounding** — every bullet MUST cite an `evidence_id` pointing back into a real commit/README.
2. **Two-pass fact-check** — separate Claude call: "Given this bullet + evidence snippet, is this strictly supported? yes/no". Drop "no".
3. **Action-verb whitelist** — first token must be in curated list ("Built", "Architected", "Shipped"...).
4. **Tech + Metric regex gate** — bullet must contain ≥1 capitalized tech token AND ≥1 numeric.
5. Temperature 0.2; structured output schema with `strict: true`.

### Anthropic SDK win — prompt caching
- System + `profile.json` (8–20K tokens) → `cache_control: ephemeral`, 1-hour TTL.
- User block = JD text per call (uncached, varies).
- **~90% cost reduction** after first call within the cache window — critical when batch-tailoring resumes for multiple JDs.

Refs: [Anthropic prompt caching](https://docs.anthropic.com/en/docs/build-with-claude/prompt-caching), [structured outputs (Nov 2025)](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)

---

## 6. ATS Round-Trip Validation

**Pipeline:** compile LaTeX → PDF → run parser → diff extracted JSON vs `profile.json`. If sections/dates/bullets don't survive, fail the build.

- **[`srbhr/Resume-Matcher`](https://github.com/srbhr/Resume-Matcher)** — best JobScan clone (Spacy + vectors)
- **[`pyresparser`](https://github.com/it-shiny/pyresparser-resume-parser)** — classic NLTK/Spacy parser for round-trip
- **[`xitanggg/open-resume`](https://github.com/xitanggg/open-resume)** parser — TS, well-documented heuristics

**JobScan-equivalent score:** `len(jd_keywords ∩ resume_tokens) / len(jd_keywords)` weighted by TF-IDF.

---

## 7. MCP Server (v2 scope)

### Existing precedent
- [`michaelwybraniec/mcp-resume`](https://github.com/michaelwybraniec/mcp-resume) — recruiter-facing MCP
- [`shuklaji28/MCP_Resume`](https://github.com/shuklaji28/MCP_Resume) — minimal markdown starter
- [`run-llama/mcp_resume_screening`](https://github.com/run-llama/mcp_resume_screening) — recruiter-side (inverse)
- [`AndreaCadonna/resumake-mcp`](https://github.com/AndreaCadonna/resumake-mcp) — Resumake.io wrapper

### Draft tool surface
```
get_full_resume(format)                       → Resume
get_tailored_resume(jd, format, max_bullets)  → {resume, ats_score, keyword_match}
list_projects(filter)                         → [Project]
get_project(id)                               → ProjectDetail
get_skills_matrix()                           → {skill: {years, last_used, evidence_count}}
get_experience_entry(id)                      → Experience
search_evidence(query, k)                     → [EvidenceChunk]   # RAG over commits/READMEs
generate_cover_letter(jd, tone)               → {markdown, citations}
get_availability()                            → {open_to_work, locations, notice_period}
```

### Resources (read-only)
- `resume://master`
- `resume://latest.pdf`
- `portfolio://projects/{id}/readme`

### Auth
Per-client API key with scopes (`public:read`, `tailored:read`, `pii:read`). Rate-limit `get_tailored_resume` (expensive Claude call).

---

## 8. Privacy / Allowlist Strategy

Layered **opt-in** model — security through default-off:

1. **Per-repo `.career-autopilot.yaml`** at repo root:
   ```yaml
   include: true                # default false; explicit opt-in
   visibility: public           # public | resume-only | private
   tags: [ml, infra]
   highlight_bullets: 2
   redact: ["clientName", "internal-api-key"]
   ```
2. **Global allowlist** at `~/.career-autopilot/allowlist.yaml` (wins when stricter — defense in depth).
3. **Hard exclusions:** repos matching `private:true` on GitHub, names containing `wip|sandbox|nsfw|secret|personal-notes`, repos with no README → auto-skip with reason logged.
4. **PII scrubber pass** before any bullet enters `profile.json` — regex (emails/phones/keys) + [`detect-secrets`](https://github.com/Yelp/detect-secrets).
5. **LLM safety classifier (last resort)** — Haiku with rubric "professional / personal / sensitive / unclear", only as belt-and-suspenders on already-allowlisted repos. NEVER used to *include* something not allowlisted.

---

## 9. v1 vs v2 Scope Recommendation

### v1 — Personal MVP (target: 2–3 weekends, Mohit-only, local CLI)
- `profile.json` master file (JSON Resume schema, extended)
- `bin/weekly-digest` — walk allowlisted repos → collect commits since last run + README diffs → Claude (Haiku) with structured output → propose new bullets → human-approve via `git diff` on profile.json
- `bin/tailor <jd.txt>` — Claude (Sonnet, prompt-cached) → tailored bullets → render Jake Gutierrez LaTeX → compile PDF
- Round-trip ATS validator + Resume-Matcher keyword score gate
- Per-repo `.career-autopilot.yaml` opt-in
- launchd Sunday cron
- **No server, no MCP, no web UI.** All local; profile.json in private git repo.

### v2 — After v1 is dogfooded for ≥4 weeks
- MCP server exposing tool surface in §7 (HTTP transport, API-key auth, scoped)
- Portfolio site (Next.js + Vercel) consuming same `profile.json` + GitHub GraphQL for live projects
- Telegram bot approval UI
- Cover-letter generation, DOCX export (Pandoc)
- Evidence search/RAG

### Deferred indefinitely
- Auto-apply / recruiter outreach automation
- Multi-tenant SaaS (different product entirely)
- Mobile app
- Hosted version of the daemon

---

## 10. Open Questions for Mohit (need answers before Phase 3 plan)

1. **Are you OK with `profile.json` being committed to a private git repo?** (Yes is the simplest, gives version history + diff-based confirmations for free.)
2. **Should the v1 "approval UI" be CLI prompt or Telegram from day one?** (CLI ships faster; Telegram is more delightful but adds bot setup.)
3. **Both GitHub accounts (`Mohit-5899` + `MohitGrovio`) in scope?** Or personal only for v1?
4. **What's `Mohit-5899/career-ops`?** If it's a prior attempt, can I read it for ideas? If unrelated, can we rename this project to claim that name?
5. **Portfolio shell preference: Astro (`devportfolio` template) or Next.js (Vercel-native)?** I lean Next.js because Vercel deploy is one click and we can use the same Next.js codebase later for the v3 web approval dashboard.
6. **WakaTime — do you already use it?** If yes, free huge signal. If not, are you willing to install the editor plugin?
7. **`auto-resume-builder` as the OSS name when we open-source it?** Or something punchier (`career-autopilot`, `careerOps`, `resume-os`)?

---

## 11. Phase 2 Priorities

When you approve Phase 1, the Code Analysis phase will:
- Read source of: `jsonresume/resume-schema`, `lowlighter/metrics`, `IvanIsCoding/ResuLLMe`, `michaelwybraniec/mcp-resume`, `Mohit-5899/career-ops` (if relevant)
- Extract: schema spec, GitHub Actions workflow shape, Claude prompt patterns, MCP tool implementations
- Output: `docs/02_code_analysis.md` with concrete patterns we'll port

---

## References (consolidated)

**Resume builders / schemas:**
- https://github.com/jsonresume/resume-schema
- https://github.com/AmruthPillai/Reactive-Resume
- https://github.com/xitanggg/open-resume
- https://github.com/saadq/resumake.io
- https://github.com/jakegut/resume

**Activity tracking:**
- https://wakatime.com/developers
- https://github.com/wakatime/wakatime-cli
- https://github.com/muety/wakapi
- https://docs.github.com/en/graphql/reference/objects#contributionscollection
- https://docs.github.com/en/graphql/overview/resource-limitations
- https://launchd.info/

**LLM tailoring + ATS:**
- https://github.com/IvanIsCoding/ResuLLMe
- https://github.com/srbhr/Resume-Matcher
- https://github.com/olyaiy/resume-lm
- https://github.com/Ztrimus/ResumeFlow
- https://docs.anthropic.com/en/docs/build-with-claude/prompt-caching

**MCP:**
- https://github.com/michaelwybraniec/mcp-resume
- https://github.com/shuklaji28/MCP_Resume
- https://github.com/run-llama/mcp_resume_screening
- https://github.com/AndreaCadonna/resumake-mcp

**Portfolio:**
- https://github.com/RyanFitzgerald/devportfolio
- https://github.com/lowlighter/metrics
- https://github.com/anuraghazra/github-readme-stats

**Approval UI:**
- https://github.com/python-telegram-bot/python-telegram-bot
