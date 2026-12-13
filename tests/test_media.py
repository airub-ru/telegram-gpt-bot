"""Тесты разбора ответа о готовом ролике. Запуск: python -m unittest discover tests"""

import importlib.util
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_media():
    for name in ["httpx", "openai"]:
        if name not in sys.modules:
            stub = types.ModuleType(name)
            stub.AsyncOpenAI = object
            stub.AsyncClient = object
            sys.modules[name] = stub
    spec = importlib.util.spec_from_file_location("media_under_test", ROOT / "bot" / "media.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class VideoUrlTest(unittest.TestCase):
    def setUp(self):
        self.m = load_media()

    def test_url_in_different_places(self):
        cases = [
            {"status": "completed", "video_url": "https://cdn.example/a.mp4"},
            {"status": "succeeded", "data": {"output": "https://cdn.example/b.mp4"}},
            {"data": [{"url": "https://cdn.example/c.mp4"}], "status": "completed"},
            {"status": "completed", "metadata": {"result": {"url": "https://cdn.example/d.mp4?sig=1"}}},
        ]
        for c in cases:
            self.assertTrue(self.m.find_video_url(c).startswith("https://cdn.example/"), c)

    def test_status_lookup_and_no_url(self):
        self.assertEqual(self.m.find_key({"data": {"status": "in_progress"}}, "status"), "in_progress")
        self.assertIsNone(self.m.find_video_url({"status": "queued", "progress": 10}))


if __name__ == "__main__":
    unittest.main()
