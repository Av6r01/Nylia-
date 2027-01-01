"""Regression tests for console tracebacks reported by the owner.

1. customrole.on_message: a message containing only the prefix
   (e.g. ">") raised IndexError on ``content[len(prefix):].split()[0]``.
2. logging.on_raw_bulk_message_delete: discord.py delivers
   ``payload.message_ids`` as a **set**; slicing/indexing it raised
   ``'set' object is not subscriptable`` on every bulk purge.
"""

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import discord  # noqa: E402


class CustomRolePrefixOnlyTests(unittest.IsolatedAsyncioTestCase):
    async def test_prefix_only_message_does_not_raise(self):
        from cogs.commands.customrole import Customrole

        cog = object.__new__(Customrole)

        class FakeBot:
            async def get_prefix(self, message):
                return [">"]

        cog.bot = FakeBot()
        message = types.SimpleNamespace(
            author=types.SimpleNamespace(bot=False),
            content=">",
            guild=None,
        )
        await cog.on_message(message)  # must simply return

    async def test_prefix_plus_spaces_does_not_raise(self):
        from cogs.commands.customrole import Customrole

        cog = object.__new__(Customrole)

        class FakeBot:
            async def get_prefix(self, message):
                return [">", "!"]

        cog.bot = FakeBot()
        message = types.SimpleNamespace(
            author=types.SimpleNamespace(bot=False),
            content="!   ",
            guild=None,
        )
        await cog.on_message(message)


class BulkDeleteSetIdsTests(unittest.IsolatedAsyncioTestCase):
    async def test_bulk_delete_with_set_message_ids(self):
        from cogs.commands.logging import Logging

        cog = object.__new__(Logging)
        sent = {}

        async def fake_send_log(guild, category, embed, channel_id, _extra, event_key=None):
            sent["embed"] = embed
            sent["event_key"] = event_key

        class FakeGuild:
            id = 111

            def get_channel(self, channel_id):
                return None

        class FakeBot:
            def get_guild(self, guild_id):
                return FakeGuild()

        cog.bot = FakeBot()
        cog._send_log = fake_send_log
        cog._create_modern_embed = lambda title, **kw: discord.Embed(title=title)

        payload = types.SimpleNamespace(
            guild_id=111,
            channel_id=222,
            message_ids={300, 100, 200},  # discord.py delivers a set
        )
        await cog.on_raw_bulk_message_delete(payload)

        fields = {f.name: f.value for f in sent["embed"].fields}
        self.assertEqual(fields["Count"], "3")
        self.assertEqual(fields["Message IDs"], "100, 200, 300")
        self.assertTrue(sent["event_key"].startswith("bulk-del:222:100"))


if __name__ == "__main__":
    unittest.main()
