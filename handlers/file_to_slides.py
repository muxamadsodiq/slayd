"""📎 Fayldan yaratish — upload PDF / DOCX / TXT, get slides."""
from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import TIER_FILE_MB
from i18n import t
from keyboards import (
    main_menu_keyboard,
    slide_count_keyboard,
)
from services.db import get_user, quota_remaining
from services.file_service import detect_extension, extract_text, file_size_mb
from services.generator import run_generation_pipeline
from services.groq_service import suggest_topic_from_text
from states import FileToSlidesStates
from handlers.template_picker import send_template_picker, update_template_picker

logger = logging.getLogger(__name__)
router = Router(name="file_to_slides")


async def _ui_lang(user_id: int) -> str:
    row = await get_user(user_id)
    return (row or {}).get("ui_lang") or "uz"


async def _tier(user_id: int) -> str:
    row = await get_user(user_id)
    return (row or {}).get("tier") or "free"


async def start_file_to_slides(message: Message, state: FSMContext, *,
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
    max_mb = TIER_FILE_MB.get(tier, 5)

    await state.set_state(FileToSlidesStates.waiting_file)
    await state.update_data(max_mb=max_mb)
    await message.answer(t("file_intro", ui_lang, max_mb=max_mb))


@router.message(FileToSlidesStates.waiting_file, F.document)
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
        text_body = await extract_text(blob, ext)
    except Exception as exc:  # noqa: BLE001
        logger.warning("File extraction failed: %s", exc)
        await status_msg.edit_text(t("error_generic", ui_lang))
        await state.clear()
        return

    if not text_body or len(text_body) < 50:
        await status_msg.edit_text(t("file_empty", ui_lang))
        await state.clear()
        return

    topic = await suggest_topic_from_text(text_body, ui_lang)
    try:
        await status_msg.delete()
    except Exception:  # noqa: BLE001
        pass

    await state.update_data(source_text=text_body, topic=topic)
    await state.set_state(FileToSlidesStates.waiting_slide_count)
    await message.answer(t("ask_slide_count", ui_lang),
                         reply_markup=slide_count_keyboard())


@router.message(FileToSlidesStates.waiting_file)
async def reject_non_file(message: Message) -> None:
    ui_lang = await _ui_lang(message.from_user.id)
    await message.answer(t("file_unsupported", ui_lang))


@router.callback_query(FileToSlidesStates.waiting_slide_count, F.data.startswith("slides_"))
async def receive_slide_count(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    try:
        slide_count = int(query.data.split("_", 1)[1])
    except (ValueError, IndexError):
        await query.message.answer(t("invalid_choice", ui_lang))
        return

    await state.update_data(slide_count=slide_count)
    await state.set_state(FileToSlidesStates.waiting_template)
    await query.message.answer(t("ask_template", ui_lang))
    await send_template_picker(query.message, lang=ui_lang, prefix="file_template", index=1)


@router.callback_query(FileToSlidesStates.waiting_template, F.data.startswith("file_template_nav_"))
async def navigate_template(query: CallbackQuery) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    try:
        template_id = int(query.data.rsplit("_", 1)[1])
    except (ValueError, IndexError):
        await query.answer(t("invalid_choice", ui_lang), show_alert=False)
        return
    await update_template_picker(query.message, lang=ui_lang, prefix="file_template", index=template_id)


@router.callback_query(FileToSlidesStates.waiting_template, F.data.startswith("file_template_select_"))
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
        words_per_slide=80,
        image_interval=0,
        template_id=template_id,
        source="file",
        source_text=body,
    )
    await query.message.answer(t("again_prompt", ui_lang),
                               reply_markup=main_menu_keyboard(ui_lang))
