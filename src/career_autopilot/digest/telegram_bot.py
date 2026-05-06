"""One-shot Telegram bot — sends the weekly checklist, collects toggles,
then exits when the user taps Save or Skip (or the timeout fires).
"""

from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass
from pathlib import Path

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CallbackQueryHandler,
    ContextTypes,
)

from career_autopilot.digest.compose import (
    ChecklistItem,
    compose_checklist,
    header_message,
)
from career_autopilot.digest.profile_writer import append_bullets_to_profile
from career_autopilot.llm.models import WeeklyProposals


@dataclass(frozen=True)
class DigestResult:
    saved: int
    skipped: bool
    timed_out: bool


# Module-level state passed via Application.bot_data on each run.
_RESULT: DigestResult | None = None


async def _on_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    global _RESULT
    query = update.callback_query
    if query is None or query.data is None:
        return
    await query.answer()

    items: list[ChecklistItem] = context.bot_data["items"]
    profile_path: Path = context.bot_data["profile_path"]
    selected: dict[int, bool] = context.chat_data.setdefault(
        "selected", {i.index: False for i in items}
    )

    data = query.data

    if data.startswith("toggle:"):
        idx = int(data.split(":", 1)[1])
        selected[idx] = not selected.get(idx, False)
        await query.edit_message_reply_markup(reply_markup=_render_kb(items, selected))
        return

    if data == "save":
        chosen_bullets = [i.bullet for i in items if selected.get(i.index, False)]
        if chosen_bullets:
            _, touched = append_bullets_to_profile(profile_path, chosen_bullets)
            await query.edit_message_text(
                f"✅ Saved {len(chosen_bullets)} bullet(s) to "
                f"`{', '.join(sorted(set(touched))[:3])}` in profile.json.",
                parse_mode=None,
            )
        else:
            await query.edit_message_text("✓ Nothing selected. Profile unchanged.")
        _RESULT = DigestResult(
            saved=len(chosen_bullets), skipped=False, timed_out=False
        )
        context.application.stop_running()
        return

    if data == "skip":
        await query.edit_message_text("⏭ Skipped this week.")
        _RESULT = DigestResult(saved=0, skipped=True, timed_out=False)
        context.application.stop_running()
        return


def _render_kb(items: list[ChecklistItem], selected: dict[int, bool]) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                f"{'☑' if selected.get(i.index, False) else '☐'} {i.label}",
                callback_data=f"toggle:{i.index}",
            )
        ]
        for i in items
    ]
    rows.append(
        [
            InlineKeyboardButton("💾 Save selected", callback_data="save"),
            InlineKeyboardButton("⏭ Skip", callback_data="skip"),
        ]
    )
    return InlineKeyboardMarkup(rows)


async def _kickoff(app: Application) -> None:
    chat_id = app.bot_data["chat_id"]
    items: list[ChecklistItem] = app.bot_data["items"]
    proposals: WeeklyProposals = app.bot_data["proposals"]

    if not items:
        await app.bot.send_message(
            chat_id=chat_id, text=header_message(proposals, items)
        )
        # No items → nothing to do; let the timeout fire.
        return

    await app.bot.send_message(
        chat_id=chat_id,
        text=header_message(proposals, items),
        reply_markup=_render_kb(items, {i.index: False for i in items}),
        parse_mode="Markdown",
    )


async def _timeout_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    global _RESULT
    _RESULT = DigestResult(saved=0, skipped=False, timed_out=True)
    context.application.stop_running()


def run_digest(
    proposals: WeeklyProposals,
    profile_path: Path,
    *,
    bot_token: str | None = None,
    chat_id: int | str | None = None,
    timeout_seconds: int = 1800,
) -> DigestResult:
    """Run the bot synchronously. Blocks until user responds or timeout."""
    global _RESULT
    _RESULT = None

    bot_token = bot_token or os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = chat_id or os.environ.get("TELEGRAM_CHAT_ID")
    if not bot_token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN not set")
    if not chat_id:
        raise RuntimeError("TELEGRAM_CHAT_ID not set (message your bot once first)")

    items = compose_checklist(proposals)

    async def _post_init(app: Application) -> None:
        app.bot_data["chat_id"] = int(chat_id)
        app.bot_data["items"] = items
        app.bot_data["proposals"] = proposals
        app.bot_data["profile_path"] = profile_path
        app.job_queue.run_once(_timeout_job, when=timeout_seconds)
        await _kickoff(app)

    app = (
        ApplicationBuilder()
        .token(bot_token)
        .post_init(_post_init)
        .build()
    )
    app.add_handler(CallbackQueryHandler(_on_button))

    # PTB's run_polling() manages its own event loop.
    try:
        app.run_polling(stop_signals=None, close_loop=False)
    except RuntimeError:
        # If we're already inside an event loop (e.g. tests), drive it manually.
        asyncio.run(_run_in_loop(app))

    return _RESULT or DigestResult(saved=0, skipped=False, timed_out=True)


async def _run_in_loop(app: Application) -> None:
    """Fallback runner for environments that already have an event loop."""
    await app.initialize()
    await app.start()
    try:
        await app.updater.start_polling()
        # block until stop_running() is called
        while app.running:
            await asyncio.sleep(0.5)
    finally:
        if app.updater.running:
            await app.updater.stop()
        await app.stop()
        await app.shutdown()
