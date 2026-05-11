from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import FREE_MONTHLY_QUOTA
from i18n import SUPPORTED_LANGS, t
from keyboards import (
    initial_language_keyboard,
    main_menu_keyboard,
    remove_reply_keyboard,
)
from services.db import (
    add_bonus_quota,
    get_user,
    record_referral,
    set_ui_lang,
    upsert_user,
)
from states import StartStates

router = Router(name="start")


def _parse_ref(payload: str | None) -> int | None:
    """/start ref_123 → 123"""
    if not payload:
        return None
    if payload.startswith("ref_"):
        try:
            return int(payload[4:])
        except ValueError:
            return None
    if payload.isdigit():
        return int(payload)
    return None


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext, command: CommandObject) -> None:
    await state.clear()
    user = message.from_user
    if user is None:
        return

    existing = await get_user(user.id)
    await upsert_user(user.id, user.username, user.first_name, user.last_name)

    # Referral tracking — only for brand-new users
    inviter_id = _parse_ref(command.args)
    if inviter_id and existing is None:
        inviter = await get_user(inviter_id)
        if inviter is not None:
            if await record_referral(inviter_id, user.id):
                await add_bonus_quota(inviter_id)
                inviter_lang = inviter.get("ui_lang") or "uz"
                inviter_name = inviter.get("first_name") or "user"
                try:
                    await message.bot.send_message(
                        inviter_id,
                        t("referral_welcome", inviter_lang, inviter=inviter_name),
                    )
                except Exception:  # noqa: BLE001 — inviter may have blocked the bot
                    pass

    # First-time → pick UI language. Otherwise → main menu.
    if existing is None or not existing.get("ui_lang"):
        await state.set_state(StartStates.choosing_lang)
        await message.answer(t("choose_lang", "uz"), reply_markup=initial_language_keyboard())
        return

    lang = existing.get("ui_lang") or "uz"
    # First, dismiss any leftover ReplyKeyboard from earlier versions.
    try:
        await message.answer("🤖", reply_markup=remove_reply_keyboard())
    except Exception:  # noqa: BLE001
        pass
    await message.answer(
        t("welcome", lang, name=user.first_name or "", quota=FREE_MONTHLY_QUOTA),
        reply_markup=main_menu_keyboard(lang),
    )


@router.callback_query(F.data.startswith("uilang_"))
async def cb_pick_ui_lang(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer()
    lang = query.data.split("_", 1)[1]
    if lang not in SUPPORTED_LANGS:
        return

    user = query.from_user
    await set_ui_lang(user.id, lang)
    await state.clear()

    try:
        await query.message.edit_text(t("lang_set", lang))
    except Exception:  # noqa: BLE001
        pass

    try:
        await query.message.answer("🤖", reply_markup=remove_reply_keyboard())
    except Exception:  # noqa: BLE001
        pass

    await query.message.answer(
        t("welcome", lang, name=user.first_name or "", quota=FREE_MONTHLY_QUOTA),
        reply_markup=main_menu_keyboard(lang),
    )


@router.message(Command("language"))
async def cmd_language(message: Message, state: FSMContext) -> None:
    """Allow the user to re-pick the UI language at any time."""
    await state.clear()
    await message.answer(t("choose_lang", "uz"), reply_markup=initial_language_keyboard())
