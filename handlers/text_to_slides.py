"""📄 Matndan slide qilish — paste text, get slides."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import TIER_QUOTAS
from i18n import t
from keyboards import (
    main_menu_keyboard,
    slide_count_keyboard,
    template_keyboard,
)
from services.db import get_user, quota_remaining
from services.generator import run_generation_pipeline
from services.groq_service import suggest_topic_from_text
from states import TextToSlidesStates

router = Router(name="text_to_slides")


MAX_CHARS_BY_TIER = {
    "free":     2_000,
    "standard": 10_000,
    "premium":  40_000,
    "business": 60_000,
}


async def _ui_lang(user_id: int) -> str:
    row = await get_user(user_id)
    return (row or {}).get("ui_lang") or "uz"


async def _tier(user_id: int) -> str:
    row = await get_user(user_id)
    return (row or {}).get("tier") or "free"


async def start_text_to_slides(message: Message, state: FSMContext, *,
                               user_id: int | None = None) -> None:
    if user_id is None:
        user_id = message.from_user.id
    ui_lang = await _ui_lang(user_id)
    if await quota_remaining(user_id) <= 0:
        from config import FREE_MONTHLY_QUOTA
        await message.answer(t("quota_exceeded", ui_lang, total=FREE_MONTHLY_QUOTA),
                             reply_markup=main_menu_keyboard(ui_lang))
        return
    tier = await _tier(user_id)
    max_chars = MAX_CHARS_BY_TIER.get(tier, 2000)

    await state.set_state(TextToSlidesStates.waiting_text)
    await state.update_data(max_chars=max_chars)
    await message.answer(t("text_intro", ui_lang, max_chars=max_chars))


@router.message(TextToSlidesStates.waiting_text)
async def receive_text(message: Message, state: FSMContext) -> None:
    ui_lang = await _ui_lang(message.from_user.id)
    body = (message.text or "").strip()
    if not body or body.startswith("/"):
        await message.answer(t("empty_topic", ui_lang))
        return

    data = await state.get_data()
    max_chars = int(data.get("max_chars", 2000))
    if len(body) > max_chars:
        await message.answer(t("text_too_long", ui_lang, n=len(body), max_chars=max_chars))
        return

    # Auto-derive a short title from the text in the user's UI language.
    await message.answer("🧠 ...")
    topic = await suggest_topic_from_text(body, ui_lang)

    await state.update_data(source_text=body, topic=topic)
    await state.set_state(TextToSlidesStates.waiting_slide_count)
    await message.answer(t("ask_slide_count", ui_lang),
                         reply_markup=slide_count_keyboard())


@router.callback_query(TextToSlidesStates.waiting_slide_count, F.data.startswith("slides_"))
async def receive_slide_count(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    try:
        slide_count = int(query.data.split("_", 1)[1])
    except (ValueError, IndexError):
        await query.message.answer(t("invalid_choice", ui_lang))
        return

    await state.update_data(slide_count=slide_count)
    await state.set_state(TextToSlidesStates.waiting_template)
    await query.message.answer(t("ask_template", ui_lang),
                               reply_markup=template_keyboard())


@router.callback_query(TextToSlidesStates.waiting_template, F.data.startswith("template_"))
async def receive_template(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    try:
        template_id = int(query.data.split("_", 1)[1])
    except (ValueError, IndexError):
        await query.message.answer(t("invalid_choice", ui_lang))
        return

    data = await state.get_data()
    topic = data.get("topic") or "Presentation"
    body = data.get("source_text")
    slide_count = int(data.get("slide_count", 10))

    await state.clear()
    await run_generation_pipeline(
        chat_message=query.message,
        bot=query.bot,
        user_id=query.from_user.id,
        ui_lang=ui_lang,
        topic=topic,
        content_lang=ui_lang,
        slide_count=slide_count,
        words_per_slide=80,
        image_interval=0,         # no images on text-based flow (faster, cleaner)
        template_id=template_id,
        source="text",
        source_text=body,
    )
    await query.message.answer(t("again_prompt", ui_lang),
                               reply_markup=main_menu_keyboard(ui_lang))
