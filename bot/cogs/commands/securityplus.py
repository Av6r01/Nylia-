from __future__ import annotations

import discord
from discord.ext import commands

from utils.config import BRAND_NAME, OWNER_IDS
from utils.emoji import SUCCESS, ERROR, WARNING, ICON_SHIELD, PIN, NYLIA_SEARCH, ZBOT


class SecurityPlus(commands.Cog):
    """Security analysis & score tools (>securityscore, >ancheck, >adminbudget, >botcheck)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="securityscore", aliases=["serverhealth"], help="Calculate your server's overall security score.")
    @commands.guild_only()
    async def securityscore(self, ctx: commands.Context):
        g = ctx.guild
        score = 0
        notes = []
        if g.verification_level.value >= 2:
            score += 20
            notes.append(f"{SUCCESS} Verification level is Medium+")
        else:
            notes.append(f"{WARNING} Increase verification level")
        if g.explicit_content_filter.value >= 1:
            score += 15
            notes.append(f"{SUCCESS} Explicit content filter active")
        else:
            notes.append(f"{WARNING} Enable explicit content filter")
        admins = [m for m in g.members if not m.bot and m.guild_permissions.administrator]
        if len(admins) <= 5:
            score += 25
            notes.append(f"{SUCCESS} Low human admin count (`{len(admins)}`)")
        else:
            notes.append(f"{WARNING} High human admin count (`{len(admins)}`)")
        if g.me.guild_permissions.administrator:
            score += 20
            notes.append(f"{SUCCESS} {BRAND_NAME} has Administrator perm")
        else:
            notes.append(f"{WARNING} Give {BRAND_NAME} Administrator perm for Antinuke")
        if g.default_role.permissions.mention_everyone is False:
            score += 20
            notes.append(f"{SUCCESS} `@everyone` mention disabled for default role")
        else:
            notes.append(f"{WARNING} Disable `@everyone` for default role")
        color = 0x2ECC71 if score >= 80 else (0xF1C40F if score >= 50 else 0xE74C3C)
        embed = discord.Embed(
            title=f"{ICON_SHIELD} {g.name} — Security Score: {score}/100",
            description="\n".join(notes),
            color=color,
        )
        await ctx.reply(embed=embed, mention_author=False)

    @commands.command(name="ancheck", help="Quick antinuke permission & hierarchy check.")
    @commands.guild_only()
    async def ancheck(self, ctx: commands.Context):
        g = ctx.guild
        me = g.me
        lines = [
            f"{SUCCESS if me.guild_permissions.administrator else ERROR} Administrator Permission",
            f"{SUCCESS if me.guild_permissions.ban_members else ERROR} Ban Members",
            f"{SUCCESS if me.guild_permissions.kick_members else ERROR} Kick Members",
            f"{SUCCESS if me.guild_permissions.manage_roles else ERROR} Manage Roles",
            f"{SUCCESS if me.guild_permissions.manage_channels else ERROR} Manage Channels",
            f"{SUCCESS if me.guild_permissions.view_audit_log else ERROR} View Audit Log",
            f"{PIN} Bot Top Role Position: **`{me.top_role.position}`** / `{len(g.roles)}`",
        ]
        await ctx.reply(embed=discord.Embed(title=f"{NYLIA_SEARCH} {BRAND_NAME} Antinuke Check", description="\n".join(lines), color=0x5865F2), mention_author=False)

    @commands.command(name="adminbudget", help="List all roles and humans holding Administrator permission.")
    @commands.guild_only()
    async def adminbudget(self, ctx: commands.Context):
        g = ctx.guild
        admin_roles = [r.mention for r in g.roles if r.permissions.administrator and not r.managed]
        admin_users = [m.mention for m in g.members if not m.bot and m.guild_permissions.administrator]
        embed = discord.Embed(title="⚖️ Admin Budget Report", color=0xF39C12)
        embed.add_field(name=f"Admin Roles ({len(admin_roles)})", value=", ".join(admin_roles[:20]) or "None", inline=False)
        embed.add_field(name=f"Human Admins ({len(admin_users)})", value=", ".join(admin_users[:20]) or "None", inline=False)
        await ctx.reply(embed=embed, mention_author=False)

    @commands.command(name="botcheck", help="Identify unverified or dangerous-perm bots in the server.")
    @commands.guild_only()
    async def botcheck(self, ctx: commands.Context):
        risky = [
            f"• {m.mention} (`{m.id}`) — {'ADMIN' if m.guild_permissions.administrator else 'HIGH PERM'}"
            for m in ctx.guild.members
            if m.bot and m.id != self.bot.user.id and (m.guild_permissions.administrator or m.guild_permissions.ban_members)
        ]
        await ctx.reply(
            embed=discord.Embed(
                title=f"{ZBOT} Bot Risk Check ({len(risky)} flagged)",
                description="\n".join(risky[:25]) or f"{SUCCESS} No risky bots detected.",
                color=0xE74C3C if risky else 0x2ECC71,
            ),
            mention_author=False,
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(SecurityPlus(bot))
