# career-autopilot

Personal career autopilot — auto-updates your resume + portfolio from your coding activity, with weekly Sunday confirmation on Telegram.

> **Status:** Pre-alpha (M0 bootstrap complete). Single-user (Mohit) for v1. OSS release planned post-dogfooding.

## What it does

1. Quietly watches your local + GitHub coding activity all week
2. Every Sunday 9 AM, sends a Telegram checklist: *"You worked on X, Y, Z this week — pick what to add to your resume"*
3. You tap to confirm; selected items become resume bullets in `data/profile.json`
4. Run `career-autopilot build` → produces a tailored LaTeX → PDF resume
5. Run `career-autopilot tailor jd.txt` → tailored variant for a specific job description with ATS score

## Quick start (dev)

```bash
# 1. Install system tools (one-time)
brew install tectonic tokei wakatime-cli

# 2. Install Python deps
uv sync

# 3. Verify everything is wired up
uv run career-autopilot version
uv run career-autopilot doctor
uv run pytest
```

## Architecture

See `docs/03_plan.md` for the full implementation plan and `CLAUDE.md` for the working agreement.

## Privacy

- All data (`data/profile.json`) lives locally; this repo will be **private** on GitHub
- Per-repo opt-in via `.career-autopilot.yaml` — repos without this file are silently ignored
- LLM calls go through OpenRouter; you can self-host models for full sovereignty
