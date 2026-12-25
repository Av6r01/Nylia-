from __future__ import annotations

import io
import secrets
import string
import discord
from discord.ext import commands

from utils.config import BRAND_NAME, OWNER_IDS


class DumpAndTools(commands.Cog):
    """Export server data to .txt files + extra tools (>dumproles, >genpassword, >boosters, >botlist)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def _send_txt(self, ctx: commands.Context, filename: str, content: str):
        buf = io.BytesIO(content.encode("utf-8"))
        await ctx.reply(file=discord.File(buf, filename=filename), mention_author=False)

    @commands.command(name="dumproles", help="Export all server roles to a .txt file.")
    @commands.guild_only()
    async def dumproles(self, ctx: commands.Context):
        lines = [f"{r.id} | {r.name} | members={len(r.members)}" for r in reversed(ctx.guild.roles)]
        await self._send_txt(ctx, f"{ctx.guild.id}_roles.txt", "\n".join(lines))

    @commands.command(name="dumpchannels", help="Export all server channels to a .txt file.")
    @commands.guild_only()
    async def dumpchannels(self, ctx: commands.Context):
        lines = [f"{c.id} | {c.type} | {c.name}" for c in ctx.guild.channels]
        await self._send_txt(ctx, f"{ctx.guild.id}_channels.txt", "\n".join(lines))

    @commands.command(name="dumpvoicechannels", help="Export all voice channels to a .txt file.")
    @commands.guild_only()
    async def dumpvoicechannels(self, ctx: commands.Context):
        lines = [f"{c.id} | {c.name} | limit={c.user_limit}" for c in ctx.guild.voice_channels]
        await self._send_txt(ctx, f"{ctx.guild.id}_voice_channels.txt", "\n".join(lines))

    @commands.command(name="dumpcategories", help="Export all categories to a .txt file.")
    @commands.guild_only()
    async def dumpcategories(self, ctx: commands.Context):
        lines = [f"{c.id} | {c.name} | channels={len(c.channels)}" for c in ctx.guild.categories]
        await self._send_txt(ctx, f"{ctx.guild.id}_categories.txt", "\n".join(lines))

    @commands.command(name="dumpemotes", help="Export all server emojis to a .txt file.")
    @commands.guild_only()
    async def dumpemotes(self, ctx: commands.Context):
        lines = [f"{e.id} | {e.name} | animated={e.animated} | {e.url}" for e in ctx.guild.emojis]
        await self._send_txt(ctx, f"{ctx.guild.id}_emotes.txt", "\n".join(lines) or "No emojis")

    @commands.command(name="dumpusers", help="Export all cached server members to a .txt file.")
    @commands.guild_only()
    async def dumpusers(self, ctx: commands.Context):
        lines = [f"{m.id} | {m} | bot={m.bot}" for m in ctx.guild.members]
        await self._send_txt(ctx, f"{ctx.guild.id}_users.txt", "\n".join(lines))

    @commands.command(name="dumphumans", help="Export all human members to a .txt file.")
    @commands.guild_only()
    async def dumphumans(self, ctx: commands.Context):
        lines = [f"{m.id} | {m}" for m in ctx.guild.members if not m.bot]
        await self._send_txt(ctx, f"{ctx.guild.id}_humans.txt", "\n".join(lines))

    @commands.command(name="dumpbots", help="Export all bots in the server to a .txt file.")
    @commands.guild_only()
    async def dumpbots(self, ctx: commands.Context):
        lines = [f"{m.id} | {m}" for m in ctx.guild.members if m.bot]
        await self._send_txt(ctx, f"{ctx.guild.id}_bots.txt", "\n".join(lines))

    @commands.command(name="dumpbans", help="Export server ban list to a .txt file.")
    @commands.guild_only()
    async def dumpbans(self, ctx: commands.Context):
        if not (ctx.author.id in OWNER_IDS or ctx.author.guild_permissions.ban_members):
            return await ctx.reply("You need **Ban Members** permission.", mention_author=False)
        bans = [entry async for entry in ctx.guild.bans(limit=1000)]
        lines = [f"{b.user.id} | {b.user} | reason={b.reason}" for b in bans]
        await self._send_txt(ctx, f"{ctx.guild.id}_bans.txt", "\n".join(lines) or "No bans")

    @commands.command(name="genpassword", help="Generate a secure random password (sent ephemerally/DM).")
    async def genpassword(self, ctx: commands.Context, length: int = 16):
        n = max(8, min(length, 64))
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*()-_"
        pw = "".join(secrets.choice(alphabet) for _ in range(n))
        try:
            await ctx.author.send(f"🔐 Your generated password (`{n}` chars):\n||`{pw}`||")
            await ctx.reply("📩 Sent your generated password via DM.", mention_author=False)
        except discord.HTTPException:
            await ctx.reply(f"🔐 Password: ||`{pw}`||", delete_after=15, mention_author=False)

    @commands.command(name="boosters", help="List all server boosters.")
    @commands.guild_only()
    async def boosters(self, ctx: commands.Context):
        subs = ctx.guild.premium_subscribers
        desc = "\n".join(f"• {m.mention} (`{m.id}`)" for m in subs[:30]) or "*No boosters yet.*"
        await ctx.reply(embed=discord.Embed(title=f"🚀 {ctx.guild.name} Boosters ({len(subs)})", description=desc, color=0xF47FFF), mention_author=False)

    @commands.command(name="botlist", help="List all bots in the server.")
    @commands.guild_only()
    async def botlist(self, ctx: commands.Context):
        bots = [m for m in ctx.guild.members if m.bot]
        desc = "\n".join(f"• {b.mention} (`{b.id}`)" for b in bots[:30]) or "*No bots.*"
        await ctx.reply(embed=discord.Embed(title=f"🤖 {BRAND_NAME} Bot List ({len(bots)})", description=desc, color=0x5865F2), mention_author=False)

    @commands.command(name="timestamp", help="Get Discord timestamp formats for the current time.")
    async def timestamp(self, ctx: commands.Context):
        import time
        ts = int(time.time())
        fmts = "\n".join(f"`<t:{ts}:{f}>` → <t:{ts}:{f}>" for f in ("t", "T", "d", "D", "f", "F", "R"))
        await ctx.reply(embed=discord.Embed(title="🕒 Discord Timestamps", description=fmts, color=0x3498DB), mention_author=False)


async def setup(bot: commands.Bot):
    await bot.add_cog(DumpAndTools(bot))
