"""Lightweight admin commands: /stats, /broadcast, /grant_premium."""
from __future__ import annotations

import logging

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from config import ADMIN_IDS
from services.db import admin_stats, set_tier

logger = logging.getLogger(__name__)
router = Router(name="admin")


def _is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


@router.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    if not _is_admin(message.from_user.id):
        return
    s = await admin_stats()
    text = (
        "📊 *Admin Stats*\n\n"
        f"👥 Users: *{s['users']}*\n"
        f"📄 Presentations: *{s['presentations']}* (today: {s['today_presentations']})\n"
        f"🎫 Open tickets: *{s['open_tickets']}*"
    )
    await message.answer(text, parse_mode="Markdown")


@router.message(Command("grant"))
async def cmd_grant(message: Message, command: CommandObject) -> None:
    """/grant <user_id> <tier>"""
    if not _is_admin(message.from_user.id):
        return
    if not command.args:
        await message.answer("Usage: /grant <user_id> <tier: free|standard|premium|business>")
        return
    parts = command.args.split()
    if len(parts) != 2 or not parts[0].isdigit():
        await message.answer("Usage: /grant <user_id> <tier>")
        return
    user_id = int(parts[0])
    tier = parts[1].lower()
    if tier not in {"free", "standard", "premium", "business"}:
        await message.answer("Tier must be: free / standard / premium / business")
        return
    await set_tier(user_id, tier)
    await message.answer(f"✅ User {user_id} tier set to {tier}.")


@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, command: CommandObject) -> None:
    """/broadcast <text> — sends to all known users."""
    if not _is_admin(message.from_user.id):
        return
    if not command.args:
        await message.answer("Usage: /broadcast <text>")
        return

    from services.db import DB_PATH  # local import to avoid top-level dep cycle
    import aiosqlite

    sent = 0
    failed = 0
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT id FROM users") as cur:
            async for row in cur:
                try:
                    await message.bot.send_message(int(row[0]), command.args)
                    sent += 1
                except Exception:  # noqa: BLE001
                    failed += 1
    await message.answer(f"📢 Broadcast: ✅ {sent}, ❌ {failed}")
