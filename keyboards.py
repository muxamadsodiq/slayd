from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardRemove,
)

from i18n import t


TEMPLATE_NAMES = {
    1: "1️⃣ Aurora",
    2: "2️⃣ Sunset",
    3: "3️⃣ Forest",
    4: "4️⃣ Midnight Gold",
    5: "5️⃣ Ocean",
}


# --------------------------------------------------------------------------- #
# Initial language picker (shown once, on /start)                              #
# --------------------------------------------------------------------------- #

def initial_language_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🇺🇿 O'zbek",   callback_data="uilang_uz"),
        InlineKeyboardButton(text="🇷🇺 Русский",  callback_data="uilang_ru"),
        InlineKeyboardButton(text="🇬🇧 English",  callback_data="uilang_en"),
    ]])


# --------------------------------------------------------------------------- #
# Main reply keyboard (always shown)                                           #
# --------------------------------------------------------------------------- #

def main_menu_keyboard(lang: str) -> InlineKeyboardMarkup:
    """Asosiy menyu — barcha tugmalar inline."""
    rows = [
        [
            InlineKeyboardButton(text=t("menu_ai",   lang), callback_data="nav_ai"),
            InlineKeyboardButton(text=t("menu_text", lang), callback_data="nav_text"),
        ],
        [
            InlineKeyboardButton(text=t("menu_file",      lang), callback_data="nav_file"),
            InlineKeyboardButton(text=t("menu_templates", lang), callback_data="nav_templates"),
        ],
        [
            InlineKeyboardButton(text=t("menu_samples", lang), callback_data="nav_samples"),
            InlineKeyboardButton(text=t("menu_my",      lang), callback_data="nav_my"),
        ],
        [
            InlineKeyboardButton(text=t("menu_recent",  lang), callback_data="nav_recent"),
        ],
        [
            InlineKeyboardButton(text=t("menu_help",    lang), callback_data="nav_help"),
            InlineKeyboardButton(text=t("menu_support", lang), callback_data="nav_support"),
        ],
        [
            InlineKeyboardButton(text=t("menu_share",    lang), callback_data="nav_share"),
            InlineKeyboardButton(text=t("menu_settings",lang), callback_data="nav_settings"),
        ],
        [InlineKeyboardButton(text=t("menu_create", lang), callback_data="nav_create")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def remove_reply_keyboard() -> ReplyKeyboardRemove:
    """Helper to wipe any leftover reply keyboard for returning users."""
    return ReplyKeyboardRemove()


# --------------------------------------------------------------------------- #
# Presentation FSM keyboards                                                   #
# --------------------------------------------------------------------------- #

def content_language_keyboard() -> InlineKeyboardMarkup:
    row = [
        InlineKeyboardButton(text="🇺🇿 O'zbek",  callback_data="lang_uz"),
        InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru"),
        InlineKeyboardButton(text="🇬🇧 English", callback_data="lang_en"),
    ]
    return InlineKeyboardMarkup(inline_keyboard=[row])


def slide_count_keyboard() -> InlineKeyboardMarkup:
    row1 = [
        InlineKeyboardButton(text="5", callback_data="slides_5"),
        InlineKeyboardButton(text="10", callback_data="slides_10"),
        InlineKeyboardButton(text="15", callback_data="slides_15"),
        InlineKeyboardButton(text="20", callback_data="slides_20"),
    ]
    return InlineKeyboardMarkup(inline_keyboard=[row1])


def goal_keyboard(lang: str) -> InlineKeyboardMarkup:
    row1 = [
        InlineKeyboardButton(text=t("goal_education", lang), callback_data="goal_education"),
        InlineKeyboardButton(text=t("goal_business",  lang), callback_data="goal_business"),
    ]
    row2 = [
        InlineKeyboardButton(text=t("goal_report",  lang), callback_data="goal_report"),
        InlineKeyboardButton(text=t("goal_speech",  lang), callback_data="goal_speech"),
        InlineKeyboardButton(text=t("goal_startup", lang), callback_data="goal_startup"),
    ]
    return InlineKeyboardMarkup(inline_keyboard=[row1, row2])


def words_keyboard() -> InlineKeyboardMarkup:
    row = [
        InlineKeyboardButton(text="30",  callback_data="words_30"),
        InlineKeyboardButton(text="60",  callback_data="words_60"),
        InlineKeyboardButton(text="100", callback_data="words_100"),
        InlineKeyboardButton(text="150", callback_data="words_150"),
    ]
    return InlineKeyboardMarkup(inline_keyboard=[row])


def images_keyboard(lang: str) -> InlineKeyboardMarkup:
    row1 = [
        InlineKeyboardButton(text=t("img_none",  lang), callback_data="img_0"),
        InlineKeyboardButton(text=t("img_every", lang), callback_data="img_1"),
    ]
    row2 = [
        InlineKeyboardButton(text=t("img_2", lang), callback_data="img_2"),
        InlineKeyboardButton(text=t("img_3", lang), callback_data="img_3"),
    ]
    return InlineKeyboardMarkup(inline_keyboard=[row1, row2])


def template_keyboard(prefix: str = "template") -> InlineKeyboardMarkup:
    row1 = [
        InlineKeyboardButton(text="1️⃣ Aurora",  callback_data=f"{prefix}_1"),
        InlineKeyboardButton(text="2️⃣ Sunset",  callback_data=f"{prefix}_2"),
        InlineKeyboardButton(text="3️⃣ Forest",  callback_data=f"{prefix}_3"),
    ]
    row2 = [
        InlineKeyboardButton(text="4️⃣ Midnight", callback_data=f"{prefix}_4"),
        InlineKeyboardButton(text="5️⃣ Ocean",    callback_data=f"{prefix}_5"),
    ]
    return InlineKeyboardMarkup(inline_keyboard=[row1, row2])


def template_browser_keyboard(prefix: str, index: int, lang: str) -> InlineKeyboardMarkup:
    prev_index = 5 if index <= 1 else index - 1
    next_index = 1 if index >= 5 else index + 1
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=t("prev", lang), callback_data=f"{prefix}_nav_{prev_index}"),
                InlineKeyboardButton(text=t("next", lang), callback_data=f"{prefix}_nav_{next_index}"),
            ],
            [
                InlineKeyboardButton(
                    text=t("select", lang),
                    callback_data=f"{prefix}_select_{index}",
                )
            ],
        ]
    )


def restart_keyboard(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🔁 " + t("menu_create", lang), callback_data="restart"),
        InlineKeyboardButton(text="❌ " + t("menu_back",   lang), callback_data="exit"),
    ]])


# --------------------------------------------------------------------------- #
# Help / FAQ                                                                   #
# --------------------------------------------------------------------------- #

def help_keyboard(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t("faq_how",    lang), callback_data="faq_how")],
        [InlineKeyboardButton(text=t("faq_format", lang), callback_data="faq_format")],
        [InlineKeyboardButton(text=t("faq_lang",   lang), callback_data="faq_lang")],
        [InlineKeyboardButton(text=t("faq_image",  lang), callback_data="faq_image")],
        [InlineKeyboardButton(text=t("faq_privacy",lang), callback_data="faq_privacy")],
        [InlineKeyboardButton(text=t("faq_refund", lang), callback_data="faq_refund")],
    ])


def back_inline_keyboard(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=t("back", lang), callback_data="back_help"),
    ]])


# --------------------------------------------------------------------------- #
# Settings                                                                     #
# --------------------------------------------------------------------------- #

def settings_keyboard(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t("settings_language", lang), callback_data="set_lang")],
        [InlineKeyboardButton(text=t("settings_quota",    lang), callback_data="set_quota")],
    ])
