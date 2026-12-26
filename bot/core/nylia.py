# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀█░█░█░█▀▄░█▀█░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█▀█░▀▄▀░█▀▄░█░█░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
# ║   ░▀░▀░░▀░░▀░▀░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
# ║                                                                  ║
# ║            © 2026 NYLIA Devs — All Rights Reserved              ║
# ║                                                                  ║
# ║   discord  ──  https://discord.gg/TWtY6JDnVr                         ║
# ║   youtube  ──  https://youtube.com/@NyliaDevs                   ║
# ║   github   ──  https://github.com/NyliaDevs                     ║
# ║                                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

from __future__ import annotations
from discord.ext import commands, tasks
import discord
import aiohttp
import json
import jishaku
import asyncio
import typing
import time
from typing import List, Set, Dict
import aiosqlite
from utils.config import OWNER_IDS, BotName
from utils.Tools import getConfig, updateConfig
from .Context import Context
from colorama import Fore, Style, init
import importlib
import inspect

init(autoreset=True)

extensions: List[str] = [
    "cogs"
]

class nylia(commands.AutoShardedBot):
    def __init__(self, *arg, **kwargs):
        intents = discord.Intents.all()
        intents.presences = True
        intents.members = True
        super().__init__(command_prefix=self.get_prefix,
                         case_insensitive=True,
                         intents=intents,
                         status=discord.Status.do_not_disturb,
                         strip_after_prefix=True,
                         owner_ids=OWNER_IDS,
                         max_messages=1000,
                         allowed_mentions=discord.AllowedMentions(
                             everyone=False, replied_user=False, roles=False),
                         shard_count=1)
        self.status_index = 0
        self.status_list = []
        # In-memory high-speed caches to minimize database disk I/O latency
        self._prefix_cache: Dict[int, str] = {}
        self._np_cache: Set[int] = set()
        self._np_cache_time: float = 0.0

    async def setup_hook(self):
        await self.load_extensions()
        self.status_task.start()

    async def load_extensions(self):
        for extension in extensions:
            try:
                await self.load_extension(extension)
                print(Fore.GREEN + Style.BRIGHT + f"Loaded extension: {extension}")
            except Exception as e:
                print(f"{Fore.RED}{Style.BRIGHT}Failed to load extension {extension}. {e}")
        print(Fore.GREEN + Style.BRIGHT + "*" * 20)

    @tasks.loop(seconds=30)
    async def status_task(self):
        await self.wait_until_ready()
        if not self.guilds:
            return

        # Keep bot presence showing the global default prefix '>' (never leak a single guild's custom prefix)
        prefix = ">"

        user_count = sum(g.member_count or 0 for g in self.guilds)
        guild_count = len(self.guilds)

        self.status_list = [
            (discord.ActivityType.playing, f"{prefix}help | Security in your Server"),
            (discord.ActivityType.watching, f"{user_count} users"),
            (discord.ActivityType.watching, f"{guild_count} servers"),
            (discord.ActivityType.listening, "Killing Nukers"),
            (discord.ActivityType.playing, f"Protector {BotName}"),
        ]

        current = self.status_list[self.status_index % len(self.status_list)]
        await self.change_presence(activity=discord.Activity(type=current[0], name=current[1]))
        self.status_index += 1

    async def send_raw(self, channel_id: int, content: str, **kwargs) -> typing.Optional[discord.Message]:
        await self.http.send_message(channel_id, content, **kwargs)

    async def invoke_help_command(self, ctx: Context) -> None:
        return await ctx.send_help(ctx.command)

    async def fetch_message_by_channel(self, channel: discord.TextChannel, messageID: int) -> typing.Optional[discord.Message]:
        async for msg in channel.history(limit=1, before=discord.Object(messageID + 1), after=discord.Object(messageID - 1)):
            return msg

    async def get_prefix(self, message: discord.Message):
        # Ultra-low latency cached lookup: query DB at most once every 30s (invalidated immediately by np.py)
        now = time.time()
        if now - self._np_cache_time > 30.0:
            try:
                from pathlib import Path
                from datetime import datetime
                np_db = Path(__file__).resolve().parents[1] / "db" / "np.db"
                now_iso = datetime.utcnow().isoformat()
                async with aiosqlite.connect(np_db) as db:
                    await db.execute(
                        "CREATE TABLE IF NOT EXISTS np (id INTEGER PRIMARY KEY, expiry_time TEXT NULL)"
                    )
                    async with db.execute(
                        "SELECT id FROM np WHERE expiry_time IS NULL OR expiry_time > ?",
                        (now_iso,),
                    ) as cursor:
                        rows = await cursor.fetchall()
                        self._np_cache = {int(row[0]) for row in rows}
                        self._np_cache_time = now
            except Exception:
                pass

        is_np = (message.author.id in self._np_cache) or (message.author.id in OWNER_IDS)

        if message.guild:
            guild_id = message.guild.id
            prefix = self._prefix_cache.get(guild_id)
            if not prefix:
                try:
                    data = await getConfig(guild_id)
                    # An empty stored prefix would make every message a command
                    # candidate for everyone; fall back to the default.
                    prefix = data.get("prefix", ">") or ">"
                    self._prefix_cache[guild_id] = prefix
                except Exception:
                    prefix = ">"

            # Support case-insensitive prefix matching (e.g. 'a' and 'A' both work)
            prefix_variants = list(dict.fromkeys([prefix, prefix.lower(), prefix.upper()]))
            if is_np:
                prefix_variants.append('')
            return commands.when_mentioned_or(*prefix_variants)(self, message)
        else:
            if is_np:
                return commands.when_mentioned_or('>', '')(self, message)
            else:
                return commands.when_mentioned_or('>')(self, message)

    async def on_command_error(self, context: Context, error: Exception) -> None:
        """Swallow plain-chat/no-prefix CommandNotFound noise at Bot level.

        discord.py's default handler prints "Ignoring exception in command
        None" for every unknown word typed by no-prefix users (empty prefix
        matches every message) and for bare mentions. Unknown commands are
        not genuine errors; everything else keeps the default traceback
        printing so real failures stay visible in logs. The Errors cog
        listener still runs and handles user-facing replies for real errors.
        """
        if isinstance(error, commands.CommandNotFound):
            return
        await super().on_command_error(context, error)

    def set_cached_prefix(self, guild_id: int, prefix: str) -> None:
        """Immediately update the in-memory prefix cache for a guild."""
        self._prefix_cache[guild_id] = prefix

    async def on_message_edit(self, before, after):
        ctx: Context = await self.get_context(after, cls=Context)
        if before.content != after.content:
            if after.guild is None or after.author.bot:
                return
            if ctx.command is None:
                return
            if isinstance(ctx.channel, discord.Thread):
                return
            await self.invoke(ctx)

nylia = nylia
Nylia = nylia

def setup_bot():
    intents = discord.Intents.all()
    bot = nylia(intents=intents)
    return bot
