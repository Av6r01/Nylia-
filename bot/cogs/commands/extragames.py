from __future__ import annotations

import asyncio
import random
import time

import discord
from discord import ui
from discord.ext import commands

from utils.config import BRAND_NAME

TRIVIA_BANK = [
    ("What planet is known as the Red Planet?", ["Mars", "Venus", "Jupiter", "Saturn"], 0),
    ("Which language is used to build discord.py bots?", ["Java", "Python", "Ruby", "C#"], 1),
    ("What is the largest ocean on Earth?", ["Atlantic", "Indian", "Arctic", "Pacific"], 3),
    ("How many continents are there on Earth?", ["5", "6", "7", "8"], 2),
    ("What does HTTP stand for?", ["HyperText Transfer Protocol", "High Transfer Text Port", "Host Transfer Tool Protocol", "None"], 0),
    ("Which gas do plants absorb from the air?", ["Oxygen", "Nitrogen", "Carbon Dioxide", "Helium"], 2),
]

WYR_BANK = [
    ("Have the power to fly", "Be invisible whenever you want"),
    ("Never use social media again", "Never watch movies/YouTube again"),
    ("Live on the moon", "Live underwater"),
    ("Speak every language fluently", "Master every musical instrument"),
    ("Travel to the past", "Travel to the future"),
]

TRUTHS = [
    "What is the most embarrassing thing you've done in a voice channel?",
    "Who in this server makes you laugh the most?",
    "What is one skill you secretly wish you had?",
    "What is your biggest pet peeve online?",
]

DARES = [
    "Change your nickname to `I love Nylia` for 10 minutes.",
    "Send the 5th emoji in your recently used list with no context.",
    "Compliment the last person who spoke in this channel.",
    "Type a sentence using only your left hand.",
]


class TriviaButton(ui.Button["TriviaView"]):
    def __init__(self, idx: int, label: str):
        super().__init__(label=label, style=discord.ButtonStyle.secondary)
        self.idx = idx

    async def callback(self, interaction: discord.Interaction) -> None:
        view = self.view
        if view is None:
            return
        if interaction.user.id != view.author_id:
            await interaction.response.send_message(
                "Start your own trivia with `>trivia`!", ephemeral=True
            )
            return
        if view.answered:
            return
        view.answered = True
        for i, item in enumerate(view.children):
            if isinstance(item, ui.Button):
                item.disabled = True
                if i == view.correct_idx:
                    item.style = discord.ButtonStyle.success
                elif i == self.idx:
                    item.style = discord.ButtonStyle.danger
        msg = (
            f"🎉 Correct! The answer is **{self.label}**."
            if self.idx == view.correct_idx
            else "❌ Wrong answer! The correct option is highlighted in green."
        )
        await interaction.response.edit_message(content=msg, view=view)


class TriviaView(ui.View):
    def __init__(self, author_id: int, correct_idx: int, options: list[str]):
        super().__init__(timeout=30)
        self.author_id = author_id
        self.correct_idx = correct_idx
        self.answered = False
        for i, label in enumerate(options):
            self.add_item(TriviaButton(i, label))


class WYRView(ui.View):
    def __init__(self, a: str, b: str):
        super().__init__(timeout=60)
        self.votes_a: set[int] = set()
        self.votes_b: set[int] = set()
        self.a = a
        self.b = b

    @ui.button(label="Option A", style=discord.ButtonStyle.primary)
    async def opt_a(self, interaction: discord.Interaction, button: ui.Button["WYRView"]) -> None:
        self.votes_b.discard(interaction.user.id)
        self.votes_a.add(interaction.user.id)
        await interaction.response.edit_message(embed=self._embed(), view=self)

    @ui.button(label="Option B", style=discord.ButtonStyle.danger)
    async def opt_b(self, interaction: discord.Interaction, button: ui.Button["WYRView"]) -> None:
        self.votes_a.discard(interaction.user.id)
        self.votes_b.add(interaction.user.id)
        await interaction.response.edit_message(embed=self._embed(), view=self)

    def _embed(self) -> discord.Embed:
        return discord.Embed(
            title="🤔 Would You Rather?",
            description=(
                f"**A:** {self.a} — `{len(self.votes_a)}` vote(s)\n"
                f"**B:** {self.b} — `{len(self.votes_b)}` vote(s)"
            ),
            color=0x9B59B6,
        )


class ExtraGames(commands.Cog):
    """Upgraded interactive button games (>trivia, >wyr, >guessnum, >todtruth, >toddare, >fasttype)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="trivia", help="Play an interactive button-based trivia quiz.")
    async def trivia(self, ctx: commands.Context) -> None:
        q, opts, correct = random.choice(TRIVIA_BANK)
        embed = discord.Embed(title="🧠 Trivia Time!", description=f"**{q}**", color=0x5865F2)
        embed.set_footer(text=f"{BRAND_NAME} Games • You have 30 seconds")
        await ctx.send(embed=embed, view=TriviaView(ctx.author.id, correct, opts))

    @commands.command(name="wyr", aliases=["wouldyourather"], help="Start a live Would You Rather vote.")
    async def wyr(self, ctx: commands.Context) -> None:
        a, b = random.choice(WYR_BANK)
        v = WYRView(a, b)
        await ctx.send(embed=v._embed(), view=v)

    @commands.command(name="guessnum", help="Guess the secret number between 1 and 50.")
    async def guessnum(self, ctx: commands.Context) -> None:
        secret = random.randint(1, 50)
        await ctx.send("🔢 I'm thinking of a number between **1** and **50**! You have **5** tries.")
        for attempt in range(1, 6):
            try:
                msg = await self.bot.wait_for(
                    "message",
                    timeout=25.0,
                    check=lambda m: m.author == ctx.author and m.channel == ctx.channel and m.content.isdigit(),
                )
            except asyncio.TimeoutError:
                await ctx.send(f"⏰ Time's up! The number was **{secret}**.")
                return
            g = int(msg.content)
            if g == secret:
                await ctx.send(f"🎉 You got it in **{attempt}** tries! The number was **{secret}**.")
                return
            hint = "higher" if g < secret else "lower"
            await ctx.send(f"Go **{hint}**! ({5 - attempt} tries left)")
        await ctx.send(f"💔 Out of tries! The number was **{secret}**.")

    @commands.command(name="todtruth", help="Get a random Truth question.")
    async def truth(self, ctx: commands.Context) -> None:
        await ctx.send(embed=discord.Embed(title="🫣 Truth", description=random.choice(TRUTHS), color=0x3498DB))

    @commands.command(name="toddare", help="Get a random Dare challenge.")
    async def dare(self, ctx: commands.Context) -> None:
        await ctx.send(embed=discord.Embed(title="🔥 Dare", description=random.choice(DARES), color=0xE74C3C))

    @commands.command(name="fasttype", help="Test your typing speed in Discord!")
    async def fasttype(self, ctx: commands.Context) -> None:
        phrases = [
            "nylia protects this server from nukers",
            "fast typing wins every single match",
            "discord bots are super fun to build",
        ]
        target = random.choice(phrases)
        await ctx.send(f"⌨️ **Type this fast:**\n`{target}`")
        start = time.monotonic()
        try:
            await self.bot.wait_for(
                "message",
                timeout=20.0,
                check=lambda m: m.author == ctx.author and m.channel == ctx.channel and m.content.strip().lower() == target,
            )
        except asyncio.TimeoutError:
            await ctx.send("⏰ Time's up!")
            return
        elapsed = time.monotonic() - start
        wpm = round((len(target.split()) / max(elapsed, 0.1)) * 60)
        await ctx.send(f"🏁 Nice! **{elapsed:.2f}s** (`~{wpm} WPM`)!")


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ExtraGames(bot))
