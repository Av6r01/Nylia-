from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import aiosqlite
import discord
from discord import app_commands
from discord.ext import commands

from utils.config import BRAND_NAME

DB_PATH = Path(__file__).resolve().parents[2] / "db" / "social.db"


class ProposalView(discord.ui.View):
    def __init__(self, proposer: discord.Member, target: discord.Member):
        super().__init__(timeout=60)
        self.proposer = proposer
        self.target = target
        self.resolved = False

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.target.id:
            await interaction.response.send_message("This proposal isn't for you!", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Accept 💍", style=discord.ButtonStyle.success)
    async def accept(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.resolved:
            return
        self.resolved = True
        now = int(datetime.now(timezone.utc).timestamp())
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT OR REPLACE INTO marriages (user_id, partner_id, since) VALUES (?, ?, ?)",
                (self.proposer.id, self.target.id, now),
            )
            await db.execute(
                "INSERT OR REPLACE INTO marriages (user_id, partner_id, since) VALUES (?, ?, ?)",
                (self.target.id, self.proposer.id, now),
            )
            await db.commit()
        for item in self.children:
            item.disabled = True
        embed = discord.Embed(
            title="💖 Proposal Accepted!",
            description=f"{self.proposer.mention} and {self.target.mention} are now happily married! 🎉",
            color=0xFF69B4,
        )
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="Decline", style=discord.ButtonStyle.danger)
    async def decline(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.resolved:
            return
        self.resolved = True
        for item in self.children:
            item.disabled = True
        embed = discord.Embed(
            title="💔 Proposal Declined",
            description=f"{self.target.mention} declined {self.proposer.mention}'s proposal.",
            color=0x95A5A6,
        )
        await interaction.response.edit_message(embed=embed, view=self)


class Marry(commands.Cog):
    """Social marriage system (inspired by Pogy-Bot)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self) -> None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "CREATE TABLE IF NOT EXISTS marriages ("
                "user_id INTEGER PRIMARY KEY, partner_id INTEGER, since INTEGER)"
            )
            await db.commit()

    @commands.hybrid_command(name="marry", help="Propose marriage to another member.")
    @app_commands.describe(member="The member you want to propose to")
    async def marry(self, ctx: commands.Context, member: discord.Member):
        if member.id == ctx.author.id:
            return await ctx.send("You can't marry yourself!", ephemeral=True)
        if member.bot:
            return await ctx.send("You can't marry a bot!", ephemeral=True)

        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute(
                "SELECT user_id, partner_id FROM marriages WHERE user_id IN (?, ?)",
                (ctx.author.id, member.id),
            ) as cur:
                rows = await cur.fetchall()
        if rows:
            return await ctx.send("One of you is already married! Use `/divorce` first.", ephemeral=True)

        embed = discord.Embed(
            title="💍 Marriage Proposal",
            description=f"{member.mention}, **{ctx.author.display_name}** is asking you to marry them!\n\nDo you accept?",
            color=0xFF69B4,
        )
        embed.set_footer(text=f"{BRAND_NAME} Social • Expires in 60s")
        await ctx.send(embed=embed, view=ProposalView(ctx.author, member))

    @commands.command(name="divorce", help="Divorce your current partner.")
    async def divorce(self, ctx: commands.Context):
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute(
                "SELECT partner_id FROM marriages WHERE user_id = ?", (ctx.author.id,)
            ) as cur:
                row = await cur.fetchone()
            if not row:
                return await ctx.send("You aren't married to anyone.", ephemeral=True)
            partner_id = row[0]
            await db.execute("DELETE FROM marriages WHERE user_id IN (?, ?)", (ctx.author.id, partner_id))
            await db.commit()
        await ctx.send(embed=discord.Embed(
            title="💔 Divorced",
            description=f"{ctx.author.mention} and <@{partner_id}> are no longer married.",
            color=0x95A5A6,
        ))

    @commands.command(name="partner", help="Check who you or another member is married to.")
    @app_commands.describe(member="Member to check (defaults to you)")
    async def partner(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute(
                "SELECT partner_id, since FROM marriages WHERE user_id = ?", (target.id,)
            ) as cur:
                row = await cur.fetchone()
        if not row:
            return await ctx.send(f"{target.display_name} is not currently married.")
        partner_id, since = row
        await ctx.send(embed=discord.Embed(
            title="💑 Relationship Status",
            description=f"{target.mention} is married to <@{partner_id}>\n**Since:** <t:{since}:F> (<t:{since}:R>)",
            color=0xFF69B4,
        ))


async def setup(bot: commands.Bot):
    await bot.add_cog(Marry(bot))
