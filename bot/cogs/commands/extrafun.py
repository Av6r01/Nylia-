from __future__ import annotations

import random
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

PICKUP_LINES = [
    "Are you a magician? Because whenever I look at you, everyone else disappears.",
    "Do you have a map? I keep getting lost in your eyes.",
    "Is your name Google? Because you have everything I've been searching for.",
    "Are you Wi-Fi? Because I'm feeling a strong connection.",
    "If you were a vegetable, you'd be a cute-cumber.",
]

FORTUNES = [
    "A big opportunity is right around the corner.",
    "Your hard work will soon pay off in a surprising way.",
    "Today is a great day to start something new.",
    "Someone appreciates you more than you realize.",
    "Good vibes and unexpected laughs are headed your way.",
]

FACTS = [
    "Honey never spoils — archaeologists found 3,000-year-old edible honey in Egypt.",
    "Octopuses have three hearts and blue blood.",
    "Bananas are berries, while strawberries technically aren't.",
    "A day on Venus is longer than a year on Venus.",
    "Sharks existed before trees.",
]

MOTIVATIONS = [
    "Small progress every day adds up to big results.",
    "Don't wait for the perfect moment — start now and make it great.",
    "Every expert was once a beginner who refused to quit.",
    "Focus on consistency, not perfection.",
    "You are closer than you think — keep going!",
]

NUM_EMOJIS = {
    "0": "0️⃣", "1": "1️⃣", "2": "2️⃣", "3": "3️⃣", "4": "4️⃣",
    "5": "5️⃣", "6": "6️⃣", "7": "7️⃣", "8": "8️⃣", "9": "9️⃣",
}


class ExtraFun(commands.Cog):
    """Merged fun & utility commands from REM-AIO, Arrkiii, and Pogy-Bot."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="fakeban", help="Send a funny fake ban message (prank only).")
    async def fakeban(self, ctx: commands.Context, member: discord.Member, *, reason: str = "Being too cool"):
        embed = discord.Embed(
            title="🔨 Member Banned (Fake!)",
            description=f"{member.mention} was **totally** banned from **{ctx.guild.name if ctx.guild else 'here'}**!\n**Reason:** {reason}",
            color=0xE74C3C,
        )
        embed.set_footer(text="Just a prank 😄")
        await ctx.send(embed=embed)

    @commands.command(name="howdumb", help="Check someone's dumbness meter.")
    async def howdumb(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        pct = random.randint(0, 100)
        await ctx.send(embed=discord.Embed(title="🤪 How Dumb?", description=f"{target.mention} is **{pct}%** dumb!", color=0xF39C12))

    @commands.command(name="simprate", help="Check someone's simp rate.")
    async def simprate(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        pct = random.randint(0, 100)
        await ctx.send(embed=discord.Embed(title="💘 Simp Rate", description=f"{target.mention} is **{pct}%** simp!", color=0xFF69B4))

    @commands.command(name="funrate", help="Rate anyone on cool, genius, lucky, clown, or chaos scale.")
    @app_commands.describe(category="Category (cool, genius, lucky, clown, chaos, swag)", member="Member to rate")
    async def funrate(self, ctx: commands.Context, category: str = "cool", member: Optional[discord.Member] = None):
        target = member or ctx.author
        cat = category.strip().title()[:20]
        pct = random.randint(0, 100)
        filled = int(10 * pct // 100)
        bar = "█" * filled + "░" * (10 - filled)
        await ctx.send(embed=discord.Embed(
            title=f"📊 {cat} Rate",
            description=f"{target.mention}: `[{bar}]` **{pct}%** {cat}!",
            color=0x5865F2,
        ))

    @commands.command(name="pickup", help="Get a random pickup line.")
    async def pickup(self, ctx: commands.Context):
        await ctx.send(embed=discord.Embed(title="😉 Pickup Line", description=random.choice(PICKUP_LINES), color=0xFF4F87))

    @commands.command(name="fortune", help="Reveal your fortune cookie message.")
    async def fortune(self, ctx: commands.Context):
        await ctx.send(embed=discord.Embed(title="🥠 Fortune Cookie", description=random.choice(FORTUNES), color=0xF1C40F))

    @commands.command(name="fact", help="Learn a random fun fact.")
    async def fact(self, ctx: commands.Context):
        await ctx.send(embed=discord.Embed(title="🧠 Fun Fact", description=random.choice(FACTS), color=0x3498DB))

    @commands.command(name="motivate", help="Get a motivational quote.")
    async def motivate(self, ctx: commands.Context):
        await ctx.send(embed=discord.Embed(title="🔥 Motivation", description=random.choice(MOTIVATIONS), color=0x2ECC71))

    @commands.command(name="rolldice", help="Roll a multi-sided dice (default 6 sides).")
    async def roll(self, ctx: commands.Context, sides: int = 6):
        s = max(2, min(sides, 1000))
        await ctx.send(f"🎲 {ctx.author.mention} rolled a **{random.randint(1, s)}** (d{s})!")

    @commands.command(name="texttoemoji", aliases=["emojify"], help="Convert text into Discord regional emojis.")
    async def texttoemoji(self, ctx: commands.Context, *, text: str):
        out = []
        for ch in text.lower()[:80]:
            if ch.isalpha():
                out.append(f":regional_indicator_{ch}:")
            elif ch in NUM_EMOJIS:
                out.append(NUM_EMOJIS[ch])
            elif ch == " ":
                out.append("   ")
            else:
                out.append(ch)
        await ctx.send(" ".join(out))

    @commands.command(name="serverbanner", help="Display the current server's banner image.")
    async def serverbanner(self, ctx: commands.Context):
        if not ctx.guild or not ctx.guild.banner:
            return await ctx.send("This server doesn't have a banner set.")
        embed = discord.Embed(title=f"🖼️ {ctx.guild.name}'s Banner", color=0x5865F2)
        embed.set_image(url=ctx.guild.banner.url)
        await ctx.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(ExtraFun(bot))
