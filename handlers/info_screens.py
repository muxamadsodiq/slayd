"""Premium / Help / Referral / Settings / Templates-catalog info screens."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, InputMediaPhoto, Message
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
    media = [
        InputMediaPhoto(media=FSInputFile(os.path.join(PREVIEWS_DIR, f"template_{i}.png")),
                        caption=name)
        for i, name in [
            (1, "1️⃣ Aurora"),
            (2, "2️⃣ Sunset"),
            (3, "3️⃣ Forest"),
            (4, "4️⃣ Midnight Gold"),
            (5, "5️⃣ Ocean"),
        ]
    ]
    await message.answer_media_group(media)
    await message.answer(
        t("ask_template", ui_lang) + " (" + t("menu_create", ui_lang) + ")",
        reply_markup=main_menu_keyboard(ui_lang),
    )


# --------------------------------------------------------------------------- #
# 📚 Samples (placeholder)                                                     #
# --------------------------------------------------------------------------- #

async def show_samples(message: Message, *, user_id: int | None = None) -> None:
    if user_id is None:
        user_id = message.from_user.id
    ui_lang = await _ui_lang(user_id)
    body = {
        "uz": "📚 Tayyor namunalar tez orada qo'shiladi.\n\nHozircha «➕ Prezentatsiya yaratish» tugmasidan foydalaning.",
        "ru": "📚 Готовые примеры скоро будут. Пока создайте свою через «➕ Создать».",
        "en": "📚 Sample gallery is coming soon. For now, tap «➕ Create».",
    }.get(ui_lang, "")
    await message.answer(body, reply_markup=main_menu_keyboard(ui_lang))
