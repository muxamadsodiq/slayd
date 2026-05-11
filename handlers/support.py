"""👨‍💻 Operatorga murojaat — forward tickets to admin chat(s)."""
from __future__ import annotations

import logging

from aiogram import Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from config import ADMIN_IDS, SUPPORT_CHAT_ID
from i18n import t
from keyboards import main_menu_keyboard
from services.db import create_ticket, get_user
from states import SupportStates

logger = logging.getLogger(__name__)
router = Router(name="support")


async def _ui_lang(user_id: int) -> str:
    row = await get_user(user_id)
    return (row or {}).get("ui_lang") or "uz"


async def start_support(message: Message, state: FSMContext, *,
                        user_id: int | None = None) -> None:
    if user_id is None:
        user_id = message.from_user.id
    ui_lang = await _ui_lang(user_id)
    await state.set_state(SupportStates.waiting_message)
    await message.answer(t("support_intro", ui_lang), parse_mode="Markdown")


@router.message(SupportStates.waiting_message)
async def receive_support_message(message: Message, state: FSMContext) -> None:
    ui_lang = await _ui_lang(message.from_user.id)
    body = (message.text or message.caption or "").strip()
    if not body:
        await message.answer(t("invalid_choice", ui_lang))
        return

    ticket_id = await create_ticket(message.from_user.id, body)
    await state.clear()

    targets: set[int] = set()
    if SUPPORT_CHAT_ID:
        targets.add(SUPPORT_CHAT_ID)
    targets.update(ADMIN_IDS)

    header = t(
        "support_admin_header", "uz",
        ticket_id=ticket_id,
        name=message.from_user.full_name or "—",
        user_id=message.from_user.id,
        username=message.from_user.username or "—",
    )
    full = f"{header}\n\n{body}"
    for tgt in targets:
        try:
            await message.bot.send_message(tgt, full, parse_mode="Markdown")
        except Exception as exc:  # noqa: BLE001
            logger.warning("Could not forward ticket to %s: %s", tgt, exc)

    await message.answer(
        t("support_ack", ui_lang, ticket_id=ticket_id),
        reply_markup=main_menu_keyboard(ui_lang),
    )
