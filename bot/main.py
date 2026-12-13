"""Запуск бота: python -m bot.main"""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand

from bot.config import load_settings
from bot.handlers import build_router
from bot.history import ChatStore
from bot.llm import LLM
from bot.media import Media


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    settings = load_settings()
    if settings.allow_all_users:
        logging.warning("ALLOW_ALL_USERS=true: писать боту и тратить баланс может любой, кто его найдёт")
    elif not settings.allowed_users:
        logging.warning("ALLOWED_USERS пуст: бот никому не отвечает, кроме подсказки с Telegram ID")

    bot = Bot(settings.bot_token)
    dp = Dispatcher()
    store = ChatStore(settings.default_model, settings.history_limit)
    llm = LLM(settings.airub_api_key, settings.base_url, settings.system_prompt)
    media = Media(settings.airub_api_key, settings.base_url, settings.image_model, settings.video_model,
                  settings.video_seconds)
    dp.include_router(build_router(settings, store, llm, media))

    await bot.set_my_commands([
        BotCommand(command="image", description="Нарисовать картинку"),
        BotCommand(command="video", description="Снять короткий ролик"),
        BotCommand(command="model", description="Выбрать модель"),
        BotCommand(command="reset", description="Начать разговор заново"),
        BotCommand(command="help", description="Подсказка"),
    ])
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
