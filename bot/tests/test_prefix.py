"""Prefix / mention resolution tests.

Run from the bot/ directory:  python -m unittest discover -s tests -v
"""
import unittest

from discord.ext import commands

BOT_ID = 1552382272563576912


class _FakeUser:
    id = BOT_ID


class _FakeBot:
    user = _FakeUser()


class _FakeMessage:
    def __init__(self, content):
        self.content = content


def prefixes_for(prefixes, content):
    """Resolve prefixes the way discord.py does in get_prefix()."""
    fn = commands.when_mentioned_or(*prefixes)
    return fn(_FakeBot(), _FakeMessage(content))


def mention_only_intros(content, bot_id=BOT_ID):
    """Mirror the mention cog's intro condition (bot mentioned + single token)."""
    mentioned = f"<@{bot_id}>" in content or f"<@!{bot_id}>" in content
    return mentioned and len(content.strip().split()) == 1


class PrefixTests(unittest.TestCase):
    def test_mention_prefix_both_formats(self):
        # discord.py when_mentioned_or must yield both <@id> and <@!id>.
        got = [p.strip() for p in prefixes_for([">"], f"<@{BOT_ID}> help")]
        self.assertIn(f"<@{BOT_ID}>", got)
        self.assertIn(f"<@!{BOT_ID}>", got)
        self.assertIn(">", got)

    def test_guild_prefix_variants(self):
        got = prefixes_for(["!"], "!help")
        self.assertIn("!", got)

    def test_mention_only_intro(self):
        self.assertTrue(mention_only_intros(f"<@{BOT_ID}>"))
        self.assertTrue(mention_only_intros(f"<@!{BOT_ID}>"))

    def test_mention_plus_command_no_intro(self):
        self.assertFalse(mention_only_intros(f"<@{BOT_ID}> help"))
        self.assertFalse(mention_only_intros(f"<@!{BOT_ID}> ping"))

    def test_unrelated_mention_no_intro(self):
        self.assertFalse(mention_only_intros(f"hey <@{BOT_ID}> look at this"))
        self.assertFalse(mention_only_intros("<@999999999999999999>"))


if __name__ == "__main__":
    unittest.main()
