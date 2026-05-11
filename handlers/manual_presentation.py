"""Manual presentation builder: user picks a template and provides slide text."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from i18n import t
from keyboards import main_menu_keyboard
from services.db import get_user, quota_remaining
from services.generator import run_manual_presentation_pipeline
from states import ManualPresentationStates
from handlers.template_picker import send_template_picker, update_template_picker

router = Router(name="manual_presentation")


async def _ui_lang(user_id: int) -> str:
    row = await get_user(user_id)
    return (row or {}).get("ui_lang") or "uz"


async def start_manual_presentation_flow(message: Message, state: FSMContext, *,
                                         user_id: int | None = None) -> None:
    if user_id is None:
        user_id = message.from_user.id
    ui_lang = await _ui_lang(user_id)
    if await quota_remaining(user_id) <= 0:
        from config import FREE_MONTHLY_QUOTA
        await message.answer(
            t("quota_exceeded", ui_lang, total=FREE_MONTHLY_QUOTA),
            reply_markup=main_menu_keyboard(ui_lang),
        )
        return

    await state.clear()
    await state.set_state(ManualPresentationStates.waiting_topic)
    await state.update_data(slide_index=2, slides=[])
    await message.answer(t("manual_intro", ui_lang))


@router.message(ManualPresentationStates.waiting_topic)
async def receive_topic(message: Message, state: FSMContext) -> None:
    ui_lang = await _ui_lang(message.from_user.id)
    topic = (message.text or "").strip()
    if not topic or topic.startswith("/"):
        await message.answer(t("manual_topic_invalid", ui_lang))
        return

    await state.update_data(topic=topic)
    await state.set_state(ManualPresentationStates.waiting_template)
    await message.answer(t("manual_choose_template", ui_lang))
    await send_template_picker(message, lang=ui_lang, prefix="manual_template", index=1)


@router.callback_query(
    ManualPresentationStates.waiting_template,
    F.data.startswith("manual_template_nav_"),
)
async def navigate_template(query: CallbackQuery) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    try:
        template_id = int(query.data.rsplit("_", 1)[1])
    except (ValueError, IndexError):
        await query.answer(t("invalid_choice", ui_lang), show_alert=False)
        return
    await update_template_picker(query.message, lang=ui_lang, prefix="manual_template", index=template_id)


@router.callback_query(
    ManualPresentationStates.waiting_template,
    F.data.startswith("manual_template_select_"),
)
async def receive_template(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    try:
        template_id = int(query.data.rsplit("_", 1)[1])
    except (ValueError, IndexError):
        await query.answer(t("invalid_choice", ui_lang), show_alert=False)
        return

    await state.update_data(template_id=template_id)
    await state.set_state(ManualPresentationStates.waiting_slide_count)
    await query.message.answer(t("manual_ask_slide_count", ui_lang))


@router.message(ManualPresentationStates.waiting_slide_count)
async def receive_slide_count(message: Message, state: FSMContext) -> None:
    ui_lang = await _ui_lang(message.from_user.id)
    text = (message.text or "").strip()
    if not text.isdigit():
        await message.answer(t("manual_slide_count_invalid", ui_lang))
        return

    slide_count = int(text)
    if slide_count < 1 or slide_count > 20:
        await message.answer(t("manual_slide_count_invalid", ui_lang))
        return

    await state.update_data(slide_count=slide_count)
    topic = (await state.get_data()).get("topic", "Presentation")
    if slide_count == 1:
        slides = [{"slide": 1, "title": str(topic), "content": "", "image_prompt": ""}]
        template_id = int((await state.get_data()).get("template_id", 1))
        await state.clear()
        await run_manual_presentation_pipeline(
            chat_message=message,
            bot=message.bot,
            user_id=message.from_user.id,
            ui_lang=ui_lang,
            topic=str(topic),
            slides=slides,
            template_id=template_id,
            source="manual",
        )
        await message.answer(t("again_prompt", ui_lang), reply_markup=main_menu_keyboard(ui_lang))
        return

    await state.set_state(ManualPresentationStates.waiting_slide_text)
    await message.answer(t("manual_ask_slide_text", ui_lang, index=2))


@router.message(ManualPresentationStates.waiting_slide_text)
async def receive_slide_text(message: Message, state: FSMContext) -> None:
    ui_lang = await _ui_lang(message.from_user.id)
    body = (message.text or "").strip()
    if not body or body.startswith("/"):
        data = await state.get_data()
        slide_index = int(data.get("slide_index", 1))
        await message.answer(t("manual_slide_text_invalid", ui_lang, index=slide_index))
        return

    data = await state.get_data()
    slide_index = int(data.get("slide_index", 2))
    slide_count = int(data.get("slide_count", 1))
    deck_title = str(data.get("topic", "Presentation")).strip()
    slides = list(data.get("slides", []))
    if not slides:
        slides.append(
            {
                "slide": 1,
                "title": deck_title,
                "content": "",
                "image_prompt": "",
            }
        )

    slides.append(
        {
            "slide": slide_index,
            "title": deck_title,
            "content": body,
            "image_prompt": "",
        }
    )

    if slide_index >= slide_count:
        template_id = int(data.get("template_id", 1))
        await state.clear()
        await run_manual_presentation_pipeline(
            chat_message=message,
            bot=message.bot,
            user_id=message.from_user.id,
            ui_lang=ui_lang,
            topic=deck_title,
            slides=slides,
            template_id=template_id,
            source="manual",
        )
        await message.answer(
            t("again_prompt", ui_lang),
            reply_markup=main_menu_keyboard(ui_lang),
        )
        return

    next_index = slide_index + 1
    await state.update_data(slides=slides, slide_index=next_index)
    await message.answer(t("manual_ask_slide_text", ui_lang, index=next_index))
