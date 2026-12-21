from __future__ import annotations

from pathlib import Path
from typing import Optional

import aiosqlite
import discord
from discord import app_commands
from discord.ext import commands

from utils.config import BRAND_NAME

DB_PATH = Path(__file__).resolve().parents[2] / "db" / "profiles.db"
PREMIUM_DB = Path(__file__).resolve().parents[2] / "db" / "premium.db"
SOCIAL_DB = Path(__file__).resolve().parents[2] / "db" / "social.db"


class Profile(commands.Cog):
    """User bio & profile card system (merged from Arrkiii & Pogy)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self) -> None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "CREATE TABLE IF NOT EXISTS user_bios ("
                "user_id INTEGER PRIMARY KEY, bio TEXT, color TEXT DEFAULT '#5865F2')"
            )
            await db.commit()

    @commands.command(name="bioset", aliases=["setbio"], help="Set your personal profile bio.")
    @app_commands.describe(bio="Your bio text (max 200 characters)")
    async def bioset(self, ctx: commands.Context, *, bio: str):
        clean = bio.strip()[:200]
        if not clean:
            return await ctx.send("Please provide a non-empty bio.", ephemeral=True)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT INTO user_bios (user_id, bio) VALUES (?, ?) "
                "ON CONFLICT(user_id) DO UPDATE SET bio=excluded.bio",
                (ctx.author.id, clean),
            )
            await db.commit()
        await ctx.send(embed=discord.Embed(
            title="✅ Bio Updated",
            description=clean,
            color=0x2ECC71,
        ))

    @commands.command(name="bioreset", aliases=["resetprofile"], help="Reset your personal profile bio.")
    async def bioreset(self, ctx: commands.Context):
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("DELETE FROM user_bios WHERE user_id = ?", (ctx.author.id,))
            await db.commit()
        await ctx.send(embed=discord.Embed(
            title="🗑️ Bio Reset",
            description="Your profile bio has been cleared.",
            color=0x95A5A6,
        ))

    @commands.hybrid_command(name="bioshow", aliases=["profilecard"], help="View your or another member's profile card.")
    @app_commands.describe(member="Member to inspect (defaults to you)")
    async def bioshow(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        bio = "No bio set yet. Use `/bioset` to add one!"
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT bio FROM user_bios WHERE user_id = ?", (target.id,)) as cur:
                row = await cur.fetchone()
                if row and row[0]:
                    bio = row[0]

        partner_txt = "Single"
        if SOCIAL_DB.exists():
            async with aiosqlite.connect(SOCIAL_DB) as db:
                try:
                    async with db.execute("SELECT partner_id FROM marriages WHERE user_id = ?", (target.id,)) as cur:
                        prow = await cur.fetchone()
                        if prow:
                            partner_txt = f"Married to <@{prow[0]}>"
                except Exception:
                    pass

        prem_txt = "Free"
        if PREMIUM_DB.exists():
            async with aiosqlite.connect(PREMIUM_DB) as db:
                try:
                    async with db.execute("SELECT tier, expires_at FROM user_premium WHERE user_id = ?", (target.id,)) as cur:
                        pr = await cur.fetchone()
                        if pr:
                            prem_txt = f"✨ {pr[0]}"
                except Exception:
                    pass

        embed = discord.Embed(
            title=f"🪪 {target.display_name}'s Profile",
            description=bio,
            color=0x5865F2,
        )
        embed.set_thumbnail(url=target.display_avatar.url)
        embed.add_field(name="User ID", value=f"`{target.id}`", inline=True)
        embed.add_field(name="Premium", value=prem_txt, inline=True)
        embed.add_field(name="Relationship", value=partner_txt, inline=True)
        embed.add_field(name="Account Created", value=f"<t:{int(target.created_at.timestamp())}:R>", inline=True)
        if isinstance(target, discord.Member) and target.joined_at:
            embed.add_field(name="Joined Server", value=f"<t:{int(target.joined_at.timestamp())}:R>", inline=True)
        embed.set_footer(text=f"{BRAND_NAME} Profile")
        await ctx.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Profile(bot))
