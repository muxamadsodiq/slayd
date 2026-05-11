"""📄 Matndan slide qilish — paste text, get slides."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import TIER_FILE_MB
from i18n import t
from keyboards import (
    main_menu_keyboard,
    words_keyboard,
)
from services.db import get_user, quota_remaining
from services.file_service import detect_extension, extract_text, file_size_mb
from services.generator import run_generation_pipeline
from services.groq_service import suggest_topic_from_text, suggest_slide_count_from_text
from states import TextToSlidesStates
from handlers.template_picker import send_template_picker, update_template_picker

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
    await state.set_state(TextToSlidesStates.waiting_text)
    tier = await _tier(user_id)
    max_chars = MAX_CHARS_BY_TIER.get(tier, 2000)
    max_mb = TIER_FILE_MB.get(tier, 5)
    await state.update_data(max_chars=max_chars, max_mb=max_mb)
    await message.answer(t("text_intro", ui_lang, max_chars=max_chars, max_mb=max_mb))


@router.message(TextToSlidesStates.waiting_text, F.text)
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

    await _analyze_source_text(message, state, body)


@router.message(TextToSlidesStates.waiting_text, F.document)
async def receive_file(message: Message, state: FSMContext) -> None:
    ui_lang = await _ui_lang(message.from_user.id)
    doc = message.document
    if doc is None:
        return

    ext, supported = detect_extension(doc.file_name)
    if not supported:
        await message.answer(t("file_unsupported", ui_lang))
        return

    data = await state.get_data()
    max_mb = float(data.get("max_mb", 5))
    size_mb = file_size_mb(doc.file_size or 0)
    if size_mb > max_mb:
        await message.answer(t("file_too_large", ui_lang, mb=size_mb, max_mb=max_mb))
        return

    status_msg = await message.answer(t("file_processing", ui_lang))
    try:
        buf = await message.bot.download(doc.file_id)
        blob = buf.read()
        body = await extract_text(blob, ext)
    except Exception:
        await status_msg.edit_text(t("error_generic", ui_lang))
        return

    if not body or len(body) < 50:
        await status_msg.edit_text(t("file_empty", ui_lang))
        return

    try:
        await status_msg.delete()
    except Exception:
        pass
    await _analyze_source_text(message, state, body)


async def _analyze_source_text(message: Message, state: FSMContext, body: str) -> None:
    ui_lang = await _ui_lang(message.from_user.id)
    await message.answer("🧠 ...")
    topic = await suggest_topic_from_text(body, ui_lang)
    slide_count = await suggest_slide_count_from_text(body)

    await state.update_data(source_text=body, topic=topic, slide_count=slide_count)
    await state.set_state(TextToSlidesStates.waiting_words_per_slide)
    await message.answer(
        t("text_analysis_done", ui_lang, topic=topic, slide_count=slide_count),
        reply_markup=words_keyboard(),
    )


@router.callback_query(TextToSlidesStates.waiting_words_per_slide, F.data.startswith("words_"))
async def receive_words(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    try:
        words = int(query.data.split("_", 1)[1])
    except (ValueError, IndexError):
        await query.message.answer(t("invalid_choice", ui_lang))
        return

    await state.update_data(words_per_slide=words)
    await state.set_state(TextToSlidesStates.waiting_template)
    await query.message.answer(t("ask_template", ui_lang))
    await send_template_picker(query.message, lang=ui_lang, prefix="text_template", index=1)


@router.callback_query(TextToSlidesStates.waiting_template, F.data.startswith("text_template_nav_"))
async def navigate_template(query: CallbackQuery) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    try:
        template_id = int(query.data.rsplit("_", 1)[1])
    except (ValueError, IndexError):
        await query.answer(t("invalid_choice", ui_lang), show_alert=False)
        return
    await update_template_picker(query.message, lang=ui_lang, prefix="text_template", index=template_id)


@router.callback_query(TextToSlidesStates.waiting_template, F.data.startswith("text_template_select_"))
async def receive_template(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    try:
        template_id = int(query.data.rsplit("_", 1)[1])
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
        words_per_slide=int(data.get("words_per_slide", 60)),
        image_interval=0,         # no images on text-based flow (faster, cleaner)
        template_id=template_id,
        source="text",
        source_text=body,
    )
    await query.message.answer(t("again_prompt", ui_lang),
                               reply_markup=main_menu_keyboard(ui_lang))
