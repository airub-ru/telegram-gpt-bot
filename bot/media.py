"""Создание изображений и видео через API airub."""

import asyncio
import base64
import re

import httpx
from openai import AsyncOpenAI

DONE = {"completed", "succeeded", "success", "done", "finished"}
FAILED = {"failed", "failure", "error", "cancelled", "canceled", "expired"}
URL_RE = re.compile(r"https?://[^\s\"']+")


class Media:
    def __init__(self, api_key: str, base_url: str, image_model: str, video_model: str, video_seconds: int) -> None:
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        self.base_url = base_url.rstrip("/")
        self.headers = {"Authorization": f"Bearer {api_key}"}
        self.image_model = image_model
        self.video_model = video_model
        self.video_seconds = video_seconds

    async def image(self, prompt: str) -> bytes | str:
        """Возвращает картинку байтами или временной ссылкой, смотря что прислала модель."""
        result = await self.client.images.generate(model=self.image_model, prompt=prompt, size="1024x1024", n=1)
        item = result.data[0]
        if item.b64_json:
            return base64.b64decode(item.b64_json)
        return item.url

    async def video(self, prompt: str, timeout: int = 900, every: int = 10) -> bytes:
        """Заказывает ролик, ждёт готовности и возвращает файл ролика."""
        async with httpx.AsyncClient(timeout=60) as http:
            r = await http.post(f"{self.base_url}/video/generations", headers=self.headers,
                                json={"model": self.video_model, "prompt": prompt, "duration": self.video_seconds})
            r.raise_for_status()
            task = r.json()
            task_id = task.get("id") or task.get("task_id") or (task.get("data") or {}).get("task_id")
            if not task_id:
                raise RuntimeError(f"В ответе нет номера задачи: {str(task)[:200]}")
            for _ in range(timeout // every):
                await asyncio.sleep(every)
                r = await http.get(f"{self.base_url}/video/generations/{task_id}", headers=self.headers)
                r.raise_for_status()
                info = r.json()
                status = str(find_key(info, "status") or "").lower()
                if status in FAILED:
                    raise RuntimeError(f"Ролик не создан: {find_key(info, 'error') or find_key(info, 'fail_reason') or status}")
                url = find_video_url(info)
                if url and (status in DONE or not status):
                    # Ссылка на ролик в API airub открывается только с ключом.
                    headers = self.headers if url.startswith(self.base_url.rsplit("/v1", 1)[0]) else {}
                    file = await http.get(url, headers=headers, follow_redirects=True, timeout=300)
                    file.raise_for_status()
                    return file.content
            raise TimeoutError("Ролик не успел создаться, попробуйте позже")


def find_key(obj, key: str):
    """Ищет поле в ответе на любой глубине: разные модели кладут его по-разному."""
    if isinstance(obj, dict):
        if key in obj and obj[key] not in (None, ""):
            return obj[key]
        values = obj.values()
    elif isinstance(obj, list):
        values = obj
    else:
        return None
    for value in values:
        found = find_key(value, key)
        if found not in (None, ""):
            return found
    return None


def find_video_url(obj) -> str | None:
    """Находит в ответе ссылку на готовый ролик."""
    for key in ("video_url", "url", "output", "result_url", "content"):
        value = find_key(obj, key)
        if isinstance(value, str) and value.startswith("http"):
            return value
    urls = URL_RE.findall(str(obj))
    return next((u for u in urls if ".mp4" in u.lower()), urls[0] if urls else None)
