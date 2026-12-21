from __future__ import annotations

import discord
from discord.ext import commands

from utils.config import BRAND_NAME


class ServerOverview(commands.Cog):
    """Provides the >server overview command so >server always works cleanly."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="server", aliases=["srv", "serverpanel"], help="Show a full overview of this server and quick server commands.")
    @commands.guild_only()
    async def server_cmd(self, ctx: commands.Context):
        g = ctx.guild
        if not g:
            return
        bots = sum(1 for m in g.members if m.bot)
        humans = (g.member_count or len(g.members)) - bots
        text_ch = len(g.text_channels)
        voice_ch = len(g.voice_channels)
        roles = len(g.roles)
        emojis = len(g.emojis)
        owner = g.owner.mention if g.owner else f"<@{g.owner_id}>"
        created = f"<t:{int(g.created_at.timestamp())}:F> (<t:{int(g.created_at.timestamp())}:R>)"

        embed = discord.Embed(
            title=f"{g.name} — Server Overview",
            description=(
                f"**Owner:** {owner}\n"
                f"**Server ID:** `{g.id}`\n"
                f"**Created:** {created}\n"
                f"**Boost Level:** `Level {g.premium_tier}` (`{g.premium_subscription_count or 0}` boosts)"
            ),
            color=0x5865F2,
        )
        if g.icon:
            embed.set_thumbnail(url=g.icon.url)
        embed.add_field(
            name="Members",
            value=f"Total: `{g.member_count or len(g.members)}`\nHumans: `{humans}`\nBots: `{bots}`",
            inline=True,
        )
        embed.add_field(
            name="Channels & Roles",
            value=f"Text: `{text_ch}`\nVoice: `{voice_ch}`\nRoles: `{roles}` • Emojis: `{emojis}`",
            inline=True,
        )
        embed.add_field(
            name="Quick Server Commands",
            value=(
                f"`{ctx.prefix}serverinfo` • `{ctx.prefix}servericon` • `{ctx.prefix}serverbanner`\n"
                f"`{ctx.prefix}membercount` • `{ctx.prefix}roleinfo` • `{ctx.prefix}channelinfo`\n"
                f"`{ctx.prefix}stats` • `{ctx.prefix}vcinfo` • `{ctx.prefix}banner server`"
            ),
            inline=False,
        )
        embed.set_footer(text=f"{BRAND_NAME} • Use {ctx.prefix}help and select Server for more commands")
        await ctx.reply(embed=embed, mention_author=False)


async def setup(bot: commands.Bot):
    await bot.add_cog(ServerOverview(bot))
