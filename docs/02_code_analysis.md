# Phase 2 — Code Analysis

**Date:** 2026-05-06
**Status:** Complete, approved by Mohit
**Method:** 4 parallel agents reading source of: `jsonresume/resume-schema`, `IvanIsCoding/ResuLLMe`, `saadq/resumake.io`, `python-telegram-bot` examples, GitHub GraphQL docs, launchd manpages

---

## 1. JSON Resume Schema — Adopt + Extend

### Key finding
Every object in the schema is `additionalProperties: true`. **Custom fields are first-class citizens** — no `x-` prefix needed (per [resume-schema#416](https://github.com/jsonresume/resume-schema/issues/416)). Themes ignore unknown fields.

### Our extension strategy
Single namespaced object `x_autopilot` per item. Cleanly separable, prevents collisions, strippable at render-time.

```json
{
  "work": [{
    "name": "Grovio AI", "position": "AI Engineer", ...,
    "highlights": ["Built ...", "Improved ..."],
    "x_autopilot": {
      "privacy": "public",
      "source": "manual|git_log|wakatime|github_api|llm_generated",
      "highlights_meta": [
        {"evidence_ids": [{"kind": "commit", "sha": "a1b2", "url": "..."}],
         "confidence": 0.92, "metric": "p95 -38%", "last_verified_at": "..."}
      ]
    }
  }],
  "projects": [{ ..., "x_autopilot": { "privacy": "private", ... } }],
  "meta": { "x_autopilot": { "profile_id": "mohit", "schema_version": "0.1" } }
}
```

### Validator
**`jsonschema`** (Draft-07, vendored upstream `schema.json` pinned by SHA) + **Pydantic v2** for our extension types. Skip `jsonresume-validator` PyPI pkg (abandoned 2017) and `resumeschema` (thin wrapper).

### Render-time middleware
Strip every `x_autopilot.*` key + filter items where `privacy != "public"` BEFORE handing to LaTeX renderer. Never trust theme to filter.

---

## 2. JSON-to-LaTeX Renderer — Jinja2 with Custom Delimiters

### Pattern (canonical, from ResuLLMe `src/templates/__init__.py:24-36`)
```python
jinja2.Environment(
    block_start_string=r"\BLOCK{", block_end_string="}",
    variable_start_string=r"\VAR{", variable_end_string="}",
    comment_start_string=r"\#{",   comment_end_string="}",
    line_statement_prefix="%-", line_comment_prefix="%#",
    trim_blocks=True, lstrip_blocks=True, autoescape=False,
    undefined=jinja2.StrictUndefined,
)
```

**Why this delimiter set:** default `{{ }}` collides with LaTeX `{}` grouping. `\VAR{}` looks like a LaTeX command, so the template still type-checks visually as LaTeX. `%-` line statements are LaTeX comments when the file is opened directly — the raw `.tex.j2` still compiles to a placeholder PDF for design iteration.

### Improved escape function (over ResuLLMe's overzealous version)

```python
# src/career_autopilot/render/escape.py
_LATEX_SPECIAL = {
    "\\": r"\textbackslash{}",   # MUST be first
    "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
    "_": r"\_", "{": r"\{", "}": r"\}",
    "~": r"\textasciitilde{}", "^": r"\^{}",
    "\xA0": "~",
}

def escape_latex(s): return "".join(_LATEX_SPECIAL.get(c, c) for c in s)
def escape_url(s): return s.replace("%", r"\%").replace("#", r"\#")  # \href handles rest

def escape_tree(data, _url_keys=frozenset({"url", "website", "link", "homepage"})):
    if isinstance(data, dict):
        return {k: (escape_url(v) if k in _url_keys and isinstance(v, str)
                    else escape_tree(v)) for k, v in data.items()}
    if isinstance(data, list): return [escape_tree(x) for x in data]
    if isinstance(data, str): return escape_latex(data)
    return data
```

**Improvements over ResuLLMe:**
- Drops the over-eager `-` → `{-}` and `[` → `{[}` rewrites (ugly date ranges)
- Adds URL-aware path so `https://x.com/foo_bar` doesn't break in `\href{}`
- StrictUndefined fails fast on missing keys

### Tectonic compile pipeline

```python
def compile_tex(tex: str, *, cache_dir: Path | None = None, timeout=60) -> bytes:
    with tempfile.TemporaryDirectory() as td:
        tex_file = Path(td) / "resume.tex"
        tex_file.write_text(tex, encoding="utf-8")
        cmd = ["tectonic", "-X", "compile", "--outdir", td, "--keep-logs",
               "-Z", "continue-on-errors", str(tex_file)]
        env = {"TECTONIC_CACHE_DIR": str(cache_dir)} if cache_dir else None
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
        if proc.returncode != 0: raise LatexCompileError(...)
        return (Path(td) / "resume.pdf").read_bytes()
```

**Two-layer cache:** (1) Tectonic font/package cache at `~/.cache/career-autopilot/tectonic` (saves 1.5–3s cold), (2) Output cache by `sha256(tex_string + tectonic_version)` → PDF bytes (saves ~1s on repeat).

---

## 3. Telegram Bot — Multi-Select Checklist Pattern

### Reference: `python-telegram-bot/examples/arbitrarycallbackdatabot.py` + `inlinekeyboard.py`

### State model: `chat_data` dict (persisted via `PicklePersistence`)
Simpler than arbitrary callback data for our small fixed item set. `callback_data="toggle:7"` is well under the 64-byte Telegram limit.

```python
async def send_checklist(update, context):
    items = context.bot_data["this_week"]
    context.chat_data["selected"] = {i: False for i in range(len(items))}
    await update.effective_chat.send_message(
        "This week's activity:", reply_markup=render(items, context.chat_data["selected"]))

def render(items, selected):
    rows = [[InlineKeyboardButton(
        f"{'[x]' if selected[i] else '[ ]'} {it['repo']} — {it['summary']}",
        callback_data=f"toggle:{i}")] for i, it in enumerate(items)]
    rows.append([InlineKeyboardButton("Save selected", callback_data="save"),
                 InlineKeyboardButton("Skip", callback_data="skip")])
    return InlineKeyboardMarkup(rows)

async def on_button(update, context):
    q = update.callback_query; await q.answer()
    if q.data.startswith("toggle:"):
        i = int(q.data.split(":")[1])
        context.chat_data["selected"][i] ^= True
        await q.edit_message_reply_markup(reply_markup=render(...))
    elif q.data == "save":
        chosen = [items[i] for i, on in selected.items() if on]
        append_to_profile_json(chosen)
        await q.edit_message_text(f"Saved {len(chosen)} items.")
        context.application.stop_running()  # PTB ≥ 20.0
```

### One-shot bot pattern
`Application.run_polling()` + `stop_running()` from inside Save/Skip handler. JobQueue timeout of 30 min auto-exits if no response.

### Bot setup (one-time, manual)
1. Message [@BotFather](https://t.me/BotFather), `/newbot`, save token (`123456:ABC-...`)
2. Message your new bot once, then `curl https://api.telegram.org/bot<TOKEN>/getUpdates` → `result[0].message.chat.id`
3. **Bot cannot DM you until you've messaged it once** (Telegram safety rule)

### Edge cases
- `query.answer()` must run within 15s
- Per-week marker file `~/.career-autopilot/state/2026-W18.done` for idempotency
- Markdown escaping: `parse_mode=None` for checklist OR `telegram.helpers.escape_markdown(text, version=2)`
- Token in `~/.career-autopilot/config.toml` `chmod 600`, never commit

---

## 4. macOS launchd — Modern API (`bootstrap`, not `load`)

### Plist
`~/Library/LaunchAgents/com.mohit.career-autopilot.plist`

```xml
<dict>
    <key>Label</key><string>com.mohit.career-autopilot</string>
    <key>ProgramArguments</key>
    <array>
        <string>/Users/mohitmandawat/.career-autopilot/.venv/bin/python</string>
        <string>-m</string><string>career_autopilot.weekly</string>
    </array>
    <key>StartCalendarInterval</key>
    <dict><key>Weekday</key><integer>0</integer>
          <key>Hour</key><integer>9</integer>
          <key>Minute</key><integer>0</integer></dict>
    <key>RunAtLoad</key><false/>
    <key>StandardOutPath</key><string>/Users/mohitmandawat/.career-autopilot/logs/stdout.log</string>
    <key>StandardErrorPath</key><string>/Users/mohitmandawat/.career-autopilot/logs/stderr.log</string>
    <key>EnvironmentVariables</key>
    <dict><key>PATH</key><string>/usr/local/bin:/usr/bin:/bin:/opt/homebrew/bin</string></dict>
    <key>WorkingDirectory</key><string>/Users/mohitmandawat/.career-autopilot</string>
    <key>ProcessType</key><string>Background</string>
</dict>
```

### Install / test / uninstall
```bash
# Install
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.mohit.career-autopilot.plist
launchctl enable    gui/$(id -u)/com.mohit.career-autopilot

# Test fire NOW (don't wait for Sunday)
launchctl kickstart -k gui/$(id -u)/com.mohit.career-autopilot

# Uninstall
launchctl bootout gui/$(id -u)/com.mohit.career-autopilot
rm ~/Library/LaunchAgents/com.mohit.career-autopilot.plist
```

### Why `launchd` > `cron` on macOS
- **Sleep coalescing:** if laptop is asleep at trigger time, launchd fires **once at next wake**. cron silently skips.
- launchd handles env, logging, working dir, process supervision natively
- Apple has signaled cron deprecation

### Edge cases
- `StandardOutPath` directory MUST exist before `bootstrap` (else exit 78)
- `PATH` is empty by default — set explicitly
- Daylight savings shifts fire time by 1h twice/year (acceptable for weekly job)
- Don't put plist in iCloud-synced paths

---

## 5. Activity Scanner — Dual-Source (GitHub GraphQL + Local `git log`)

### GitHub GraphQL `contributionsCollection` (single round trip)
```graphql
query WeeklyActivity($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions, totalPullRequestContributions, totalIssueContributions
      commitContributionsByRepository(maxRepositories: 100) {
        repository { nameWithOwner url isPrivate primaryLanguage { name } }
        contributions(first: 100) { totalCount nodes { occurredAt commitCount } }
      }
      pullRequestContributionsByRepository(maxRepositories: 100) { ... }
      issueContributionsByRepository(maxRepositories: 100) { ... }
      pullRequestReviewContributionsByRepository(maxRepositories: 100) { ... }
    }
  }
}
```

**Note:** `commitContributions.contributions.nodes` returns daily *aggregates* (date + count), not SHAs. For SHAs/files of unscanned-locally repos, follow up per repo with `repository(...).defaultBranchRef.target ... Commit.history(...)`.

### Client choice: `gh api graphql` shellout
Auth already wired (token in keyring), built-in retry + pagination, zero deps in cron. Wrap in thin `GitHubClient` for future portability.

### Local git scan
```bash
# Discover repos (prune node_modules/venv)
find /Users/mohitmandawat/Coding -type d -name .git \
  -not -path '*/node_modules/*' -not -path '*/.venv/*' -prune

# Per-repo log (parseable, all branches)
git -C "$REPO" log \
  --since="$WEEK_START" --until="$WEEK_END" \
  --author="aiguru20052024@gmail.com" \
  --all --no-merges \
  --pretty=format:'%H%x1f%aI%x1f%ae%x1f%an%x1f%s%x1e' \
  --name-status -M -C
```

`\x1f` (Unit Separator) between fields, `\x1e` (Record Separator) between records — tab-safe.

### Dedup by canonical URL
```
canonical(url) = lowercase(host + path), strip ".git"/trailing-slash → "github.com/mohit-5899/auto-resume-builder"
```
Merge order: GraphQL seeds → local git enriches commits/files → README/languages/WakaTime enrich.

### Privacy filter — opt-IN by default
Per repo `.career-autopilot.yaml`:
```yaml
include: true              # default false (no file = excluded)
visibility: public         # public | private (private = scan but don't surface name)
tags: [llm, infra]
exclude_paths: [secrets/]
notes: "Client work — paraphrase only"
```
Missing file → record `{included: false, reason: "no .career-autopilot.yaml"}` in audit log.

### Storage
`~/.career-autopilot/scans/2026-W18.json` (ISO-week). `O_CREAT | O_EXCL` — refuse overwrite. Symlink `latest.json` → newest. Commit to private `career-autopilot-data` repo for off-machine durability.

### Edge cases
Renamed/transferred repos (use repo node ID), force-pushed history (snapshots are immutable), shallow clones, submodules, worktrees, email aliases, monorepos (cap files/commit), GitHub secondary rate limits.

---

## 6. Synthesis — What v1 Code Looks Like

```
career-autopilot/
├── pyproject.toml                  # uv-managed
├── .env.example                    # TELEGRAM_TOKEN, ANTHROPIC_KEY, WAKATIME_KEY (opt)
├── CLAUDE.md
├── docs/
├── templates/
│   ├── jake.tex.j2                 # Jinja2 version of resume_master.tex
│   └── resume_master.tex           # original (reference)
├── data/
│   ├── profile.json                # canonical (gitignored, separate private repo)
│   ├── profile.example.json        # checked in (skeleton)
│   └── profile.schema.json         # our JSON Resume + x_autopilot extensions
├── src/career_autopilot/
│   ├── __init__.py
│   ├── config.py                   # load .env, paths, secrets
│   ├── data/
│   │   ├── schema.py               # Pydantic v2 models
│   │   ├── loader.py               # read/write profile.json with validation
│   │   └── strip.py                # strip x_autopilot for renderer
│   ├── render/
│   │   ├── escape.py               # escape_latex, escape_url, escape_tree
│   │   ├── renderer.py             # Jinja2 env + render_resume()
│   │   └── compile.py              # tectonic subprocess wrapper
│   ├── scan/
│   │   ├── discover.py             # find local .git dirs
│   │   ├── git_log.py              # parse git log per repo
│   │   ├── github.py               # gh api graphql wrapper
│   │   ├── wakatime.py             # WakaTime summaries (optional)
│   │   ├── privacy.py              # .career-autopilot.yaml parser
│   │   └── merge.py                # dedup by canonical URL
│   ├── llm/
│   │   ├── prompts.py              # bullet generation, fact-check
│   │   ├── tailor.py               # Claude SDK with prompt caching
│   │   └── verify.py               # two-pass anti-hallucination
│   ├── digest/
│   │   ├── compose.py              # week's activity → checklist payload
│   │   └── telegram.py             # python-telegram-bot one-shot
│   ├── scheduler/
│   │   └── launchd.py              # plist install/uninstall/test
│   └── cli.py                      # `career-autopilot scan|tailor|digest|build`
├── tests/
│   ├── render/  scan/  llm/  digest/
│   └── fixtures/
├── portfolio/                      # Next.js 16 app (v2 — defer)
└── scripts/
    ├── install.sh                  # brew install tectonic + uv sync + launchd setup
    └── one-shot-digest.sh          # launchd entry point
```

---

## 7. Decisions Locked

| Layer | Choice | Why |
|---|---|---|
| Data schema | JSON Resume + `x_autopilot` namespace | Standard, additionalProperties=true |
| Validator | `jsonschema` + Pydantic v2 | Active, Draft-07 |
| Renderer | Jinja2 w/ `\VAR{}`/`\BLOCK{}` delimiters | Canonical pattern, no LaTeX collision |
| LaTeX engine | `tectonic` | Single binary, no TeX-Live install pain |
| Activity source | GitHub GraphQL + local `git log` | Catches unpushed work + GraphQL=1 round trip |
| WakaTime | Optional enrichment | If `WAKATIME_API_KEY` set, use it |
| Approval UI | `python-telegram-bot` chat_data + InlineKeyboard | Mobile-first per Mohit's request |
| Scheduler | macOS launchd `gui/$(id -u)` | Survives sleep, modern API |
| Privacy | Per-repo `.career-autopilot.yaml`, opt-IN | Default-off safety |
| LLM | Anthropic Claude (Sonnet for tailoring, Haiku for digest) | Prompt caching = ~90% savings |
| Storage | `~/.career-autopilot/` + private git for `profile.json` | Local-first, version controlled |

**Phase 2 complete. Proceeding to Phase 3 plan.**
