"""End-to-end orchestrator: generate slides → fetch images → build PPTX → send.

All four user-facing flows (Create / AI-quick / Text / File) call into
`run_generation_pipeline` so the loading animation, error handling, quota
increment, DB save, and file delivery are identical and bug-free.
"""
from __future__ import annotations

import asyncio
import logging
import os
from typing import Optional

from aiogram import Bot
from aiogram.types import FSInputFile, Message

from i18n import t
from services.db import increment_quota, save_presentation, update_presentation_file_id
from services.groq_service import generate_slides
from services.pptx_service import create_presentation, fetch_images_for_slides

logger = logging.getLogger(__name__)


IMAGE_INTERVAL_LABELS = {
    0: {"uz": "—",        "ru": "—",        "en": "—"},
    1: {"uz": "Har slaydga", "ru": "Каждый",   "en": "Every slide"},
    2: {"uz": "Har 2-da",    "ru": "Каждый 2", "en": "Every 2nd"},
    3: {"uz": "Har 3-da",    "ru": "Каждый 3", "en": "Every 3rd"},
}

LANGUAGE_LABELS = {
    "uz": {"uz": "O'zbek",   "ru": "Узбекский", "en": "Uzbek"},
    "ru": {"uz": "Русский",  "ru": "Русский",   "en": "Russian"},
    "en": {"uz": "English",  "ru": "Английский","en": "English"},
}

TEMPLATE_NAMES = {1: "Aurora", 2: "Sunset", 3: "Forest", 4: "Midnight Gold", 5: "Ocean"}


def _frames(ui_lang: str, with_images: bool) -> list[str]:
    keys = ["generating", "gen_text"]
    if with_images:
        keys.append("gen_images")
    keys += ["gen_design", "gen_pack"]
    return [t(k, ui_lang) for k in keys]


async def _animate(message: Message, frames: list[str]) -> None:
    idx = 0
    try:
        while True:
            await asyncio.sleep(1.5)
            idx = (idx + 1) % len(frames)
            try:
                await message.edit_text(frames[idx])
            except Exception as exc:  # noqa: BLE001 — Telegram edit may race
                logger.debug("Loading edit skipped: %s", exc)
    except asyncio.CancelledError:
        raise


async def _cancel_task(task: asyncio.Task | None) -> None:
    if task is None or task.done():
        return
    task.cancel()
    try:
        await task
    except (asyncio.CancelledError, Exception):  # noqa: BLE001
        pass


async def run_generation_pipeline(
    *,
    chat_message: Message,
    bot: Bot,
    user_id: int,
    ui_lang: str,
    topic: str,
    content_lang: str,
    slide_count: int,
    words_per_slide: int,
    image_interval: int,
    template_id: int,
    goal: Optional[str] = None,
    source: str = "topic",
    source_text: Optional[str] = None,
) -> bool:
    """Run the full pipeline. Returns True on success, False on error.

    `chat_message` is the message used to anchor the loading-status edits.
    """
    with_images = image_interval > 0
    frames = _frames(ui_lang, with_images)

    loading_msg = await chat_message.answer(frames[0])
    anim_task = asyncio.create_task(_animate(loading_msg, frames))

    pptx_path: str | None = None
    pres_id: int | None = None

    try:
        slides = await generate_slides(
            topic=topic,
            slide_count=slide_count,
            language=content_lang,
            words_per_slide=words_per_slide,
            with_images=with_images,
            source_text=source_text,
        )

        if with_images:
            for idx, slide in enumerate(slides):
                if idx % image_interval != 0:
                    slide["image_prompt"] = ""
            await fetch_images_for_slides(slides)

        pres_id = await save_presentation(
            user_id=user_id,
            topic=topic,
            content_lang=content_lang,
            slide_count=slide_count,
            words_per_slide=words_per_slide,
            image_interval=image_interval,
            template_id=template_id,
            goal=goal,
            source=source,
            status="generating",
        )

        pptx_path = await create_presentation(
            slides, template_id, topic, with_images=with_images
        )

        await _cancel_task(anim_task)
        try:
            await loading_msg.edit_text(t("done", ui_lang))
        except Exception:  # noqa: BLE001
            pass

        lang_label = LANGUAGE_LABELS.get(content_lang, {}).get(ui_lang, content_lang)
        img_label = IMAGE_INTERVAL_LABELS.get(image_interval, {}).get(ui_lang, "—")
        caption = t(
            "result_caption", ui_lang,
            topic=topic, language=lang_label, count=slide_count,
            words=words_per_slide, images=img_label,
            template=TEMPLATE_NAMES.get(template_id, "—"),
        )

        sent = await bot.send_document(
            chat_id=chat_message.chat.id,
            document=FSInputFile(pptx_path),
            caption=caption,
        )

        if pres_id and sent.document:
            await update_presentation_file_id(pres_id, sent.document.file_id)

        await increment_quota(user_id)
        return True

    except Exception as exc:  # noqa: BLE001
        logger.exception("Generation failed: %s", exc)
        await _cancel_task(anim_task)
        try:
            await loading_msg.edit_text(t("error_generic", ui_lang))
        except Exception:  # noqa: BLE001
            await chat_message.answer(t("error_generic", ui_lang))
        return False

    finally:
        if pptx_path and os.path.exists(pptx_path):
            try:
                os.remove(pptx_path)
            except OSError as exc:
                logger.warning("Could not remove %s: %s", pptx_path, exc)


async def run_manual_presentation_pipeline(
    *,
    chat_message: Message,
    bot: Bot,
    user_id: int,
    ui_lang: str,
    topic: str,
    slides: list[dict],
    template_id: int,
    source: str = "manual",
    count_quota: bool = True,
    save_record: bool = True,
) -> bool:
    loading_msg = await chat_message.answer(t("manual_generating", ui_lang))
    pptx_path: str | None = None
    pres_id: int | None = None

    try:
        if save_record:
            pres_id = await save_presentation(
                user_id=user_id,
                topic=topic,
                content_lang=ui_lang,
                slide_count=len(slides),
                words_per_slide=0,
                image_interval=0,
                template_id=template_id,
                source=source,
                status="generating",
            )

        pptx_path = await create_presentation(
            slides, template_id, topic, with_images=False
        )

        try:
            await loading_msg.edit_text(t("done", ui_lang))
        except Exception:  # noqa: BLE001
            pass

        caption = t(
            "manual_result_caption", ui_lang,
            topic=topic,
            count=len(slides),
            template=TEMPLATE_NAMES.get(template_id, "—"),
        )
        sent = await bot.send_document(
            chat_id=chat_message.chat.id,
            document=FSInputFile(pptx_path),
            caption=caption,
        )

        if pres_id and sent.document:
            await update_presentation_file_id(pres_id, sent.document.file_id)

        if count_quota:
            await increment_quota(user_id)
        return True

    except Exception as exc:  # noqa: BLE001
        logger.exception("Manual presentation failed: %s", exc)
        try:
            await loading_msg.edit_text(t("error_generic", ui_lang))
        except Exception:  # noqa: BLE001
            await chat_message.answer(t("error_generic", ui_lang))
        return False

    finally:
        if pptx_path and os.path.exists(pptx_path):
            try:
                os.remove(pptx_path)
            except OSError as exc:
                logger.warning("Could not remove %s: %s", pptx_path, exc)


def sample_slides_for_lang(lang: str) -> tuple[str, list[dict]]:
    if lang == "ru":
        topic = "Образец презентации"
        slides = [
            {"slide": 1, "title": "Образец презентации", "content": "Это пример готового слайда. Здесь видно, как заголовок, текст и оформление выглядят внутри выбранного шаблона.", "image_prompt": ""},
            {"slide": 2, "title": "Структура", "content": "У каждого шаблона единая композиция: крупный заголовок сверху, основной текст по центру и аккуратная нумерация внизу слайда.", "image_prompt": ""},
            {"slide": 3, "title": "Использование", "content": "Если стиль вам подходит, вернитесь в меню и создайте свою презентацию через AI или вручную с этим же шаблоном.", "image_prompt": ""},
        ]
        return topic, slides
    if lang == "en":
        topic = "Sample Presentation"
        slides = [
            {"slide": 1, "title": "Sample Presentation", "content": "This is a ready-made sample slide so you can quickly preview how text and layout look inside the selected template.", "image_prompt": ""},
            {"slide": 2, "title": "Structure", "content": "Each template keeps a clean structure: strong title placement, readable body text, and balanced spacing across the slide.", "image_prompt": ""},
            {"slide": 3, "title": "Next Step", "content": "If you like this style, go back to the menu and create your own deck with AI mode or the manual mode using the same template.", "image_prompt": ""},
        ]
        return topic, slides

    topic = "Namunaviy taqdimot"
    slides = [
        {"slide": 1, "title": "Namunaviy taqdimot", "content": "Bu tayyor namuna slaydi. Shu yerda tanlangan shablon ichida sarlavha, matn va umumiy ko'rinish qanday chiqishini ko'rasiz.", "image_prompt": ""},
        {"slide": 2, "title": "Tuzilishi", "content": "Har bir shablonda sarlavha yuqorida, asosiy matn qulay o'qiladigan joyda va slayd pastida tartibli raqam ko'rinishida joylashadi.", "image_prompt": ""},
        {"slide": 3, "title": "Keyingi qadam", "content": "Agar uslub yoqsa, menyuga qaytib shu shablon bilan AI rejimida yoki qo'lda o'zingizning taqdimotingizni yarating.", "image_prompt": ""},
    ]
    return topic, slides
