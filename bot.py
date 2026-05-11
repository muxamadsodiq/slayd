import asyncio
import logging
import os

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

import config
from handlers import (
    admin,
    ai_quick,
    file_to_slides,
    info_screens,
    main_menu,
    manual_presentation,
    my_presentations,
    presentation,
    start,
    support,
    text_to_slides,
)
from services.db import init_db
from services.pptx_service import generate_all_previews

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def ensure_assets() -> None:
    os.makedirs(config.PREVIEWS_DIR, exist_ok=True)
    os.makedirs(config.OUTPUTS_DIR, exist_ok=True)
    os.makedirs(config.DATA_DIR, exist_ok=True)

    expected = [
        os.path.join(config.PREVIEWS_DIR, f"template_{i}.png")
        for i in range(1, 6)
    ]
    if not all(os.path.exists(p) for p in expected):
        logger.info("Generating template preview images...")
        await generate_all_previews()
        logger.info("Preview images generated.")

    logger.info("Initializing database at %s", config.DB_PATH)
    await init_db()


async def main() -> None:
    await ensure_assets()

    bot = Bot(token=config.BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    # Order matters:
    #   1. admin / start commands first (top-priority commands)
    #   2. FSM-flow routers next (they bind to specific states)
    #   3. main_menu LAST (its `@router.message()` catch-all matches any text)
    dp.include_router(admin.router)
    dp.include_router(start.router)
    dp.include_router(presentation.router)
    dp.include_router(ai_quick.router)
    dp.include_router(manual_presentation.router)
    dp.include_router(text_to_slides.router)
    dp.include_router(file_to_slides.router)
    dp.include_router(support.router)
    dp.include_router(my_presentations.router)
    dp.include_router(info_screens.router)
    dp.include_router(main_menu.router)

    logger.info("Bot is starting...")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        logger.info("Bot stopped.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Shutdown requested by user.")
