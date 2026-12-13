"""Команды и сообщения бота."""

import base64
import io
import logging
import time

from aiogram import Bot, F, Router
from aiogram.enums import ChatAction
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import BufferedInputFile, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message, URLInputFile
from openai import APIError

from bot.config import Settings
from bot.history import ChatStore
from bot.llm import LLM
from bot.media import Media

log = logging.getLogger(__name__)

TG_LIMIT = 4000          # Telegram принимает до 4096 знаков в сообщении, оставляем запас
EDIT_INTERVAL = 1.2      # не чаще одного обновления сообщения в секунду

HELP = (
    "Напишите вопрос, и я отвечу. Можно прислать картинку с подписью.\n\n"
    "/image описание: нарисовать картинку\n"
    "/video описание: снять короткий ролик\n"
    "/model выбрать модель\n"
    "/reset начать разговор заново\n"
    "/help эта подсказка"
)


def build_router(settings: Settings, store: ChatStore, llm: LLM, media: Media) -> Router:
    router = Router()

    def allowed(user_id: int) -> bool:
        # Без списка ALLOWED_USERS бот закрыт для всех, пока явно не задан ALLOW_ALL_USERS=true.
        return settings.allow_all_users or user_id in settings.allowed_users

    busy: set[int] = set()  # кто сейчас ждёт картинку или ролик: не больше одного заказа на человека

    @router.message(CommandStart())
    @router.message(Command("help"))
    async def start(message: Message) -> None:
        if not allowed(message.from_user.id):
            await message.answer(f"Нет доступа. Ваш Telegram ID: {message.from_user.id}")
            return
        model = store.model(message.from_user.id)
        await message.answer(f"{HELP}\n\nСейчас выбрана модель {model}.")

    @router.message(Command("reset"))
    async def reset(message: Message) -> None:
        if not allowed(message.from_user.id):
            return
        store.reset(message.from_user.id)
        await message.answer("История очищена, начинаем заново.")

    @router.message(Command("model"))
    async def choose_model(message: Message) -> None:
        if not allowed(message.from_user.id):
            return
        current = store.model(message.from_user.id)
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text=("✓ " if m == current else "") + m, callback_data=f"model:{m}")]
                for m in settings.models
            ]
        )
        await message.answer("Выберите модель:", reply_markup=keyboard)

    @router.callback_query(F.data.startswith("model:"))
    async def set_model(callback: CallbackQuery) -> None:
        if not allowed(callback.from_user.id):
            await callback.answer()
            return
        model = callback.data.split(":", 1)[1]
        if model not in settings.models:
            await callback.answer("Такой модели нет в списке", show_alert=True)
            return
        store.set_model(callback.from_user.id, model)
        await callback.answer()
        await callback.message.edit_text(f"Модель: {model}")

    @router.message(Command("image"))
    async def image(message: Message, command: CommandObject, bot: Bot) -> None:
        if not allowed(message.from_user.id):
            return
        if not command.args:
            await message.answer("Напишите, что нарисовать: /image кот в очках на мотоцикле")
            return
        if message.from_user.id in busy:
            await message.answer("Предыдущий заказ ещё выполняется, дождитесь его.")
            return
        busy.add(message.from_user.id)
        try:
            await bot.send_chat_action(message.chat.id, ChatAction.UPLOAD_PHOTO)
            result = await media.image(command.args)
        except Exception as e:  # noqa: BLE001
            log.warning("image error: %s", e)
            await message.answer(f"Не удалось создать картинку: {getattr(e, 'message', e)}")
            return
        finally:
            busy.discard(message.from_user.id)
        photo = BufferedInputFile(result, "image.png") if isinstance(result, bytes) else URLInputFile(result)
        await message.answer_photo(photo, caption=command.args[:1000])

    @router.message(Command("video"))
    async def video(message: Message, command: CommandObject) -> None:
        if not allowed(message.from_user.id):
            return
        if not command.args:
            await message.answer("Напишите, что снять: /video волны на закате, съёмка с дрона")
            return
        if message.from_user.id in busy:
            await message.answer("Предыдущий заказ ещё выполняется, дождитесь его.")
            return
        busy.add(message.from_user.id)
        wait = await message.answer("Ролик заказан. Обычно он готов за несколько минут, я пришлю его сюда.")
        try:
            data = await media.video(command.args)
            await message.answer_video(BufferedInputFile(data, "video.mp4"), caption=command.args[:1000])
            await wait.delete()
        except Exception as e:  # noqa: BLE001
            log.warning("video error: %s", e)
            await wait.edit_text(f"Не удалось создать ролик: {getattr(e, 'message', e)}")
        finally:
            busy.discard(message.from_user.id)

    @router.message(F.photo)
    async def photo(message: Message, bot: Bot) -> None:
        if not allowed(message.from_user.id):
            return
        buf = io.BytesIO()
        await bot.download(message.photo[-1], destination=buf)
        image_b64 = base64.b64encode(buf.getvalue()).decode()
        content = [
            {"type": "text", "text": message.caption or "Что на этой картинке?"},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}},
        ]
        await reply(message, bot, content)

    @router.message(F.text)
    async def text(message: Message, bot: Bot) -> None:
        if not allowed(message.from_user.id):
            await message.answer(f"Нет доступа. Ваш Telegram ID: {message.from_user.id}")
            return
        await reply(message, bot, message.text)

    async def reply(message: Message, bot: Bot, content) -> None:
        user_id = message.from_user.id
        store.add(user_id, "user", content)
        await bot.send_chat_action(message.chat.id, ChatAction.TYPING)

        sent = [await message.answer("…")]   # сообщения, на которые разбит ответ
        shown = [""]                          # что сейчас показано в каждом из них
        answer, last_edit = "", 0.0

        async def render(final: bool = False) -> None:
            nonlocal last_edit
            chunks = split(answer)
            # Ответ перерос текущее сообщение: дописываем его целиком и открываем следующее.
            while len(sent) < len(chunks):
                i = len(sent) - 1
                if shown[i] != chunks[i]:
                    await safe_edit(sent[i], chunks[i])
                    shown[i] = chunks[i]
                sent.append(await message.answer(chunks[len(sent)]))
                shown.append(chunks[len(sent) - 1])
                last_edit = time.monotonic()
            i = len(chunks) - 1
            if chunks[i] != shown[i] and (final or time.monotonic() - last_edit >= EDIT_INTERVAL):
                await safe_edit(sent[i], chunks[i])
                shown[i] = chunks[i]
                last_edit = time.monotonic()

        try:
            async for piece in llm.stream(store.model(user_id), store.messages(user_id)):
                answer += piece
                await render()
        except APIError as e:
            log.warning("airub API error: %s", e)
            store.reset(user_id)
            await safe_edit(sent[-1], f"Ошибка API: {getattr(e, 'message', e)}\nИстория очищена, попробуйте ещё раз.")
            return

        if not answer:
            await safe_edit(sent[-1], "Пустой ответ. Попробуйте переформулировать вопрос или выбрать другую модель.")
            return
        await render(final=True)
        store.add(user_id, "assistant", answer)

    return router


def split(text: str) -> list[str]:
    """Режет ответ на куски, которые помещаются в одно сообщение Telegram."""
    if not text:
        return [""]
    return [text[i : i + TG_LIMIT] for i in range(0, len(text), TG_LIMIT)]


async def safe_edit(message: Message, text: str) -> None:
    try:
        await message.edit_text(text)
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            raise
