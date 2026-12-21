from __future__ import annotations

from pathlib import Path
from typing import Optional

import aiosqlite
import discord
from discord import app_commands
from discord.ext import commands

DB_PATH = Path(__file__).resolve().parents[2] / "db" / "starboard.db"


class Starboard(commands.Cog):
    """Starboard system (merged from Pogy-Bot)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self) -> None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "CREATE TABLE IF NOT EXISTS starboard_config ("
                "guild_id INTEGER PRIMARY KEY, channel_id INTEGER, threshold INTEGER DEFAULT 3)"
            )
            await db.execute(
                "CREATE TABLE IF NOT EXISTS starboard_posts ("
                "source_msg_id INTEGER PRIMARY KEY, board_msg_id INTEGER)"
            )
            await db.commit()

    @commands.hybrid_group(name="starboard", invoke_without_command=True, help="Configure the server starboard.")
    @commands.has_permissions(manage_guild=True)
    async def starboard(self, ctx: commands.Context):
        await ctx.send("Usage: `/starboard setup <channel> [threshold]` or `/starboard disable`")

    @starboard.command(name="setup", help="Enable starboard in a channel with a star threshold.")
    @commands.has_permissions(manage_guild=True)
    @app_commands.describe(channel="Channel to post starred messages", threshold="Stars needed (default: 3)")
    async def starboard_setup(self, ctx: commands.Context, channel: discord.TextChannel, threshold: int = 3):
        if not ctx.guild:
            return
        th = max(1, min(threshold, 50))
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT OR REPLACE INTO starboard_config (guild_id, channel_id, threshold) VALUES (?, ?, ?)",
                (ctx.guild.id, channel.id, th),
            )
            await db.commit()
        await ctx.send(embed=discord.Embed(
            title="⭐ Starboard Enabled",
            description=f"Messages reaching **{th}** ⭐ reactions will be posted in {channel.mention}.",
            color=0xF1C40F,
        ))

    @starboard.command(name="disable", help="Disable the starboard in this server.")
    @commands.has_permissions(manage_guild=True)
    async def starboard_disable(self, ctx: commands.Context):
        if not ctx.guild:
            return
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("DELETE FROM starboard_config WHERE guild_id = ?", (ctx.guild.id,))
            await db.commit()
        await ctx.send("⭐ Starboard has been disabled.")

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        if not payload.guild_id or str(payload.emoji) != "⭐":
            return
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute(
                "SELECT channel_id, threshold FROM starboard_config WHERE guild_id = ?",
                (payload.guild_id,),
            ) as cur:
                cfg = await cur.fetchone()
            if not cfg:
                return
            board_ch_id, threshold = cfg
            if payload.channel_id == board_ch_id:
                return

            channel = self.bot.get_channel(payload.channel_id)
            board_ch = self.bot.get_channel(board_ch_id)
            if not isinstance(channel, discord.TextChannel) or not isinstance(board_ch, discord.TextChannel):
                return
            try:
                msg = await channel.fetch_message(payload.message_id)
            except discord.HTTPException:
                return

            star_react = discord.utils.get(msg.reactions, emoji="⭐")
            count = star_react.count if star_react else 0
            if count < threshold:
                return

            async with db.execute(
                "SELECT board_msg_id FROM starboard_posts WHERE source_msg_id = ?", (msg.id,)
            ) as cur:
                existing = await cur.fetchone()

            embed = discord.Embed(
                description=msg.content or "*[No text content]*",
                color=0xF1C40F,
                timestamp=msg.created_at,
            )
            embed.set_author(name=msg.author.display_name, icon_url=msg.author.display_avatar.url)
            embed.add_field(name="Source", value=f"[Jump to message]({msg.jump_url})", inline=False)
            if msg.attachments:
                att = msg.attachments[0]
                if att.content_type and att.content_type.startswith("image/"):
                    embed.set_image(url=att.url)

            content = f"⭐ **{count}** | {channel.mention}"
            if existing:
                try:
                    board_msg = await board_ch.fetch_message(existing[0])
                    await board_msg.edit(content=content, embed=embed)
                except discord.HTTPException:
                    pass
            else:
                try:
                    board_msg = await board_ch.send(content=content, embed=embed)
                    await db.execute(
                        "INSERT OR REPLACE INTO starboard_posts (source_msg_id, board_msg_id) VALUES (?, ?)",
                        (msg.id, board_msg.id),
                    )
                    await db.commit()
                except discord.HTTPException:
                    pass


async def setup(bot: commands.Bot):
    await bot.add_cog(Starboard(bot))
