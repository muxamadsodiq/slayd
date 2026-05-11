"""Inline main-menu dispatcher.

Every main-menu button has callback_data `nav_<key>`. This router handles all
of them and routes to the right entry function.
"""
from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import FREE_MONTHLY_QUOTA
from i18n import t
from keyboards import main_menu_keyboard
from services.db import get_user
from handlers import (
    ai_quick,
    file_to_slides,
    info_screens,
    manual_presentation,
    my_presentations,
    presentation,
    support,
    text_to_slides,
)

logger = logging.getLogger(__name__)
router = Router(name="main_menu")


async def _ui_lang(user_id: int) -> str:
    row = await get_user(user_id)
    return (row or {}).get("ui_lang") or "uz"


async def _show_main_menu(chat_message: Message, user_id: int) -> None:
    ui_lang = await _ui_lang(user_id)
    await chat_message.answer(
        t("welcome", ui_lang,
          name=chat_message.chat.first_name or "",
          quota=FREE_MONTHLY_QUOTA),
        reply_markup=main_menu_keyboard(ui_lang),
    )


@router.message(Command("menu"))
async def cmd_menu(message: Message, state: FSMContext) -> None:
    await state.clear()
    await _show_main_menu(message, message.from_user.id)


@router.callback_query(F.data.startswith("nav_"))
async def cb_nav(query: CallbackQuery, state: FSMContext) -> None:
    """Dispatch top-level navigation. Clears any in-flight FSM first."""
    await query.answer()
    await state.clear()

    user_id = query.from_user.id
    chat_msg = query.message
    key = query.data[4:]  # strip "nav_"

    try:
        if key == "create":
            await manual_presentation.start_manual_presentation_flow(chat_msg, state, user_id=user_id)
        elif key == "ai":
            await presentation.start_presentation_flow(chat_msg, state, user_id=user_id)
        elif key == "text":
            await text_to_slides.start_text_to_slides(chat_msg, state, user_id=user_id)
        elif key == "file":
            await file_to_slides.start_file_to_slides(chat_msg, state, user_id=user_id)
        elif key == "support":
            await support.start_support(chat_msg, state, user_id=user_id)
        elif key == "templates":
            await info_screens.show_template_catalog(chat_msg, user_id=user_id)
        elif key == "my":
            await my_presentations.show_my_presentations(chat_msg, user_id=user_id)
        elif key == "recent":
            await my_presentations.show_recent_files(chat_msg, user_id=user_id)
        elif key == "premium":
            await info_screens.show_premium(chat_msg, user_id=user_id)
        elif key == "help":
            await info_screens.show_help(chat_msg, user_id=user_id)
        elif key == "share":
            await info_screens.show_referral(chat_msg, user_id=user_id)
        elif key == "settings":
            await info_screens.show_settings(chat_msg, user_id=user_id)
        elif key == "samples":
            await info_screens.show_samples(chat_msg, user_id=user_id)
        else:
            logger.warning("Unknown nav key: %s", key)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Nav handler failed: %s", exc)


@router.message()
async def fallback_text(message: Message, state: FSMContext) -> None:
    """Anything typed outside a flow → show the inline main menu again."""
    # If user is in any FSM state, ignore (other routers handle it).
    if await state.get_state() is not None:
        return
    if message.text and message.text.startswith("/"):
        return  # commands routed elsewhere
    await _show_main_menu(message, message.from_user.id)
