"""Настройки бота из переменных окружения (или файла .env)."""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()

# Модели, между которыми можно переключаться командой /model.
# Полный список: https://airub.ru/models (или GET https://api.airub.ru/v1/models).
DEFAULT_MODELS = [
    "claude-sonnet-5-5",
    "claude-haiku-5-5",
    "gpt-5.5",
    "gpt-5.4-mini",
    "grok-4.7",
]


def _split(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    bot_token: str
    airub_api_key: str
    base_url: str = "https://api.airub.ru/v1"
    default_model: str = "claude-sonnet-5-5"
    models: list[str] = field(default_factory=lambda: list(DEFAULT_MODELS))
    system_prompt: str = (
        "Ты полезный ассистент. Отвечай по-русски, коротко и по делу. "
        "Пиши обычным текстом, без Markdown-разметки: Telegram показывает её как есть."
    )
    history_limit: int = 20
    allowed_users: frozenset[int] = frozenset()
    allow_all_users: bool = False
    image_model: str = "gpt-image-2-c"
    video_model: str = "seedance-2.0-mini"
    video_seconds: int = 5


def load_settings() -> Settings:
    bot_token = os.getenv("BOT_TOKEN", "").strip()
    api_key = os.getenv("AIRUB_API_KEY", "").strip()
    if not bot_token:
        raise SystemExit("Не задан BOT_TOKEN. Получите токен у @BotFather и впишите его в .env")
    if not api_key:
        raise SystemExit("Не задан AIRUB_API_KEY. Создайте ключ в Личном кабинете airub.ru и впишите его в .env")

    models = _split(os.getenv("MODELS", "")) or list(DEFAULT_MODELS)
    default_model = os.getenv("DEFAULT_MODEL", "").strip() or models[0]
    if default_model not in models:
        models.insert(0, default_model)

    allowed = frozenset(int(x) for x in _split(os.getenv("ALLOWED_USERS", "")))

    return Settings(
        bot_token=bot_token,
        airub_api_key=api_key,
        base_url=os.getenv("AIRUB_BASE_URL", "").strip() or "https://api.airub.ru/v1",
        default_model=default_model,
        models=models,
        system_prompt=os.getenv("SYSTEM_PROMPT", "").strip() or Settings.system_prompt,
        history_limit=max(2, int(os.getenv("HISTORY_LIMIT", "20"))),
        allowed_users=allowed,
        allow_all_users=os.getenv("ALLOW_ALL_USERS", "").strip().lower() in {"1", "true", "yes"},
        image_model=os.getenv("IMAGE_MODEL", "").strip() or Settings.image_model,
        video_model=os.getenv("VIDEO_MODEL", "").strip() or Settings.video_model,
        video_seconds=max(1, int(os.getenv("VIDEO_SECONDS", "5"))),
    )
