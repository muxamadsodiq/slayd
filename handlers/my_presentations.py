"""🗂 Mening prezentatsiyalarim + ⭐️ Tayyor fayllar."""
from __future__ import annotations

import logging

from aiogram import Router
from aiogram.types import Message

from i18n import t
from services.db import get_user, list_presentations

logger = logging.getLogger(__name__)
router = Router(name="my_presentations")


async def _ui_lang(user_id: int) -> str:
    row = await get_user(user_id)
    return (row or {}).get("ui_lang") or "uz"


def _format_row(row: dict, idx: int) -> str:
    template_names = {1: "Aurora", 2: "Sunset", 3: "Forest", 4: "Midnight", 5: "Ocean"}
    template = template_names.get(int(row.get("template_id") or 0), "—")
    created = (row.get("created_at") or "")[:10]
    return (
        f"*{idx}.* {row['topic']}\n"
        f"   📄 {row['slide_count']} slayd · 🎨 {template} · 📅 {created}"
    )


async def show_my_presentations(message: Message, *,
                                user_id: int | None = None) -> None:
    if user_id is None:
        user_id = message.from_user.id
    ui_lang = await _ui_lang(user_id)
    rows = await list_presentations(user_id, limit=10)
    if not rows:
        await message.answer(t("my_empty", ui_lang))
        return

    body = t("my_title", ui_lang) + "\n\n" + "\n\n".join(
        _format_row(r, i) for i, r in enumerate(rows, start=1)
    )
    await message.answer(body, parse_mode="Markdown")

    for row in rows[:5]:
        fid = row.get("file_id")
        if fid:
            try:
                await message.bot.send_document(message.chat.id, fid,
                                                caption=f"📊 {row['topic']}")
            except Exception as exc:  # noqa: BLE001 — file_id can expire
                logger.debug("Could not re-send file %s: %s", fid, exc)


async def show_recent_files(message: Message, *,
                            user_id: int | None = None) -> None:
    if user_id is None:
        user_id = message.from_user.id
    ui_lang = await _ui_lang(user_id)
    rows = await list_presentations(user_id, limit=20, since_days=7)
    rows = [r for r in rows if r.get("file_id")]

    if not rows:
        await message.answer(t("recent_empty", ui_lang))
        return

    await message.answer(t("recent_title", ui_lang))
    for row in rows[:10]:
        try:
            await message.bot.send_document(message.chat.id, row["file_id"],
                                            caption=f"📊 {row['topic']}")
        except Exception as exc:  # noqa: BLE001
            logger.debug("Could not re-send recent file: %s", exc)
