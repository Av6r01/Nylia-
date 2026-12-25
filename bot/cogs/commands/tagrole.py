from __future__ import annotations

from pathlib import Path
from typing import Optional

import aiosqlite
import discord
from discord.ext import commands

from utils.config import BRAND_NAME, OWNER_IDS

DB_PATH = Path(__file__).resolve().parents[2] / "db" / "tagrole.db"


class TagRole(commands.Cog):
    """Auto-assign a role when members wear a tag/keyword in their display name or status (>tagrole / >tr)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self) -> None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "CREATE TABLE IF NOT EXISTS tagrole_config ("
                "guild_id INTEGER PRIMARY KEY, role_id INTEGER, keyword TEXT, log_channel_id INTEGER)"
            )
            await db.commit()

    @commands.group(name="tagrole", aliases=["trole"], invoke_without_command=True, help="Configure tag roles (>tagrole setup|log|config|reset).")
    @commands.guild_only()
    async def tagrole(self, ctx: commands.Context):
        await self.tagrole_config(ctx)

    @tagrole.command(name="setup", help="Set the role and keyword (>tagrole setup @role <keyword>).")
    @commands.guild_only()
    async def tagrole_setup(self, ctx: commands.Context, role: discord.Role, *, keyword: str = ""):
        if not (ctx.author.id in OWNER_IDS or ctx.author.guild_permissions.manage_roles):
            return await ctx.reply("You need **Manage Roles** permission.", mention_author=False)
        kw = keyword.strip() or ctx.guild.name
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT INTO tagrole_config (guild_id, role_id, keyword) VALUES (?, ?, ?) "
                "ON CONFLICT(guild_id) DO UPDATE SET role_id=excluded.role_id, keyword=excluded.keyword",
                (ctx.guild.id, role.id, kw),
            )
            await db.commit()
        await ctx.reply(f"✅ TagRole configured: keyword **`{kw}`** → {role.mention}", mention_author=False)

    @tagrole.command(name="log", help="Set log channel for tag role assignments.")
    @commands.guild_only()
    async def tagrole_log(self, ctx: commands.Context, channel: discord.TextChannel):
        if not (ctx.author.id in OWNER_IDS or ctx.author.guild_permissions.manage_roles):
            return await ctx.reply("You need **Manage Roles** permission.", mention_author=False)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT INTO tagrole_config (guild_id, log_channel_id) VALUES (?, ?) "
                "ON CONFLICT(guild_id) DO UPDATE SET log_channel_id=excluded.log_channel_id",
                (ctx.guild.id, channel.id),
            )
            await db.commit()
        await ctx.reply(f"✅ TagRole log channel set to {channel.mention}.", mention_author=False)

    @tagrole.command(name="reset", help="Reset TagRole configuration.")
    @commands.guild_only()
    async def tagrole_reset(self, ctx: commands.Context):
        if not (ctx.author.id in OWNER_IDS or ctx.author.guild_permissions.manage_roles):
            return await ctx.reply("You need **Manage Roles** permission.", mention_author=False)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("DELETE FROM tagrole_config WHERE guild_id = ?", (ctx.guild.id,))
            await db.commit()
        await ctx.reply("🗑️ TagRole configuration reset.", mention_author=False)

    @tagrole.command(name="config", help="View current TagRole configuration.")
    @commands.guild_only()
    async def tagrole_config(self, ctx: commands.Context):
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute(
                "SELECT role_id, keyword, log_channel_id FROM tagrole_config WHERE guild_id = ?", (ctx.guild.id,)
            ) as cur:
                row = await cur.fetchone()
        if not row or not row[0]:
            return await ctx.reply("TagRole is not configured. Use `>tagrole setup @role <keyword>`.", mention_author=False)
        rid, kw, log_id = row
        embed = discord.Embed(title=f"🏷️ {BRAND_NAME} TagRole Config", color=0x5865F2)
        embed.add_field(name="Role", value=f"<@&{rid}>", inline=True)
        embed.add_field(name="Keyword", value=f"`{kw}`", inline=True)
        embed.add_field(name="Log Channel", value=f"<#{log_id}>" if log_id else "Not set", inline=True)
        await ctx.reply(embed=embed, mention_author=False)

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        if after.bot or not after.guild or not DB_PATH.exists():
            return
        if before.display_name == after.display_name:
            return
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute(
                "SELECT role_id, keyword, log_channel_id FROM tagrole_config WHERE guild_id = ?", (after.guild.id,)
            ) as cur:
                row = await cur.fetchone()
        if not row or not row[0] or not row[1]:
            return
        role_id, kw, log_id = row
        role = after.guild.get_role(role_id)
        if not role:
            return
        has_kw = kw.lower() in after.display_name.lower()
        try:
            if has_kw and role not in after.roles:
                await after.add_roles(role, reason=f"Matched TagRole keyword: {kw}")
                if log_id and (ch := after.guild.get_channel(log_id)):
                    await ch.send(f"🏷️ Added {role.mention} to {after.mention} (tag `{kw}`).")
            elif not has_kw and role in after.roles:
                await after.remove_roles(role, reason=f"Removed TagRole keyword: {kw}")
        except discord.HTTPException:
            pass


async def setup(bot: commands.Bot):
    await bot.add_cog(TagRole(bot))
