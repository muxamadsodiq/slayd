"""Premium / Help / Referral / Settings / Templates-catalog info screens."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
import os

from config import (
    BOT_USERNAME,
    PAYMENT_CARD,
    PAYMENT_PHONE,
    PREVIEWS_DIR,
)
from i18n import SUPPORTED_LANGS, t
from keyboards import (
    help_keyboard,
    initial_language_keyboard,
    main_menu_keyboard,
    settings_keyboard,
    template_keyboard,
)
from services.db import (
    get_quota,
    get_user,
    referral_stats,
    set_ui_lang,
)
from services.generator import run_manual_presentation_pipeline, sample_slides_for_lang
from handlers.template_picker import send_template_picker, update_template_picker

router = Router(name="info_screens")


async def _ui_lang(user_id: int) -> str:
    row = await get_user(user_id)
    return (row or {}).get("ui_lang") or "uz"


# --------------------------------------------------------------------------- #
# 💎 Premium                                                                   #
# --------------------------------------------------------------------------- #

async def show_premium(message: Message, *, user_id: int | None = None) -> None:
    if user_id is None:
        user_id = message.from_user.id
    ui_lang = await _ui_lang(user_id)
    used, total = await get_quota(user_id)
    row = await get_user(user_id)
    tier = (row or {}).get("tier") or "free"

    body = (
        t("premium_intro", ui_lang, card=PAYMENT_CARD, phone=PAYMENT_PHONE)
        + "\n\n"
        + t("quota_left", ui_lang, used=used, total=total, tier=tier)
    )
    await message.answer(body, parse_mode="Markdown")


# --------------------------------------------------------------------------- #
# 💬 Help / FAQ                                                                #
# --------------------------------------------------------------------------- #

async def show_help(message: Message, *, user_id: int | None = None) -> None:
    if user_id is None:
        user_id = message.from_user.id
    ui_lang = await _ui_lang(user_id)
    await message.answer(
        t("help_intro", ui_lang),
        reply_markup=help_keyboard(ui_lang),
        parse_mode="Markdown",
    )


_FAQ_KEY_MAP = {
    "faq_how":     "faq_how_a",
    "faq_format":  "faq_format_a",
    "faq_lang":    "faq_lang_a",
    "faq_image":   "faq_image_a",
    "faq_privacy": "faq_privacy_a",
    "faq_refund":  "faq_refund_a",
}


@router.callback_query(F.data.in_(set(_FAQ_KEY_MAP.keys())))
async def cb_faq(query: CallbackQuery) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    answer_key = _FAQ_KEY_MAP[query.data]
    try:
        await query.message.edit_text(
            t(answer_key, ui_lang),
            reply_markup=help_keyboard(ui_lang),
            parse_mode="Markdown",
        )
    except Exception:  # noqa: BLE001
        await query.message.answer(t(answer_key, ui_lang),
                                   parse_mode="Markdown")


# --------------------------------------------------------------------------- #
# 🔗 Referral                                                                  #
# --------------------------------------------------------------------------- #

async def show_referral(message: Message, *, user_id: int | None = None) -> None:
    if user_id is None:
        user_id = message.from_user.id
    ui_lang = await _ui_lang(user_id)
    link = f"https://t.me/{BOT_USERNAME}?start=ref_{user_id}"
    count, bonus = await referral_stats(user_id)
    await message.answer(
        t("referral_intro", ui_lang, link=link, count=count, bonus=bonus),
        parse_mode="Markdown",
    )


# --------------------------------------------------------------------------- #
# ⚙️ Settings                                                                  #
# --------------------------------------------------------------------------- #

async def show_settings(message: Message, *, user_id: int | None = None) -> None:
    if user_id is None:
        user_id = message.from_user.id
    ui_lang = await _ui_lang(user_id)
    await message.answer(
        t("settings_intro", ui_lang),
        reply_markup=settings_keyboard(ui_lang),
        parse_mode="Markdown",
    )


@router.callback_query(F.data == "set_lang")
async def cb_set_lang(query: CallbackQuery) -> None:
    await query.answer()
    await query.message.answer(t("choose_lang", "uz"),
                               reply_markup=initial_language_keyboard())


@router.callback_query(F.data == "set_quota")
async def cb_show_quota(query: CallbackQuery) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    used, total = await get_quota(query.from_user.id)
    row = await get_user(query.from_user.id)
    tier = (row or {}).get("tier") or "free"
    await query.message.answer(
        t("quota_left", ui_lang, used=used, total=total, tier=tier),
        parse_mode="Markdown",
    )


# --------------------------------------------------------------------------- #
# 🎨 Shablon katalogi (preview-only)                                           #
# --------------------------------------------------------------------------- #

async def show_template_catalog(message: Message, *,
                                user_id: int | None = None) -> None:
    if user_id is None:
        user_id = message.from_user.id
    ui_lang = await _ui_lang(user_id)
    await message.answer(t("ask_template", ui_lang) + " (" + t("menu_create", ui_lang) + ")")
    await send_template_picker(message, lang=ui_lang, prefix="catalog_template", index=1)


# --------------------------------------------------------------------------- #
# 📚 Samples (placeholder)                                                     #
# --------------------------------------------------------------------------- #

async def show_samples(message: Message, *, user_id: int | None = None) -> None:
    if user_id is None:
        user_id = message.from_user.id
    ui_lang = await _ui_lang(user_id)
    await message.answer(
        t("samples_intro", ui_lang),
    )
    await send_template_picker(message, lang=ui_lang, prefix="sample_template", index=1)


@router.callback_query(F.data.startswith("catalog_template_nav_"))
async def cb_catalog_template_nav(query: CallbackQuery) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    try:
        template_id = int(query.data.rsplit("_", 1)[1])
    except (ValueError, IndexError):
        await query.answer(t("invalid_choice", ui_lang), show_alert=False)
        return
    await update_template_picker(query.message, lang=ui_lang, prefix="catalog_template", index=template_id)


@router.callback_query(F.data.startswith("catalog_template_select_"))
async def cb_catalog_template_select(query: CallbackQuery) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    await query.message.answer(
        t("again_prompt", ui_lang),
        reply_markup=main_menu_keyboard(ui_lang),
    )


@router.callback_query(F.data.startswith("sample_template_nav_"))
async def cb_sample_template_nav(query: CallbackQuery) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    try:
        template_id = int(query.data.rsplit("_", 1)[1])
    except (ValueError, IndexError):
        await query.answer(t("invalid_choice", ui_lang), show_alert=False)
        return
    await update_template_picker(query.message, lang=ui_lang, prefix="sample_template", index=template_id)


@router.callback_query(F.data.startswith("sample_template_select_"))
async def cb_sample_template(query: CallbackQuery) -> None:
    await query.answer()
    ui_lang = await _ui_lang(query.from_user.id)
    try:
        template_id = int(query.data.rsplit("_", 1)[1])
    except (ValueError, IndexError):
        await query.message.answer(t("invalid_choice", ui_lang))
        return

    topic, slides = sample_slides_for_lang(ui_lang)
    await run_manual_presentation_pipeline(
        chat_message=query.message,
        bot=query.bot,
        user_id=query.from_user.id,
        ui_lang=ui_lang,
        topic=topic,
        slides=slides,
        template_id=template_id,
        source="sample",
        count_quota=False,
        save_record=False,
    )
    await query.message.answer(
        t("again_prompt", ui_lang),
        reply_markup=main_menu_keyboard(ui_lang),
    )
