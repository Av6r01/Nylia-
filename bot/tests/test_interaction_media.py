"""Interaction media tests (kill GIF fix + shared fallback architecture).

Run from bot/:  python -m unittest tests.test_interaction_media -v
Network-free: provider calls are monkeypatched where needed.
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from utils.interaction_media import (  # noqa: E402
    FALLBACK_GIFS,
    _valid_gif_url,
    fallback_url,
    local_fallback_path,
)


class InteractionMediaTests(unittest.TestCase):
    def test_fictional_actions_have_fallback_gifs(self):
        for action in ("kill", "stab", "bully"):
            self.assertTrue(FALLBACK_GIFS.get(action), action)
            for url in FALLBACK_GIFS[action]:
                self.assertTrue(_valid_gif_url(url), url)

    def test_all_fallback_urls_well_formed(self):
        for action, urls in FALLBACK_GIFS.items():
            self.assertTrue(urls, action)
            for url in urls:
                self.assertTrue(_valid_gif_url(url), f"{action}: {url}")

    def test_local_fallback_files_exist_for_fictional(self):
        for action in ("kill", "stab", "bully"):
            path = local_fallback_path(action)
            self.assertIsNotNone(path, action)
            self.assertGreater(path.stat().st_size, 10_000)

    def test_fallback_url_returns_known_entry(self):
        self.assertIn(fallback_url("kill"), FALLBACK_GIFS["kill"])

    def test_fun_fictional_action_sends_gif(self):
        # Static guard: send_fictional_action must resolve media and set image.
        src = pathlib.Path(__file__).resolve().parents[1] / "cogs" / "commands" / "fun.py"
        text = src.read_text(encoding="utf-8")
        start = text.index("async def send_fictional_action")
        body = text[start:start + 2500]
        self.assertIn("fetch_action_gif(action)", body)
        self.assertIn("set_image", body)
        self.assertIn("local_fallback_path(action)", body)


if __name__ == "__main__":
    unittest.main()
