"""Persistence tests for the logging event store (SQLite).

Run from bot/:  python -m unittest tests.test_logging_persistence -v
Uses a temp database + fake guild/channel — no Discord connection.
"""
import asyncio
import pathlib
import sys
import tempfile
import unittest

import discord

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import cogs.commands.logging as logging_mod  # noqa: E402
from cogs.commands.logging import Logging  # noqa: E402


class FakePerms:
    send_messages = True
    view_channel = True
    embed_links = True


class FakeChannel:
    def __init__(self, cid=555):
        self.id = cid
        self.sent = []

    def permissions_for(self, member):
        return FakePerms()

    async def send(self, view=None, delete_after=None, allowed_mentions=None, **kw):
        self.sent.append(view)

        class _Msg:
            id = 7001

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

    def get_guild(self, gid):
        return self._guild if gid == self._guild.id else None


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
    cog._boot_time = 0
    logging_mod.LOGS_DIR = tmpdir
    logging_mod.LOG_DB_PATH = str(pathlib.Path(tmpdir) / "server_logs.db")
    return cog


class PersistenceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.cog = make_cog(self._tmp.name)
        self.ch = FakeChannel()
        self.guild = FakeGuild(channels={555: self.ch})
        self.cog.bot = FakeBot(self.guild)
        self.cog.config_cache[self.guild.id] = {
            "log_enabled": {"message_events": True},
            "log_channels": {"message_events": 555},
            "ignore_channels": [],
            "ignore_roles": [],
            "ignore_users": [],
            "auto_delete_duration": None,
            "message_content_mode": "full",
        }

    def tearDown(self):
        self._tmp.cleanup()

    async def test_event_persisted_before_delivery_and_marked_delivered(self):
        embed = self.cog._create_modern_embed("Message Deleted")
        embed.add_field(name="Content", value="hello", inline=False)
        result = await self.cog._deliver_log(
            self.guild, "message_events", embed, 123, 999, event_key="msg-del:1"
        )
        self.assertEqual(result["status"], "delivered")
        self.assertEqual(result["message_id"], 7001)
        rows = await self.cog.get_recent_events(self.guild.id)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "delivered")
        self.assertEqual(rows[0]["discord_message_id"], 7001)
        self.assertEqual(rows[0]["event_key"], "msg-del:1")

    async def test_failed_delivery_remains_persisted(self):
        self.cog.config_cache[self.guild.id]["log_channels"] = {}
        embed = self.cog._create_modern_embed("Message Deleted")
        result = await self.cog._deliver_log(self.guild, "message_events", embed)
        self.assertEqual(result["status"], "failed")
        rows = await self.cog.get_recent_events(self.guild.id)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "failed")
        self.assertEqual(rows[0]["error_category"], "channel_not_configured")

    async def test_guild_isolation(self):
        embed = self.cog._create_modern_embed("X")
        await self.cog._deliver_log(self.guild, "message_events", embed)
        other = await self.cog.get_recent_events(1111)
        self.assertEqual(other, [])
        mine = await self.cog.get_recent_events(self.guild.id)
        self.assertEqual(len(mine), 1)

    async def test_pending_recovery_redelivers_once(self):
        # Simulate a crash after INSERT (pending) but before delivery:
        embed = self.cog._create_modern_embed("Recovered Event")
        embed.add_field(name="Content", value="from before restart", inline=False)
        row_id = await self.cog._persist_event(
            self.guild, "message_events", embed, 123, 999, event_key="msg-del:recover-1"
        )
        self.assertIsNotNone(row_id)
        # Fresh cog instance (same DB) boots and recovers.
        cog2 = make_cog(self._tmp.name)
        cog2.config_cache = self.cog.config_cache
        cog2.bot = FakeBot(self.guild)
        import time

        cog2._boot_time = time.time() + 3600  # row predates this boot
        await cog2._recover_pending_deliveries()
        rows = await cog2.get_recent_events(self.guild.id)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "delivered")
        self.assertEqual(len(self.ch.sent), 1)


class ForbiddenResp:
    status = 403
    reason = "Forbidden"


if __name__ == "__main__":
    unittest.main()
