"""Step-by-step presentation creation flow (the original "➕ Yaratish" path)."""
from __future__ import annotations

import logging
import os

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, InputMediaPhoto, Message

from config import PREVIEWS_DIR
from i18n import t
from keyboards import (
    content_language_keyboard,
    goal_keyboard,
    images_keyboard,
    main_menu_keyboard,
    slide_count_keyboard,
    template_keyboard,
    words_keyboard,
)
from services.db import get_user, quota_remaining
from services.generator import run_generation_pipeline
from states import PresentationStates

logger = logging.getLogger(__name__)
router = Router(name="presentation")


async def _ui_lang(user_id: int) -> str:
    row = await get_user(user_id)
    return (row or {}).get("ui_lang") or "uz"


async def _ensure_quota_or_warn(message: Message, user_id: int, ui_lang: str) -> bool:
    remaining = await quota_remaining(user_id)
    if remaining <= 0:
        from config import FREE_MONTHLY_QUOTA
        await message.answer(
            t("quota_exceeded", ui_lang, total=FREE_MONTHLY_QUOTA),
            reply_markup=main_menu_keyboard(ui_lang),
        )
        return False
    return True


async def start_presentation_flow(message: Message, state: FSMContext, *,
                                  user_id: int | None = None) -> None:
    """Entry point — invoked by /new, the main-menu callback, and the restart cb."""
    if user_id is None:
        user_id = message.from_user.id
    ui_lang = await _ui_lang(user_id)
    if not await _ensure_quota_or_warn(message, user_id, ui_lang):
        return

    await state.clear()
    await state.set_state(PresentationStates.waiting_topic)
    await message.answer(t("ask_topic", ui_lang))


@router.message(Command("new"))
async def cmd_new(message: Message, state: FSMContext) -> None:
    await start_presentation_flow(message, state)


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    ui_lang = await _ui_lang(message.from_user.id)
    await state.clear()
    await message.answer(
        t("cancelled", ui_lang),
        reply_markup=main_menu_keyboard(ui_lang),
    )


# Step 1 — topic
@router.message(PresentationStates.waiting_topic)
async def receive_topic(message: Message, state: FSMContext) -> None:
    ui_lang = await _ui_lang(message.from_user.id)
    text = (message.text or "").strip()
    if not text or text.startswith("/"):
        await message.answer(t("empty_topic", ui_lang))
        return

    await state.update_data(topic=text)
    await state.set_state(PresentationStates.waiting_language)
    await message.answer(t("ask_content_lang", ui_lang),
                         reply_markup=content_language_keyboard())


# Step 2 — content language
@router.callback_query(PresentationStates.waiting_language, F.data.startswith("lang_"))
async def receive_language(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    lang = query.data.split("_", 1)[1]
    if lang not in {"uz", "ru", "en"}:
        await query.message.answer(t("invalid_choice", ui_lang))
        return

    await state.update_data(content_lang=lang)
    await state.set_state(PresentationStates.waiting_slide_count)
    await query.message.answer(t("ask_slide_count", ui_lang),
                               reply_markup=slide_count_keyboard())


# Step 3 — slide count
@router.callback_query(PresentationStates.waiting_slide_count, F.data.startswith("slides_"))
async def receive_slide_count(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    try:
        slide_count = int(query.data.split("_", 1)[1])
    except (ValueError, IndexError):
        await query.message.answer(t("invalid_choice", ui_lang))
        return

    await state.update_data(slide_count=slide_count)
    await state.set_state(PresentationStates.waiting_goal)
    await query.message.answer(t("ask_goal", ui_lang),
                               reply_markup=goal_keyboard(ui_lang))


# Step 4 — goal
@router.callback_query(PresentationStates.waiting_goal, F.data.startswith("goal_"))
async def receive_goal(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    goal = query.data.split("_", 1)[1]
    await state.update_data(goal=goal)
    await state.set_state(PresentationStates.waiting_words_per_slide)
    await query.message.answer(t("ask_words", ui_lang), reply_markup=words_keyboard())


# Step 5 — words/slide
@router.callback_query(PresentationStates.waiting_words_per_slide, F.data.startswith("words_"))
async def receive_words(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    try:
        words = int(query.data.split("_", 1)[1])
    except (ValueError, IndexError):
        await query.message.answer(t("invalid_choice", ui_lang))
        return

    await state.update_data(words_per_slide=words)
    await state.set_state(PresentationStates.waiting_images)
    await query.message.answer(t("ask_images", ui_lang),
                               reply_markup=images_keyboard(ui_lang))


# Step 6 — images
@router.callback_query(PresentationStates.waiting_images, F.data.startswith("img_"))
async def receive_images(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    try:
        interval = int(query.data.split("_", 1)[1])
    except (ValueError, IndexError):
        await query.message.answer(t("invalid_choice", ui_lang))
        return

    await state.update_data(image_interval=interval)
    await state.set_state(PresentationStates.waiting_template)

    media = [
        InputMediaPhoto(media=FSInputFile(os.path.join(PREVIEWS_DIR, "template_1.png")), caption="1️⃣ Aurora"),
        InputMediaPhoto(media=FSInputFile(os.path.join(PREVIEWS_DIR, "template_2.png")), caption="2️⃣ Sunset"),
        InputMediaPhoto(media=FSInputFile(os.path.join(PREVIEWS_DIR, "template_3.png")), caption="3️⃣ Forest"),
        InputMediaPhoto(media=FSInputFile(os.path.join(PREVIEWS_DIR, "template_4.png")), caption="4️⃣ Midnight Gold"),
        InputMediaPhoto(media=FSInputFile(os.path.join(PREVIEWS_DIR, "template_5.png")), caption="5️⃣ Ocean"),
    ]
    await query.message.answer_media_group(media)
    await query.message.answer(t("ask_template", ui_lang),
                               reply_markup=template_keyboard())


# Step 7 — template & generate
@router.callback_query(PresentationStates.waiting_template, F.data.startswith("template_"))
async def receive_template(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    try:
        template_id = int(query.data.split("_", 1)[1])
    except (ValueError, IndexError):
        await query.message.answer(t("invalid_choice", ui_lang))
        return

    data = await state.get_data()
    if not data.get("topic") or not data.get("slide_count"):
        await query.message.answer(t("session_expired", ui_lang))
        await state.clear()
        return

    await state.clear()
    await run_generation_pipeline(
        chat_message=query.message,
        bot=query.bot,
        user_id=query.from_user.id,
        ui_lang=ui_lang,
        topic=data["topic"],
        content_lang=data.get("content_lang", "en"),
        slide_count=int(data["slide_count"]),
        words_per_slide=int(data.get("words_per_slide", 60)),
        image_interval=int(data.get("image_interval", 0)),
        template_id=template_id,
        goal=data.get("goal"),
        source="topic",
    )

    await query.message.answer(
        t("again_prompt", ui_lang),
        reply_markup=main_menu_keyboard(ui_lang),
    )


@router.callback_query(F.data == "restart")
async def cb_restart(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer()
    await start_presentation_flow(query.message, state)


@router.callback_query(F.data == "exit")
async def cb_exit(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    await state.clear()
    await query.message.answer(t("cancelled", ui_lang),
                               reply_markup=main_menu_keyboard(ui_lang))
