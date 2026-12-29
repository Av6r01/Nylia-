from __future__ import annotations

import random
from typing import Optional

import discord
from discord import ui
from discord.ext import commands

from utils.config import BRAND_NAME

TRUTHS = [
    "What is your biggest secret talent?",
    "Who is the funniest person in this server?",
    "What's the weirdest dream you've ever had?",
    "What is one app you spend way too much time on?",
    "Have you ever blamed lag when you really missed?",
]

DARES = [
    "Send a funny message in general chat using only emojis.",
    "Compliment the person above you in chat.",
    "Change your nickname for 5 minutes to something silly.",
    "Type a tongue twister in chat without typos.",
    "Share the last meme or photo reaction you thought of.",
]


class ToDView(ui.View):
    def __init__(self):
        super().__init__(timeout=180)

    @ui.button(label="Truth", style=discord.ButtonStyle.primary)
    async def truth_btn(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.send_message(
            embed=discord.Embed(title="Truth", description=random.choice(TRUTHS), color=0x3498DB)
        )

    @ui.button(label="Dare", style=discord.ButtonStyle.danger)
    async def dare_btn(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.send_message(
            embed=discord.Embed(title="Dare", description=random.choice(DARES), color=0xE74C3C)
        )

    @ui.button(label="Random", style=discord.ButtonStyle.success)
    async def rand_btn(self, interaction: discord.Interaction, button: ui.Button):
        is_t = random.choice([True, False])
        await interaction.response.send_message(
            embed=discord.Embed(
                title="Truth" if is_t else "Dare",
                description=random.choice(TRUTHS if is_t else DARES),
                color=0x3498DB if is_t else 0xE74C3C,
            )
        )


def _owoify_text(text: str) -> str:
    repl = {"r": "w", "l": "w", "R": "W", "L": "W", "na": "nya", "ne": "nye", "ni": "nyi", "no": "nyo", "nu": "nyu"}
    for k, v in repl.items():
        text = text.replace(k, v)
    return text + random.choice([" owo", " uwu", " >w<", " :3"])


class SocialRP(commands.Cog):
    """OwO-inspired social, actions, emotes, interactive Truth or Dare, and fun utilities."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    _GIF_ACTIONS = {"held hands with": "handhold", "high-fived": "highfive", "waved at": "wave", "snuggled with": "cuddle"}

    async def _fetch_action_gif(self, action: str):
        import aiohttp
        timeout = aiohttp.ClientTimeout(total=4)
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(f"https://api.otakugifs.xyz/gif?reaction={action}") as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        gif = data.get("reaction") or data.get("url")
                        if gif:
                            return gif
        except Exception:
            pass
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(f"https://nekos.best/api/v2/{action}") as resp:
                    if resp.status == 200:
                        results = (await resp.json()).get("results") or []
                        if results:
                            return results[0].get("url")
        except Exception:
            pass
        return None

    async def _action(self, ctx: commands.Context, verb: str, member: Optional[discord.Member], fallback: str):
        if member:
            desc = f"**{ctx.author.display_name}** {verb} **{member.display_name}**"
        else:
            desc = f"**{ctx.author.display_name}** {fallback}"
        embed = discord.Embed(description=desc, color=0xFF69B4)
        gif_action = self._GIF_ACTIONS.get(verb)
        if gif_action:
            gif_url = await self._fetch_action_gif(gif_action)
            if gif_url:
                embed.set_image(url=gif_url)
        await ctx.reply(embed=embed, mention_author=False)

    @commands.command(name="tod", help="Start an interactive Truth or Dare game with buttons!")
    async def tod(self, ctx: commands.Context):
        embed = discord.Embed(
            title=f"{BRAND_NAME} — Truth or Dare",
            description="Click **Truth**, **Dare**, or **Random** below to play!",
            color=0x5865F2,
        )
        await ctx.send(embed=embed, view=ToDView())

    @commands.command(name="cookie", help="Give someone a warm cookie.")
    async def cookie(self, ctx: commands.Context, member: discord.Member):
        await ctx.reply(f"🍪 {ctx.author.mention} gave {member.mention} a fresh cookie!", mention_author=False)

    @commands.command(name="pray", help="Pray for good luck for yourself or someone.")
    async def pray(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member.mention if member else "themselves"
        await ctx.reply(f"🙏 {ctx.author.mention} prayed for good luck for {target}!", mention_author=False)

    @commands.command(name="curse", help="Playfully curse someone's luck.")
    async def curse(self, ctx: commands.Context, member: discord.Member):
        await ctx.reply(f"👻 {ctx.author.mention} put a spooky luck curse on {member.mention}!", mention_author=False)

    @commands.command(name="owoify", help="Convert text into OwO style.")
    async def owoify(self, ctx: commands.Context, *, text: str):
        await ctx.reply(_owoify_text(text[:500]), mention_author=False)

    @commands.command(name="choose", help="Pick randomly between options separated by | or comma.")
    async def choose(self, ctx: commands.Context, *, options: str):
        sep = "|" if "|" in options else ","
        parts = [p.strip() for p in options.split(sep) if p.strip()]
        if len(parts) < 2:
            return await ctx.reply("Provide at least 2 options separated by `|` or `,`.", mention_author=False)
        await ctx.reply(f"I choose: **`{random.choice(parts)}`**", mention_author=False)

    @commands.command(name="suggest", help="Post a suggestion with upvote/downvote reactions.")
    async def suggest(self, ctx: commands.Context, *, idea: str):
        embed = discord.Embed(
            title="New Suggestion",
            description=idea[:1800],
            color=0x5865F2,
        )
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.display_avatar.url)
        msg = await ctx.send(embed=embed)
        for r in ("👍", "👎"):
            try:
                await msg.add_reaction(r)
            except discord.HTTPException:
                pass

    # Actions
    @commands.command(name="boop", help="Boop a member's nose.")
    async def boop(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        await self._action(ctx, "booped", member, "booped the air!")

    @commands.command(name="snuggle", help="Snuggle with a member.")
    async def snuggle(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        await self._action(ctx, "snuggled with", member, "curled up in a cozy blanket.")

    @commands.command(name="handhold", help="Hold someone's hand.")
    async def handhold(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        await self._action(ctx, "held hands with", member, "held their own hands.")

    @commands.command(name="highfive", help="Give someone a high five.")
    async def highfive(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        await self._action(ctx, "high-fived", member, "gave a high five to everyone!")

    @commands.command(name="nom", help="Playfully nom someone.")
    async def nom(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        await self._action(ctx, "nommed", member, "is snacking happily!")

    @commands.command(name="stare", help="Stare intently at someone.")
    async def stare(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        await self._action(ctx, "stared at", member, "stared into the void...")

    @commands.command(name="wave", help="Wave at someone.")
    async def wave(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        await self._action(ctx, "waved at", member, "waved hello to everyone!")

    # Emotes
    @commands.command(name="blush", help="Blush shyly.")
    async def blush(self, ctx: commands.Context):
        await self._action(ctx, "", None, "is blushing shyly!")

    @commands.command(name="pout", help="Pout dramatically.")
    async def pout(self, ctx: commands.Context):
        await self._action(ctx, "", None, "is pouting!")

    @commands.command(name="shrug", help="Shrug casually.")
    async def shrug(self, ctx: commands.Context):
        await ctx.reply(f"¯\\_(ツ)_/¯ — **{ctx.author.display_name}** shrugged.", mention_author=False)

    @commands.command(name="smug", help="Flash a smug grin.")
    async def smug(self, ctx: commands.Context):
        await self._action(ctx, "", None, "looks very smug right now.")

    @commands.command(name="wag", help="Wag happily.")
    async def wag(self, ctx: commands.Context):
        await self._action(ctx, "", None, "is wagging happily!")


async def setup(bot: commands.Bot):
    await bot.add_cog(SocialRP(bot))
