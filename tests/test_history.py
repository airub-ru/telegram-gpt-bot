"""Тесты истории и нарезки длинных ответов. Запуск: python -m unittest discover tests"""

import importlib.util
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bot.history import ChatStore  # noqa: E402


def load_split():
    """Берёт split() из handlers.py, не требуя установленных aiogram и openai."""
    attrs = ["Bot", "F", "Router", "ChatAction", "TelegramBadRequest", "Command", "CommandStart", "CallbackQuery",
             "InlineKeyboardButton", "InlineKeyboardMarkup", "Message", "APIError", "Settings", "LLM",
             "CommandObject", "BufferedInputFile", "URLInputFile", "Media", "AsyncOpenAI"]
    for name in ["aiogram", "aiogram.enums", "aiogram.exceptions", "aiogram.filters", "aiogram.types", "openai",
                 "bot.config", "bot.llm", "bot.media"]:
        if name not in sys.modules:
            stub = types.ModuleType(name)
            for attr in attrs:
                setattr(stub, attr, object)
            sys.modules[name] = stub
    spec = importlib.util.spec_from_file_location("handlers_under_test", ROOT / "bot" / "handlers.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.split, module.TG_LIMIT


class ChatStoreTest(unittest.TestCase):
    def test_default_and_switch_model(self):
        store = ChatStore("claude-sonnet-5-5", 10)
        self.assertEqual(store.model(1), "claude-sonnet-5-5")
        store.set_model(1, "gpt-5.4-mini")
        self.assertEqual(store.model(1), "gpt-5.4-mini")
        self.assertEqual(store.model(2), "claude-sonnet-5-5")

    def test_history_is_trimmed_and_starts_with_user(self):
        store = ChatStore("m", 4)
        for i in range(5):
            store.add(1, "user", f"q{i}")
            store.add(1, "assistant", f"a{i}")
        history = store.messages(1)
        self.assertLessEqual(len(history), 4)
        self.assertEqual(history[0]["role"], "user")
        self.assertEqual(history[-1]["content"], "a4")

    def test_reset_and_isolation(self):
        store = ChatStore("m", 10)
        store.add(1, "user", "a")
        store.add(2, "user", "b")
        store.reset(1)
        self.assertEqual(store.messages(1), [])
        self.assertEqual(store.messages(2)[0]["content"], "b")


class SplitTest(unittest.TestCase):
    def test_split_long_answer(self):
        split, limit = load_split()
        self.assertEqual(split(""), [""])
        self.assertEqual(split("abc"), ["abc"])
        text = "x" * (limit * 2 + 5)
        parts = split(text)
        self.assertEqual(len(parts), 3)
        self.assertTrue(all(len(p) <= limit for p in parts))
        self.assertEqual("".join(parts), text)


if __name__ == "__main__":
    unittest.main()
