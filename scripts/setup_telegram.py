"""One-time setup helper: verify Telegram bot token works and auto-detect chat_id.

Run with: uv run python scripts/setup_telegram.py
Reads TELEGRAM_BOT_TOKEN from .env, calls getMe to verify, calls getUpdates
to find your chat_id from your most recent message to the bot.
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from telegram import Bot
from telegram.error import Forbidden, InvalidToken, NetworkError


async def main() -> int:
    load_dotenv()
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        print("✗ TELEGRAM_BOT_TOKEN not set in .env")
        return 1

    bot = Bot(token=token)

    try:
        me = await bot.get_me()
    except (InvalidToken, Forbidden) as e:
        print(f"✗ Token rejected: {e}")
        return 2
    except NetworkError as e:
        print(f"✗ Network error: {e}")
        return 3

    print(f"✓ Bot authenticated: @{me.username} ({me.first_name})")
    print(f"  link: https://t.me/{me.username}")

    print("\nLooking for your chat_id from recent messages…")
    updates = await bot.get_updates(limit=10, timeout=5)

    if not updates:
        print(
            "\n⚠  No messages found. To proceed:\n"
            f"  1. Open https://t.me/{me.username} on your phone\n"
            "  2. Tap Start, or send any message (e.g. 'hi')\n"
            "  3. Re-run this script"
        )
        return 4

    chat_ids = sorted(
        {
            u.message.chat.id
            for u in updates
            if u.message and u.message.chat and u.message.chat.type == "private"
        }
    )

    if not chat_ids:
        print("⚠  No private-chat messages found. Send a message to the bot first.")
        return 5

    chat_id = chat_ids[-1]
    print(f"✓ Detected chat_id: {chat_id}")

    env_path = Path(__file__).resolve().parent.parent / ".env"
    if env_path.exists():
        text = env_path.read_text()
        new = []
        replaced = False
        for line in text.splitlines():
            if line.startswith("TELEGRAM_CHAT_ID="):
                new.append(f"TELEGRAM_CHAT_ID={chat_id}")
                replaced = True
            else:
                new.append(line)
        if not replaced:
            new.append(f"TELEGRAM_CHAT_ID={chat_id}")
        env_path.write_text("\n".join(new) + "\n")
        env_path.chmod(0o600)
        print(f"✓ Wrote TELEGRAM_CHAT_ID={chat_id} to .env")

    print(f"\nReady. Try: uv run career-autopilot digest --week 2026-05-06")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
