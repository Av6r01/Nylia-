"""Delivery-pipeline tests for cogs.commands.logging.

Run from bot/:  python -m unittest tests.test_logging_delivery -v
Uses fake guild/channel objects — no Discord connection required.
"""
import asyncio
import pathlib
import sys
import tempfile
import unittest

import discord

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from cogs.commands.logging import LOG_CATEGORIES, Logging  # noqa: E402
import cogs.commands.logging as logging_mod  # noqa: E402


class FakePerms:
    def __init__(self, send=True, view=True, embed=True):
        self.send_messages = send
        self.view_channel = view
        self.embed_links = embed


class FakeChannel:
    def __init__(self, cid=555, perms=None, fail_with=None):
        self.id = cid
        self._perms = perms or FakePerms()
        self._fail_with = fail_with
        self.sent = []

    def permissions_for(self, member):
        return self._perms

    async def send(self, view=None, delete_after=None, allowed_mentions=None, **kw):
        if self._fail_with is not None:
            raise self._fail_with

        class _Msg:
            id = 9001

        self.sent.append(view)
        return _Msg()


class FakeGuild:
    def __init__(self, gid=4242, channels=None):
        self.id = gid
        self.name = "Test Guild"
        self.me = object()
        self._channels = channels or {}

    def get_channel(self, cid):
        return self._channels.get(cid)

    def get_member(self, uid):
        return None


class FakeBot:
    def __init__(self, guild):
        self._guild = guild

    def get_channel(self, cid):
        return self._guild.get_channel(cid)


def make_cog(tmpdir):
    cog = Logging.__new__(Logging)
    cog.bot = None
    cog.config_cache = {}
    cog.audit_cache = {}
    cog.config_lock = asyncio.Lock()
    cog.log_queue = {}
    cog._delivery_queue = asyncio.Queue(maxsize=500)
    cog._delivery_worker_task = None
    cog._seen_event_keys = {}
    cog._last_delivery = {}
    cog._delivery_stats = {}
    logging_mod.LOGS_DIR = tmpdir
    return cog


class DeliveryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.cog = make_cog(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _enable(self, cog, guild, channel_id=555, category="message_events"):
        cog.config_cache[guild.id] = {
            "log_enabled": {category: True},
            "log_channels": {category: channel_id},
            "ignore_channels": [],
            "ignore_roles": [],
            "ignore_users": [],
            "auto_delete_duration": None,
            "message_content_mode": "full",
        }

    async def test_no_config_skips(self):
        guild = FakeGuild(channels={555: FakeChannel()})
        self.cog.bot = FakeBot(guild)
        result = await self.cog._deliver_log(guild, "message_events", object())
        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["error_category"], "no_config")

    async def test_missing_channel_records_failure(self):
        guild = FakeGuild(channels={})
        self.cog.bot = FakeBot(guild)
        self._enable(self.cog, guild)
        result = await self.cog._deliver_log(guild, "message_events", object())
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error_category"], "channel_missing")

    async def test_forbidden_no_retry(self):
        ch = FakeChannel(fail_with=discord.Forbidden(FakeResp(), "nope"))
        guild = FakeGuild(channels={555: ch})
        self.cog.bot = FakeBot(guild)
        self._enable(self.cog, guild)
        result = await self.cog._deliver_log(guild, "message_events", object())
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error_category"], "forbidden")
        self.assertEqual(result["retry_count"], 0)

    async def test_no_send_permission(self):
        ch = FakeChannel(perms=FakePerms(send=False))
        guild = FakeGuild(channels={555: ch})
        self.cog.bot = FakeBot(guild)
        self._enable(self.cog, guild)
        result = await self.cog._deliver_log(guild, "message_events", object())
        self.assertEqual(result["error_category"], "missing_send_messages")
        self.assertEqual(ch.sent, [])

    async def test_success_saves_record(self):
        ch = FakeChannel()
        guild = FakeGuild(channels={555: ch})
        self.cog.bot = FakeBot(guild)
        self._enable(self.cog, guild)
        embed = self.cog._create_modern_embed("hello")
        result = await self.cog._deliver_log(guild, "message_events", embed)
        self.assertEqual(result["status"], "delivered")
        self.assertEqual(result["message_id"], 9001)
        self.assertEqual(len(ch.sent), 1)

    async def test_test_log_marked(self):
        ch = FakeChannel()
        guild = FakeGuild(channels={555: ch})
        self.cog.bot = FakeBot(guild)
        self._enable(self.cog, guild)
        result = await self.cog.send_test_log(guild, "message_events")
        self.assertEqual(result["status"], "delivered")
        self.assertTrue(result["test"])

    async def test_queue_dedupe_and_delivery(self):
        ch = FakeChannel()
        guild = FakeGuild(channels={555: ch})
        self.cog.bot = FakeBot(guild)
        self._enable(self.cog, guild)
        r1 = await self.cog._send_log(guild, "message_events", object(), event_key="k1")
        r2 = await self.cog._send_log(guild, "message_events", object(), event_key="k1")
        self.assertEqual(r1["status"], "queued")
        self.assertEqual(r2["status"], "skipped")
        await asyncio.wait_for(self.cog._delivery_queue.join(), timeout=5)
        self.assertEqual(len(ch.sent), 1)
        # NOTE: object() embed has no .color/send-compatible view in real
        # discord.py, but the fake channel accepts anything; delivery was
        # attempted exactly once thanks to dedupe.

    async def test_metadata_mode_hides_content(self):
        guild = FakeGuild()
        self.cog.bot = FakeBot(guild)
        self.cog.config_cache[guild.id] = {"message_content_mode": "metadata"}
        out = await self.cog._message_content(guild.id, "secret text")
        self.assertIn("metadata only", out)
        self.cog.config_cache[guild.id] = {"message_content_mode": "full"}
        out2 = await self.cog._message_content(guild.id, "hello")
        self.assertEqual(out2, "hello")

    def test_categories_cover_canonical_required(self):
        for required in ("message_events", "join_leave_events", "member_moderation",
                         "voice_events", "channel_events", "role_events",
                         "emoji_events", "reaction_events", "system_events"):
            self.assertIn(required, LOG_CATEGORIES)


class FakeResp:
    status = 403
    reason = "Forbidden"


if __name__ == "__main__":
    unittest.main()
