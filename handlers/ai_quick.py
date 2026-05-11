"""🧠 AI yordamida yaratish — single-question quick mode."""
from __future__ import annotations

import random

from aiogram import Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from i18n import t
from keyboards import main_menu_keyboard
from services.db import get_user, quota_remaining
from services.generator import run_generation_pipeline
from states import AiQuickStates

router = Router(name="ai_quick")


async def _ui_lang(user_id: int) -> str:
    row = await get_user(user_id)
    return (row or {}).get("ui_lang") or "uz"


async def start_ai_quick(message: Message, state: FSMContext, *,
                         user_id: int | None = None) -> None:
    if user_id is None:
        user_id = message.from_user.id
    ui_lang = await _ui_lang(user_id)
    if await quota_remaining(user_id) <= 0:
        from config import FREE_MONTHLY_QUOTA
        await message.answer(t("quota_exceeded", ui_lang, total=FREE_MONTHLY_QUOTA),
                             reply_markup=main_menu_keyboard(ui_lang))
        return
    await state.set_state(AiQuickStates.waiting_topic)
    await message.answer(t("ai_intro", ui_lang))


@router.message(AiQuickStates.waiting_topic)
async def receive_topic(message: Message, state: FSMContext) -> None:
    ui_lang = await _ui_lang(message.from_user.id)
    topic = (message.text or "").strip()
    if not topic or topic.startswith("/"):
        await message.answer(t("empty_topic", ui_lang))
        return

    # Smart defaults — language defaults to UI lang, sensible mid-values.
    smart_defaults = {
        "content_lang": ui_lang,
        "slide_count":  10,
        "words_per_slide": 60,
        "image_interval": 1,           # image on every slide
        "template_id": random.choice([1, 2, 3, 4, 5]),
    }

    await state.clear()
    await run_generation_pipeline(
        chat_message=message,
        bot=message.bot,
        user_id=message.from_user.id,
        ui_lang=ui_lang,
        topic=topic,
        content_lang=smart_defaults["content_lang"],
        slide_count=smart_defaults["slide_count"],
        words_per_slide=smart_defaults["words_per_slide"],
        image_interval=smart_defaults["image_interval"],
        template_id=smart_defaults["template_id"],
        source="ai",
    )
    await message.answer(t("again_prompt", ui_lang),
                         reply_markup=main_menu_keyboard(ui_lang))
