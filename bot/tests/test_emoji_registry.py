"""Registry sanity tests for the central emoji module.

Run from the bot/ directory:  python -m pytest tests/test_emoji_registry.py
or:                            python -m unittest discover -s tests
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from utils.emoji import (  # noqa: E402
    MODERATION_EMOJIS,
    get_action_emoji,
    get_badge_emoji,
    get_button_emoji,
    validate_emoji_registry,
)


class EmojiRegistryTests(unittest.TestCase):
    def test_registry_markup_valid(self):
        self.assertEqual(validate_emoji_registry(), [])

    def test_moderation_ban_kick_not_sword(self):
        self.assertIn("zban", MODERATION_EMOJIS["ban"])
        self.assertIn("kick", MODERATION_EMOJIS["kick"])
        self.assertNotIn("zsowrd", MODERATION_EMOJIS["ban"])
        self.assertNotIn("zsowrd", MODERATION_EMOJIS["kick"])

    def test_unknown_lookups_fall_back(self):
        for value in (
            get_action_emoji("does-not-exist"),
            get_badge_emoji("does-not-exist"),
            get_button_emoji("does-not-exist"),
        ):
            self.assertTrue(value)
            self.assertNotEqual(value, "None")


if __name__ == "__main__":
    unittest.main()
