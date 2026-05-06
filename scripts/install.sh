#!/usr/bin/env bash
# One-time install for system tools needed by career-autopilot.
# Safe to re-run; brew skips already-installed packages.

set -euo pipefail

echo "→ Installing system tools via Homebrew…"
brew install tectonic tokei wakatime-cli

echo "→ Creating runtime directories…"
mkdir -p ~/.career-autopilot/{scans,state,logs,cache,proposals}

echo "→ Syncing Python dependencies…"
cd "$(dirname "$0")/.."
uv sync --extra dev

echo "→ Verifying installation…"
uv run career-autopilot doctor

echo
echo "✓ Done. Next steps:"
echo "  1. cp .env.example .env  &&  edit .env with real values"
echo "  2. Set up WakaTime in your editor: https://wakatime.com/plugins"
echo "  3. Create a Telegram bot via @BotFather, paste token into .env"
