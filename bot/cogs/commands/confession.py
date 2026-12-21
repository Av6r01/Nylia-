from __future__ import annotations

from pathlib import Path
import aiosqlite
import discord
from discord import app_commands
from discord.ext import commands

DB_PATH = Path(__file__).resolve().parents[2] / "db" / "confessions.db"


class Confession(commands.Cog):
    """Anonymous confession channel system (merged from Pogy-Bot)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self) -> None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "CREATE TABLE IF NOT EXISTS confession_config ("
                "guild_id INTEGER PRIMARY KEY, channel_id INTEGER, count INTEGER DEFAULT 0)"
            )
            await db.commit()

    @commands.hybrid_group(name="confession", invoke_without_command=True, help="Setup or send anonymous confessions.")
    async def confession(self, ctx: commands.Context):
        await ctx.send("Use `/confession setup <channel>` (Admin) or `/confession send <text>`.")

    @confession.command(name="setup", help="Set the anonymous confessions channel.")
    @commands.has_permissions(manage_guild=True)
    async def confession_setup(self, ctx: commands.Context, channel: discord.TextChannel):
        if not ctx.guild:
            return
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT INTO confession_config (guild_id, channel_id, count) VALUES (?, ?, 0) "
                "ON CONFLICT(guild_id) DO UPDATE SET channel_id=excluded.channel_id",
                (ctx.guild.id, channel.id),
            )
            await db.commit()
        await ctx.send(f"🤫 Anonymous confessions will now be posted in {channel.mention}.")

    @confession.command(name="send", help="Submit an anonymous confession.")
    @app_commands.describe(message="Your anonymous confession text")
    async def confession_send(self, ctx: commands.Context, *, message: str):
        if not ctx.guild:
            return await ctx.send("Use this inside a server.", ephemeral=True)
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute(
                "SELECT channel_id, count FROM confession_config WHERE guild_id = ?", (ctx.guild.id,)
            ) as cur:
                row = await cur.fetchone()
            if not row:
                return await ctx.send("Confessions aren't configured yet. An admin can run `/confession setup`.", ephemeral=True)
            ch_id, num = row[0], (row[1] or 0) + 1
            await db.execute("UPDATE confession_config SET count = ? WHERE guild_id = ?", (num, ctx.guild.id))
            await db.commit()

        ch = ctx.guild.get_channel(ch_id)
        if not isinstance(ch, discord.TextChannel):
            return await ctx.send("Configured confession channel no longer exists.", ephemeral=True)

        embed = discord.Embed(
            title=f"Anonymous Confession (#{num})",
            description=message.strip()[:2000],
            color=0x9B59B6,
        )
        embed.set_footer(text="Submit yours with /confession send")
        await ch.send(embed=embed)

        if ctx.interaction:
            await ctx.interaction.response.send_message(f"✅ Your confession (#{num}) was posted anonymously!", ephemeral=True)
        else:
            try:
                await ctx.message.delete()
            except discord.HTTPException:
                pass
            await ctx.send("✅ Confession sent!", delete_after=3)


async def setup(bot: commands.Bot):
    await bot.add_cog(Confession(bot))
