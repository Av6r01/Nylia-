from __future__ import annotations

import datetime
import random
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

from utils.config import BRAND_NAME, OWNER_IDS


class Ship(commands.Cog):
    """Love compatibility calculator (adapted from REM-AIO)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="matchrate", aliases=["lovemeter"], help="Calculate the daily love compatibility rate between two users.")
    @app_commands.describe(user1="First user", user2="Second user (optional)")
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def ship(
        self,
        ctx: commands.Context,
        user1: Optional[discord.Member] = None,
        user2: Optional[discord.Member] = None,
    ):
        if user1 is None:
            user1 = ctx.author
            if ctx.guild and len(ctx.guild.members) > 1:
                candidates = [m for m in ctx.guild.members if m.id != ctx.author.id and not m.bot]
                user2 = random.choice(candidates) if candidates else ctx.author
            else:
                user2 = ctx.author
        elif user2 is None:
            user2 = user1
            user1 = ctx.author

        if user1.id in OWNER_IDS and user2.id in OWNER_IDS:
            rate = 100
        else:
            now = datetime.datetime.now()
            day_seed = (now.day + now.month + now.year) / 3
            rng = random.Random((user1.id + user2.id) / day_seed)
            rate = rng.randint(1, 100)

        filled = int(12 * rate // 100)
        bar = "█" * filled + "░" * (12 - filled)

        if rate >= 90:
            verdict = "💖 Soulmates forever!"
        elif rate >= 70:
            verdict = "❤️ Amazing match!"
        elif rate >= 50:
            verdict = "💛 Pretty good chemistry!"
        elif rate >= 30:
            verdict = "🧡 There's a spark..."
        else:
            verdict = "💔 Better as friends."

        embed = discord.Embed(
            title="💞 Love Compatibility",
            description=(
                f"{user1.mention} × {user2.mention}\n\n"
                f"`[{bar}]` **{rate}%**\n"
                f"{verdict}"
            ),
            color=0xFF4F87,
        )
        embed.set_footer(text=f"{BRAND_NAME} Fun • Daily compatibility score")
        await ctx.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Ship(bot))
