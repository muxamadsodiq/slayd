from __future__ import annotations

import os

from aiogram.types import FSInputFile, InputMediaPhoto, Message

from config import PREVIEWS_DIR
from i18n import t
from keyboards import TEMPLATE_NAMES, template_browser_keyboard


async def send_template_picker(message: Message, *, lang: str, prefix: str, index: int = 1) -> None:
    await message.answer_photo(
        photo=FSInputFile(os.path.join(PREVIEWS_DIR, f"template_{index}.png")),
        caption=f"{TEMPLATE_NAMES[index]}\n\n{t('template_pick_hint', lang)}",
        reply_markup=template_browser_keyboard(prefix, index, lang),
    )


async def update_template_picker(message: Message, *, lang: str, prefix: str, index: int) -> None:
    await message.edit_media(
        media=InputMediaPhoto(
            media=FSInputFile(os.path.join(PREVIEWS_DIR, f"template_{index}.png")),
            caption=f"{TEMPLATE_NAMES[index]}\n\n{t('template_pick_hint', lang)}",
        ),
        reply_markup=template_browser_keyboard(prefix, index, lang),
    )
