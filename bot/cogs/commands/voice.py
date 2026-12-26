# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█░░░█░█░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
# ║   ░▀▀▀░▀▀▀░▀▀░░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
# ║                                                                  ║
# ║            © 2026 NYLIA Devs — All Rights Reserved              ║
# ║                                                                  ║
# ║   discord  ──  https://discord.gg/TWtY6JDnVr                      ║
# ║   youtube  ──  https://youtube.com/@NYLIADevs                   ║
# ║   github   ──  https://github.com/RayExo                        ║
# ║                                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

import discord
from utils.emoji import CROSS, TICK
from utils.cv2 import CV2
from discord.ext import commands
from discord.utils import get
import os
from utils.Tools import *
from typing import Optional, Union
from discord.ext.commands import Context
from utils import Paginator, DescriptionEmbedPaginator, FieldPagePaginator, TextPaginator
from utils import *
from utils.vcGuard import (
    load_all_guards,
    get_guard,
    set_guard,
    disable_guard,
    is_allowed,
    schedule_owner_grace,
    cancel_owner_grace,
    allow_target,
    remove_allowed_target,
    server_logger,
)
import logging

logger = logging.getLogger("voice_guard")
notice_cooldown = {}
attempt_counts = {}


def _vc_guard_box(title: str, *sections: str) -> CV2:
    return CV2(title, *sections)


class Voice(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        self.color = 0xFF0000

    async def cog_load(self):
        await load_all_guards()

    def _resolve_vc(self, ctx: commands.Context, channel: Optional[discord.VoiceChannel] = None) -> Optional[discord.VoiceChannel]:
        if channel is not None:
            return channel
        if ctx.author.voice and isinstance(ctx.author.voice.channel, discord.VoiceChannel):
            return ctx.author.voice.channel
        return None

    def _can_manage_guard(self, ctx: commands.Context, guard: dict) -> bool:
        return (
            ctx.author.id == int(guard["ownerId"])
            or ctx.author.id == ctx.guild.owner_id
            or ctx.author.guild_permissions.manage_channels
            or ctx.author.guild_permissions.administrator
        )

    async def _set_vc_status_safe(self, channel: discord.VoiceChannel, status_text: Optional[str]) -> bool:
        try:
            await channel.edit(status=status_text)
            return True
        except (TypeError, discord.Forbidden, discord.HTTPException):
            return False

    async def _apply_guard_permissions(
        self,
        channel: discord.VoiceChannel,
        allowed_member_ids: list[int],
        bot_member: Optional[discord.Member],
    ) -> tuple[bool, int]:
        """Lock @everyone connect=False and grant connect=True to allowed members + bot."""
        locked = False
        granted = 0
        try:
            await channel.set_permissions(
                channel.guild.default_role,
                connect=False,
                reason="NYLIA VC Guard: locked for everyone except allowed session members",
            )
            locked = True
        except (discord.Forbidden, discord.HTTPException) as e:
            logger.warning(f"[VC Guard] Failed to lock @everyone: {e}")

        if bot_member is not None:
            try:
                await channel.set_permissions(
                    bot_member,
                    connect=True,
                    view_channel=True,
                    move_members=True,
                    reason="NYLIA VC Guard: bot guard permissions",
                )
            except (discord.Forbidden, discord.HTTPException):
                pass

        for uid in allowed_member_ids:
            m = channel.guild.get_member(uid)
            if m is None:
                continue
            try:
                await channel.set_permissions(
                    m,
                    connect=True,
                    reason="NYLIA VC Guard: allowed session member",
                )
                granted += 1
            except (discord.Forbidden, discord.HTTPException) as e:
                logger.warning(f"[VC Guard] Failed to grant connect to {uid}: {e}")

        return locked, granted

    async def _clear_guard_permissions(
        self,
        channel: discord.VoiceChannel,
        guard: dict,
    ) -> None:
        """Unlock @everyone and clear session connect overwrites added by VC Guard."""
        try:
            await channel.set_permissions(
                channel.guild.default_role,
                connect=None,
                reason="NYLIA VC Guard: session ended (unguard)",
            )
        except (discord.Forbidden, discord.HTTPException) as e:
            logger.warning(f"[VC Guard] Failed to unlock @everyone: {e}")

        for uid in guard.get("allowed_users", []):
            m = channel.guild.get_member(int(uid))
            if m is None:
                continue
            try:
                await channel.set_permissions(
                    m,
                    connect=None,
                    reason="NYLIA VC Guard: session ended (unguard)",
                )
            except (discord.Forbidden, discord.HTTPException):
                pass

        for rid in guard.get("allowed_roles", []):
            r = channel.guild.get_role(int(rid))
            if r is None:
                continue
            try:
                await channel.set_permissions(
                    r,
                    connect=None,
                    reason="NYLIA VC Guard: session ended (unguard)",
                )
            except (discord.Forbidden, discord.HTTPException):
                pass

    def _clear_channel_attempts(self, guild_id: int, channel_id: int) -> None:
        stale = [k for k in attempt_counts if k[0] == guild_id and k[1] == channel_id]
        for k in stale:
            attempt_counts.pop(k, None)

    @commands.group(name="voice", invoke_without_command=True, aliases=['vc'])
    @blacklist_check()
    @ignore_check()
    async def vc(self, ctx: commands.Context):
        if ctx.subcommand_passed is None:
            await ctx.send_help(ctx.command)
            ctx.command.reset_cooldown(ctx)

    @vc.command(name="kick",
                help="Removes a user from the voice channel.",
                usage="voice kick <member>")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(administrator=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    async def _kick(self, ctx, *, member: discord.Member):
        if member.voice is None:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                f"{str(member)} is not connected to any voice channel",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        ch = member.voice.channel.mention
        await member.edit(voice_channel=None,
                          reason=f"Disconnected by {str(ctx.author)}")
        embed2 = discord.Embed(title=f"{TICK} Success",

            description=f"{str(member)} has been disconnected from {ch}",
            color=self.color)
        embed2.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
        embed2.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
        return await ctx.reply(embed=embed2)

    @vc.command(name="kickall",
                help="Disconnect all members from the voice channel.",
                usage="voice kick all")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(administrator=True)
    #@commands.bot_has_permissions(move_members=True)
    
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    async def _kickall(self, ctx):
        if ctx.author.voice is None:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                "You are not connected to any voice channels.",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        count = 0
        ch = ctx.author.voice.channel.mention
        for member in ctx.author.voice.channel.members:
            await member.edit(
                voice_channel=None,
                reason=f"Disconnect All Command Executed By: {str(ctx.author)}")
            count += 1
        embed2 = discord.Embed(title=f"{TICK} Success",

            description=f"Disconnected {count} members from {ch}",
            color=self.color)
        embed2.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
        embed2.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
        return await ctx.reply(embed=embed2)

    @vc.command(name="mute",
                help="mute a member in voice channel .",
                usage="voice mute <member>")
    @commands.has_guild_permissions(mute_members=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    async def _mute(self, ctx, *, member: discord.Member = None):
        if member is None:
            embed = discord.Embed(
                title=f"{CROSS} Error",
                description="You need to mention a member to mute.",
                color=self.color
            )
            embed.set_footer(
                text=f"Requested by: {ctx.author}",
                icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url
            )
            return await ctx.reply(embed=embed)

        if member.voice is None:
            embed = discord.Embed(
                title=f"{CROSS} Error",
                description=f"{str(member)} is not connected to any voice channels.",
                color=self.color
            )
            embed.set_footer(
                text=f"Requested by: {ctx.author}",
                icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url
            )
            return await ctx.reply(embed=embed)

        if member.voice.mute:
            embed = discord.Embed(
                title=f"{CROSS} Error",
                description=f"{str(member)} is already muted in the voice channel.",
                color=self.color
            )
            embed.set_footer(
                text=f"Requested by: {ctx.author}",
                icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url
            )
            return await ctx.reply(embed=embed)

        await member.edit(mute=True)
        embed = discord.Embed(
            title=f"{TICK} Success",
            description=f"{str(member)} has been muted in {member.voice.channel.mention}.",
            color=self.color
        )
        embed.set_footer(
            text=f"Requested by: {ctx.author}",
            icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url
        )
        return await ctx.reply(embed=embed)

    @vc.command(name="unmute",
                help="Unmute a member in the voice channel.",
                usage="voice unmute <member>")
    @blacklist_check()
    @ignore_check()
    @commands.has_guild_permissions(mute_members=True)
    #@commands.bot_has_permissions(mute_members=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    async def vcunmute(self, ctx, *, member: discord.Member):
        if member.voice is None:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                f"{str(member)} is not connected to any voice channel.",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        if member.voice.mute == False:
            embed2 = discord.Embed(title=f"{CROSS} Error",

                description=
                f"{str(member)} is already unmuted in the voice channel.",
                color=self.color)
            embed2.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed2.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed2)
        ch = member.voice.channel.mention
        embed3 = discord.Embed(title=f"{TICK} Success",

            description=f"{str(member)} has been unmuted in {ch}",
            color=self.color)
        embed3.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
        embed3.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
        await member.edit(mute=False, reason=f"Unmuted by {str(ctx.author)}")
        return await ctx.reply(embed=embed3)

    @vc.command(name="muteall",
                help="Mute all members in a voice channel.",
                usage="voice muteall")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(administrator=True)
    #@commands.bot_has_permissions(mute_members=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    async def _muteall(self, ctx):
        if ctx.author.voice is None:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                "You are not connected to any voice channel.",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        count = 0
        ch = ctx.author.voice.channel.mention
        for member in ctx.author.voice.channel.members:
            if member.voice.mute == False:
                await member.edit(
                    mute=True,
                    reason=
                    f"voice muteall Command Executed by {str(ctx.author)}")
                count += 1
        embed2 = discord.Embed(title=f"{TICK} Success",
                               description=f"Muted {count} members in {ch}",
                               color=self.color)
        embed2.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
        embed2.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
        return await ctx.reply(embed=embed2)

    @vc.command(name="unmuteall",
                help="Unmute all members in a voice channel.",
                usage="voice unmuteall")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(administrator=True)
    #@commands.bot_has_permissions(mute_members=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    async def _unmuteall(self, ctx):
        if ctx.author.voice is None:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                "You are not connected to any of the voice channel",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        count = 0
        ch = ctx.author.voice.channel.mention
        for member in ctx.author.voice.channel.members:
            if member.voice.mute == True:
                await member.edit(
                    mute=False,
                    reason=
                    f"Voice unmuteall Command Executed by: {str(ctx.author)}")
                count += 1
        embed2 = discord.Embed(title=f"{TICK} Success",
                               description=f"Unmuted {count} members in {ch}",
                               color=self.color)
        embed2.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
        embed2.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
        return await ctx.reply(embed=embed2)

    @vc.command(name="deafen",
                help="Deafen a user in a voice channel.",
                usage="voice deafen <member>")
    @blacklist_check()
    @ignore_check()
    @commands.has_guild_permissions(deafen_members=True)
    #@commands.bot_has_permissions(deafen_members=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    async def _deafen(self, ctx, *, member: discord.Member):
        if member.voice is None:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                f"{str(member)} is not connected to any of the voice channel",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        if member.voice.deaf == True:
            embed2 = discord.Embed(title=f"{CROSS} Error",

                description=
                f"{str(member)} is already deafened in the voice channel",
                color=self.color)
            embed2.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed2.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed2)
        ch = member.voice.channel.mention
        embed3 = discord.Embed(title=f"{TICK} Success",

            description=f"{str(member)} has been Deafened in {ch}",
            color=self.color)
        embed3.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
        embed3.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
        await member.edit(deafen=True, reason=f"Deafen by {str(ctx.author)}")
        return await ctx.reply(embed=embed3)

    @vc.command(name="undeafen",
                help="Undeafen a User in a voice channel .",
                usage="voice undeafen <member>")
    @blacklist_check()
    @ignore_check()
    @commands.has_guild_permissions(deafen_members=True)
    #@commands.bot_has_permissions(deafen_members=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    async def _undeafen(self, ctx, *, member: discord.Member):
        if member.voice is None:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                f"{str(member)} is not connected to any of the voice channel",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        if member.voice.deaf == False:
            embed2 = discord.Embed(title=f"{CROSS} Error",

                description=
                f"{str(member)} is already undeafened in the voice channel",
                color=self.color)
            embed2.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed2.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed2)
        ch = member.voice.channel.mention
        embed3 = discord.Embed(title=f"{TICK} Success",

            description=f"{str(member)} has been undeafened in {ch}",
            color=self.color)
        embed3.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
        embed3.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
        await member.edit(deafen=False,
                          reason=f"Undeafen by {str(ctx.author)}")
        return await ctx.reply(embed=embed3)

    @vc.command(name="deafenall",
                help="Deafen all Ussr in a voice channel.",
                usage="voice deafenall")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(administrator=True)
    #@commands.bot_has_permissions(deafen_members=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    async def _deafenall(self, ctx):
        if ctx.author.voice is None:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                "You are not connected to any of the voice channel",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        count = 0
        ch = ctx.author.voice.channel.mention
        for member in ctx.author.voice.channel.members:
            if member.voice.deaf == False:
                await member.edit(
                    deafen=True,
                    reason=
                    f"voice deafenall Command Executed by {str(ctx.author)}")
                count += 1
        embed2 = discord.Embed(title=f"{TICK} Success",
                               description=f"Deafened {count} members in {ch}",
                               color=self.color)
        embed2.set_footer(text=f"Requested by: {ctx.author}",
                           icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
        embed2.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
        return await ctx.reply(embed=embed2)

    @vc.command(name="undeafenall",
                help="undeafen all member in a voice channel .",
                usage="voice undeafenall")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(administrator=True)
    #@commands.bot_has_permissions(deafen_members=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    async def _undeafall(self, ctx):
        if ctx.author.voice is None:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                "You are not connected in any of the voice channel",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        count = 0
        ch = ctx.author.voice.channel.mention
        for member in ctx.author.voice.channel.members:
            if member.voice.deaf == True:
                await member.edit(
                    deafen=False,
                    reason=
                    f"Voice undeafenall Command Executed by: {str(ctx.author)}")
                count += 1
        embed2 = discord.Embed(title=f"{TICK} Success",

            description=f"Undeafened {count} members in {ch}",
            color=self.color)
        embed2.set_footer(text=f"Requested by: {ctx.author}",
                           icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
        embed2.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
        return await ctx.reply(embed=embed2)

    @vc.command(name="moveall",
                help="Move all members from the voice channel to the specified voice channel.",
                usage="voice moveall <voice channel>")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(administrator=True)
    #@commands.bot_has_permissions(move_members=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    async def _moveall(self, ctx, *, channel: discord.VoiceChannel):
        if ctx.author.voice is None:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                "You are not connected to any of the voice channel",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        try:
            ch = ctx.author.voice.channel.mention
            nch = channel.mention
            count = 0
            for member in ctx.author.voice.channel.members:
                await member.edit(
                    voice_channel=channel,
                    reason=
                    f"voice moveall Command Executed by: {str(ctx.author)}")
                count += 1
            embed2 = discord.Embed(title=f"{TICK} Success",

                description=f"{count} Members moved from {ch} to {nch}",
                color=self.color)
            embed2.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed2.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            await ctx.reply(embed=embed2)
        except:
            embed3 = discord.Embed(title=f"{CROSS} Error",

                description=f"Invalid Voice channel provided",
                color=self.color)
            embed3.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed3.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            await ctx.reply(embed=embed3)

    

    @vc.command(name="pullall",
                help="Move all members of ALL voice channels to a specified voice channel.",
                usage="voice pullall <channel>")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(administrator=True)
    #@commands.bot_has_permissions(move_members=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    async def _pullall(self, ctx, *, channel: discord.VoiceChannel):
        if ctx.author.voice is None:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                "You are not connected to any of the voice channel",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        count = 0
        for vc in ctx.guild.voice_channels:
            for member in vc.members:
                if member != ctx.author:
                    try:
                        await member.edit(
                            voice_channel=channel,
                            reason=f"Pullall Command Executed by: {str(ctx.author)}")
                        count += 1
                    except:
                        pass
        embed2 = discord.Embed(title=f"{TICK} Success",
                               description=f"Moved {count} members to {channel.mention}",
                               color=self.color)
        embed2.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
        embed2.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
        return await ctx.reply(embed=embed2)


    @vc.command(name="move",
                help="Move a member from one voice channel to another.",
                usage="voice move <member> <channel>")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(administrator=True)
    #@commands.bot_has_permissions(move_members=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    async def _move(self, ctx, member: discord.Member, channel: discord.VoiceChannel):
        if member.voice is None:
            embed = discord.Embed(title=f"{CROSS}Error",

                description=
                f"{str(member)} is not connected to any voice channel.",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        if channel == member.voice.channel:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                f"{str(member)} is already in {channel.mention}.",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        await member.edit(voice_channel=channel,
                          reason=f"Moved by {str(ctx.author)}")
        embed2 = discord.Embed(title=f"{TICK} Success",

            description=f"{str(member)} has been moved to {channel.mention}",
            color=self.color)
        embed2.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
        embed2.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
        return await ctx.reply(embed=embed2)
        

    @vc.command(name="pull",
                help="Pull a member from one voice channel to yours.",
                usage="voice pull <member>")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(administrator=True)
    #@commands.bot_has_permissions(move_members=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    async def _pull(self, ctx, member: discord.Member):
        if ctx.author.voice is None:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                "You are not connected to any voice channel.",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        if member.voice is None:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                f"{str(member)} is not connected to any voice channel.",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        if member.voice.channel == ctx.author.voice.channel:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                f"{str(member)} is already in your voice channel.",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        await member.edit(voice_channel=ctx.author.voice.channel,
                          reason=f"Pulled by {str(ctx.author)}")
        embed2 = discord.Embed(title=f"{TICK} Success",

            description=f"{str(member)} has been pulled to your voice channel.",
            color=self.color)
        embed2.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
        embed2.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
        return await ctx.reply(embed=embed2)

    @vc.command(name="lock",
                help="Locks the voice channel so no one can join.",
                usage="voice lock")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_roles=True)
    @commands.bot_has_permissions(manage_roles=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    async def _lock(self, ctx):
        if ctx.author.voice is None:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                "You are not connected to any voice channel.",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        ch = ctx.author.voice.channel.mention
        await ctx.author.voice.channel.set_permissions(ctx.guild.default_role,
                                                       connect=False,
                                                       reason=f"Locked by {str(ctx.author)}")
        embed2 = discord.Embed(title=f"{TICK} Success",

            description=f"{ch} has been locked.",
            color=self.color)
        embed2.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
        embed2.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
        return await ctx.reply(embed=embed2)

    @vc.command(name="unlock",
                help="Unlocks the voice channel so anyone can join.",
                usage="voice unlock")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_roles=True)
    @commands.bot_has_permissions(manage_roles=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    async def _unlock(self, ctx):
        if ctx.author.voice is None:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                "You are not connected to any voice channel.",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        ch = ctx.author.voice.channel.mention
        await ctx.author.voice.channel.set_permissions(ctx.guild.default_role,
                                                       connect=True,
                                                       reason=f"Unlocked by {str(ctx.author)}")
        embed2 = discord.Embed(title=f"{TICK} Success",

            description=f"{ch} has been unlocked.",
            color=self.color)
        embed2.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
        embed2.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
        return await ctx.reply(embed=embed2)

    @vc.command(name="private",
                help="Makes the voice channel private.",
                usage="voice private")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_roles=True)
    @commands.bot_has_permissions(manage_roles=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    async def _private(self, ctx):
        if ctx.author.voice is None:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                "You are not connected to any voice channel.",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        ch = ctx.author.voice.channel.mention
        await ctx.author.voice.channel.set_permissions(ctx.guild.default_role,
                                                       connect=False,
                                                       view_channel=False,
                                                       reason=f"Made private by {str(ctx.author)}")
        embed2 = discord.Embed(title=f"{TICK} Success",

            description=f"{ch} has been made private.",
            color=self.color)
        embed2.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
        embed2.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
        return await ctx.reply(embed=embed2)

    @vc.command(name="unprivate",
                help="Makes the voice channel public.",
                usage="voice unprivate")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_roles=True)
    @commands.bot_has_permissions(manage_roles=True)
    @commands.cooldown(1, 10, commands.BucketType.user)
    @commands.max_concurrency(1, per=commands.BucketType.default, wait=False)
    async def _unprivate(self, ctx):
        if ctx.author.voice is None:
            embed = discord.Embed(title=f"{CROSS} Error",

                description=
                "You are not connected to any voice channel.",
                color=self.color)
            embed.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
            embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
            return await ctx.reply(embed=embed)
        ch = ctx.author.voice.channel.mention
        await ctx.author.voice.channel.set_permissions(ctx.guild.default_role,
                                                       connect=True,
                                                       view_channel=True,
                                                       reason=f"Made public by {str(ctx.author)}")
        embed2 = discord.Embed(title=f"{TICK} Success",

            description=f"{ch} has been made public.",
            color=self.color)
        embed2.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
        embed2.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
        return await ctx.reply(embed=embed2)

    # ── Channel & Guard System ───────────────────────────────────────────────────
    @vc.command(
        name="status",
        help="Set or clear the voice channel status text.",
        usage="voice status <text|clear>",
    )
    @blacklist_check()
    @ignore_check()
    @commands.guild_only()
    async def vc_status(self, ctx: commands.Context, *, text: str):
        target_vc = self._resolve_vc(ctx)
        if target_vc is None:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Voice Status Error",
                    "You must be connected to a voice channel to change its status.",
                )
            )

        perms = target_vc.permissions_for(ctx.author)
        if not (perms.manage_channels or perms.administrator or ctx.author.id == ctx.guild.owner_id):
            guard = get_guard(self.bot, ctx.guild.id)
            if not (guard and int(guard["channelId"]) == target_vc.id and int(guard["ownerId"]) == ctx.author.id):
                return await ctx.reply(
                    view=_vc_guard_box(
                        f"{CROSS} Permission Denied",
                        "You need **Manage Channels** permission or active guard ownership.",
                    )
                )

        new_status = None if text.strip().lower() == "clear" else text.strip()[:500]
        try:
            await target_vc.edit(status=new_status, reason=f"Voice status updated by {ctx.author}")
        except TypeError:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Unsupported",
                    "Voice channel status is not supported by this discord.py version.",
                )
            )
        except discord.Forbidden:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Missing Permission",
                    f"I don't have permission to edit **{target_vc.name}**'s status.",
                )
            )
        except discord.HTTPException as e:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Update Failed",
                    f"Failed to update status: `{e}`",
                )
            )

        if new_status is None:
            await ctx.reply(
                view=_vc_guard_box(
                    f"{TICK} Voice Status Cleared",
                    f"**Channel:** {target_vc.mention}\n**Status:** *Cleared*",
                )
            )
        else:
            await ctx.reply(
                view=_vc_guard_box(
                    f"{TICK} Voice Status Updated",
                    f"**Channel:** {target_vc.mention}\n**Status:** `{new_status}`",
                )
            )

    @vc.command(
        name="limit",
        help="Set the user limit (0-99) for a voice channel.",
        usage="voice limit <0-99> [#vc]",
    )
    @blacklist_check()
    @ignore_check()
    @commands.guild_only()
    async def vc_limit(self, ctx: commands.Context, limit: int, channel: Optional[discord.VoiceChannel] = None):
        if limit < 0 or limit > 99:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Invalid Limit",
                    "User limit must be between **`0`** (unlimited) and **`99`**.",
                )
            )

        target_vc = self._resolve_vc(ctx, channel)
        if target_vc is None:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} No Voice Channel",
                    f"Join a voice channel or mention one: `{ctx.clean_prefix}vc limit {limit} #vc`",
                )
            )

        perms = target_vc.permissions_for(ctx.author)
        if not (perms.manage_channels or perms.administrator or ctx.author.id == ctx.guild.owner_id):
            guard = get_guard(self.bot, ctx.guild.id)
            if not (guard and int(guard["channelId"]) == target_vc.id and int(guard["ownerId"]) == ctx.author.id):
                return await ctx.reply(
                    view=_vc_guard_box(
                        f"{CROSS} Permission Denied",
                        "You need **Manage Channels** permission to change the user limit.",
                    )
                )

        try:
            await target_vc.edit(user_limit=limit, reason=f"Voice limit updated by {ctx.author}")
        except discord.Forbidden:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Missing Permission",
                    f"I need **Manage Channels** permission for **{target_vc.name}**.",
                )
            )
        except discord.HTTPException as e:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Update Failed",
                    f"Failed to set user limit: `{e}`",
                )
            )

        label = "Unlimited" if limit == 0 else f"{limit} members"
        await ctx.reply(
            view=_vc_guard_box(
                f"{TICK} Voice Limit Updated",
                f"**Channel:** {target_vc.mention}\n**Limit:** `{label}`",
            )
        )

    @vc.command(
        name="region",
        help="Set the RTC region (or auto) for a voice channel.",
        usage="voice region <region|auto> [#vc]",
    )
    @blacklist_check()
    @ignore_check()
    @commands.guild_only()
    async def vc_region(self, ctx: commands.Context, region: str, channel: Optional[discord.VoiceChannel] = None):
        target_vc = self._resolve_vc(ctx, channel)
        if target_vc is None:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} No Voice Channel",
                    f"Join a voice channel or mention one: `{ctx.clean_prefix}vc region {region} #vc`",
                )
            )

        perms = target_vc.permissions_for(ctx.author)
        if not (perms.manage_channels or perms.administrator or ctx.author.id == ctx.guild.owner_id):
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Permission Denied",
                    "You need **Manage Channels** permission to change the RTC region.",
                )
            )

        r_raw = region.strip().lower()
        valid_regions = {
            "auto": None,
            "brazil": "brazil",
            "hongkong": "hongkong",
            "india": "india",
            "japan": "japan",
            "rotterdam": "rotterdam",
            "russia": "russia",
            "singapore": "singapore",
            "southafrica": "southafrica",
            "sydney": "sydney",
            "us-central": "us-central",
            "us-east": "us-east",
            "us-south": "us-south",
            "us-west": "us-west",
        }
        if r_raw not in valid_regions:
            choices = ", ".join(f"`{k}`" for k in valid_regions)
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Invalid Region",
                    f"Valid options:\n{choices}",
                )
            )

        try:
            await target_vc.edit(rtc_region=valid_regions[r_raw], reason=f"Voice region updated by {ctx.author}")
        except discord.Forbidden:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Missing Permission",
                    f"I need **Manage Channels** permission for **{target_vc.name}**.",
                )
            )
        except discord.HTTPException as e:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Update Failed",
                    f"Failed to set region: `{e}`",
                )
            )

        await ctx.reply(
            view=_vc_guard_box(
                f"{TICK} Voice Region Updated",
                f"**Channel:** {target_vc.mention}\n**Region:** `{r_raw}`",
            )
        )

    @vc.command(
        name="guard",
        help="Immediately guard your current (or specified) voice channel for this session.",
        usage="voice guard [#vc]",
    )
    @blacklist_check()
    @ignore_check()
    @commands.guild_only()
    async def vc_guard(self, ctx: commands.Context, channel: Optional[discord.VoiceChannel] = None):
        target_vc = self._resolve_vc(ctx, channel)
        if target_vc is None:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Join a Voice Channel First",
                    f"Join any voice channel and run `{ctx.clean_prefix}vc guard`, or specify one:\n"
                    f"`{ctx.clean_prefix}vc guard #voice-channel`",
                )
            )

        current_members = [m.id for m in target_vc.members if not m.bot]
        if ctx.author.id not in current_members:
            current_members.append(ctx.author.id)

        self._clear_channel_attempts(ctx.guild.id, target_vc.id)

        await set_guard(
            client=self.bot,
            guild_id=ctx.guild.id,
            channel_id=target_vc.id,
            owner_id=ctx.author.id,
            grace_period=60,
            allowed_users=current_members,
            allowed_roles=[],
            reset_access=True,
        )

        locked, granted = await self._apply_guard_permissions(
            target_vc, current_members, ctx.guild.me
        )

        status_updated = await self._set_vc_status_safe(
            target_vc, f"🔒 Guarded • {len(current_members)} allowed"
        )

        member_count = len(current_members)
        p = ctx.clean_prefix
        lock_note = (
            f"🔒 `@everyone` Connect: **OFF** • Granted Connect: **`{granted}`** member{'s' if granted != 1 else ''}"
            if locked
            else "⚠️ *(Missing **Manage Roles / Manage Channels** permission to lock `@everyone` connect!)*"
        )
        status_note = (
            f"🔒 Guarded • {member_count} allowed"
            if status_updated
            else "*(Bot needs Manage Channels / Set Voice Channel Status permission to update VC status)*"
        )

        await ctx.reply(
            view=_vc_guard_box(
                f"{TICK} | {target_vc.name} is now guarded",
                (
                    f"**Channel:** {target_vc.mention} (`{target_vc.id}`)\n"
                    f"**Session Owner:** {ctx.author.mention}\n"
                    f"**Allowed Inside:** `{member_count}` member{'s' if member_count != 1 else ''}\n"
                    f"**Lock Status:** {lock_note}\n"
                    f"**VC Status:** {status_note}"
                ),
                (
                    "**How VC Guard Works:**\n"
                    f"• `@everyone` cannot connect to **{target_vc.name}**.\n"
                    f"• The **{member_count}** member{'s' if member_count != 1 else ''} inside right now have **Connect** permission for this session.\n"
                    "• Anyone unauthorized who still gets in is **disconnected immediately** (Attempt `#N` logged & shown).\n"
                    f"• `{p}vc allow <@user>` — give Connect permission & allow into this session\n"
                    f"• `{p}vc deny <@user>` — remove Connect permission & disconnect immediately\n"
                    f"• `{p}vc guardinfo` — view allowed members & session details\n"
                    f"• `{p}vc unguard` — unlock VC, clear all session permissions & end guard"
                ),
            )
        )

    @vc.command(
        name="unguard",
        aliases=["guardoff", "disableguard"],
        help="End the VC Guard session and clear all access.",
        usage="voice unguard [#vc]",
    )
    @blacklist_check()
    @ignore_check()
    @commands.guild_only()
    async def vc_unguard(self, ctx: commands.Context, channel: Optional[discord.VoiceChannel] = None):
        guard = get_guard(self.bot, ctx.guild.id)
        if not guard:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Not Guarded",
                    "No voice channel is currently guarded in this server.",
                )
            )

        ch_id = int(guard["channelId"])
        if channel is not None and channel.id != ch_id:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Wrong Channel",
                    f"**{channel.name}** is not the currently guarded channel.",
                )
            )

        if not self._can_manage_guard(ctx, guard):
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Permission Denied",
                    "Only the guard session owner or an administrator can end this session.",
                )
            )

        ch = ctx.guild.get_channel(ch_id)
        ch_name = ch.name if ch else f"#{ch_id}"
        ch_mention = ch.mention if ch else f"`#{ch_id}`"
        if isinstance(ch, discord.VoiceChannel):
            await self._clear_guard_permissions(ch, guard)
            await self._set_vc_status_safe(ch, None)

        self._clear_channel_attempts(ctx.guild.id, ch_id)
        await disable_guard(self.bot, ctx.guild.id)

        await ctx.reply(
            view=_vc_guard_box(
                f"{TICK} | {ch_name} is no longer guarded",
                (
                    f"**Channel:** {ch_mention}\n"
                    f"**Ended By:** {ctx.author.mention}\n"
                    "**Session Status:** Ended — `@everyone` Connect unlocked, all session overwrites cleared, and VC status reset."
                ),
            )
        )

    @vc.command(
        name="allow",
        help="Allow a user or role into the guarded voice channel.",
        usage="voice allow <@user|@role> [#vc]",
    )
    @blacklist_check()
    @ignore_check()
    @commands.guild_only()
    async def vc_allow(
        self,
        ctx: commands.Context,
        target: Union[discord.Member, discord.Role],
        channel: Optional[discord.VoiceChannel] = None,
    ):
        guard = get_guard(self.bot, ctx.guild.id)
        if not guard:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Not Guarded",
                    f"No voice channel is currently guarded.\nRun `{ctx.clean_prefix}vc guard` first.",
                )
            )

        ch_id = int(guard["channelId"])
        if channel is not None and channel.id != ch_id:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Wrong Channel",
                    f"**{channel.name}** is not the currently guarded channel.",
                )
            )

        if not self._can_manage_guard(ctx, guard):
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Permission Denied",
                    "Only the guard session owner or an administrator can allow users or roles.",
                )
            )

        if isinstance(target, discord.Role):
            await allow_target(self.bot, ctx.guild.id, role_id=target.id)
            label = f"Role {target.mention}"
        else:
            await allow_target(self.bot, ctx.guild.id, user_id=target.id)
            attempt_counts.pop((ctx.guild.id, ch_id, target.id), None)
            label = f"Member {target.mention}"

        ch = ctx.guild.get_channel(ch_id)
        perm_ok = False
        if isinstance(ch, discord.VoiceChannel):
            try:
                await ch.set_permissions(
                    target,
                    connect=True,
                    reason=f"NYLIA VC Guard: allowed by {ctx.author}",
                )
                perm_ok = True
            except (discord.Forbidden, discord.HTTPException) as e:
                logger.warning(f"[VC Guard] Failed to grant connect permission: {e}")

        total_allowed = len(guard.get("allowed_users", []))
        if isinstance(ch, discord.VoiceChannel):
            await self._set_vc_status_safe(ch, f"🔒 Guarded • {total_allowed} allowed")

        perm_note = "Connect permission **granted** (`connect=True`)." if perm_ok else "*(Could not set Discord overwrite — check bot permissions.)*"
        await ctx.reply(
            view=_vc_guard_box(
                f"{TICK} Access Granted",
                (
                    f"**Allowed:** {label}\n"
                    f"**Channel:** {ch.mention if ch else f'`{ch_id}`'}\n"
                    f"**Permission:** {perm_note}\n"
                    f"**Total Allowed Users:** `{total_allowed}`"
                ),
            )
        )

    @vc.command(
        name="deny",
        aliases=["revoke", "disallow"],
        help="Deny a user or role from the guarded voice channel (disconnects if inside).",
        usage="voice deny <@user|@role> [#vc]",
    )
    @blacklist_check()
    @ignore_check()
    @commands.guild_only()
    async def vc_deny(
        self,
        ctx: commands.Context,
        target: Union[discord.Member, discord.Role],
        channel: Optional[discord.VoiceChannel] = None,
    ):
        guard = get_guard(self.bot, ctx.guild.id)
        if not guard:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Not Guarded",
                    f"No voice channel is currently guarded.\nRun `{ctx.clean_prefix}vc guard` first.",
                )
            )

        ch_id = int(guard["channelId"])
        if channel is not None and channel.id != ch_id:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Wrong Channel",
                    f"**{channel.name}** is not the currently guarded channel.",
                )
            )

        if not self._can_manage_guard(ctx, guard):
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Permission Denied",
                    "Only the guard session owner or an administrator can deny users or roles.",
                )
            )

        disconnected = False
        if isinstance(target, discord.Role):
            await remove_allowed_target(self.bot, ctx.guild.id, role_id=target.id)
            label = f"Role {target.mention}"
        else:
            await remove_allowed_target(self.bot, ctx.guild.id, user_id=target.id)
            label = f"Member {target.mention}"
            if target.voice and target.voice.channel and target.voice.channel.id == ch_id:
                try:
                    await target.move_to(None, reason=f"NYLIA VC Guard: denied by {ctx.author}")
                    disconnected = True
                except discord.HTTPException:
                    pass

        ch = ctx.guild.get_channel(ch_id)
        perm_ok = False
        if isinstance(ch, discord.VoiceChannel):
            try:
                await ch.set_permissions(
                    target,
                    connect=False,
                    reason=f"NYLIA VC Guard: denied by {ctx.author}",
                )
                perm_ok = True
            except (discord.Forbidden, discord.HTTPException) as e:
                logger.warning(f"[VC Guard] Failed to revoke connect permission: {e}")

        total_allowed = len(guard.get("allowed_users", []))
        if isinstance(ch, discord.VoiceChannel):
            await self._set_vc_status_safe(ch, f"🔒 Guarded • {total_allowed} allowed")

        perm_note = "Connect permission **revoked** (`connect=False`)." if perm_ok else "*(Could not set Discord overwrite — check bot permissions.)*"
        extra = "\n**Action:** Disconnected from the voice channel immediately." if disconnected else ""
        await ctx.reply(
            view=_vc_guard_box(
                f"{TICK} Access Revoked",
                (
                    f"**Denied:** {label}\n"
                    f"**Channel:** {ch.mention if ch else f'`{ch_id}`'}\n"
                    f"**Permission:** {perm_note}\n"
                    f"**Total Allowed Users:** `{total_allowed}`{extra}"
                ),
            )
        )

    @vc.command(
        name="guardinfo",
        aliases=["ginfo", "guardstatus"],
        help="View the active VC Guard session info.",
        usage="voice guardinfo [#vc]",
    )
    @blacklist_check()
    @ignore_check()
    @commands.guild_only()
    async def vc_guardinfo(self, ctx: commands.Context, channel: Optional[discord.VoiceChannel] = None):
        guard = get_guard(self.bot, ctx.guild.id)
        if not guard:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} VC Guard Inactive",
                    f"VC Guard is currently **disabled** in this server.\n"
                    f"Join a voice channel and run `{ctx.clean_prefix}vc guard` to activate it.",
                )
            )

        ch_id = int(guard["channelId"])
        if channel is not None and channel.id != ch_id:
            return await ctx.reply(
                view=_vc_guard_box(
                    f"{CROSS} Wrong Channel",
                    f"**{channel.name}** is not the currently guarded channel.",
                )
            )

        ch = ctx.guild.get_channel(ch_id)
        ch_str = ch.mention if ch else f"`{ch_id}`"
        owner = ctx.guild.get_member(int(guard["ownerId"]))
        owner_str = owner.mention if owner else f"<@{guard['ownerId']}>"
        allowed_users = ", ".join(f"<@{uid}>" for uid in guard.get("allowed_users", [])) or "*None*"
        allowed_roles = ", ".join(f"<@&{rid}>" for rid in guard.get("allowed_roles", [])) or "*None*"
        inside_count = len([m for m in ch.members if not m.bot]) if isinstance(ch, discord.VoiceChannel) else 0
        total_blocked = sum(v for (g, c, _), v in attempt_counts.items() if g == ctx.guild.id and c == ch_id)
        p = ctx.clean_prefix

        await ctx.reply(
            view=_vc_guard_box(
                "<:guard:1584642166683074683> VC Guard Session Info",
                (
                    f"**Guarded Channel:** {ch_str} (`{inside_count}` inside)\n"
                    f"**Session Owner:** {owner_str}\n"
                    f"**Grace Period:** `{guard.get('grace_period', 60)}`s\n"
                    f"**Blocked Join Attempts:** `{total_blocked}`"
                ),
                (
                    f"**Allowed Users ({len(guard.get('allowed_users', []))}):**\n{allowed_users}\n\n"
                    f"**Allowed Roles ({len(guard.get('allowed_roles', []))}):**\n{allowed_roles}"
                ),
                f"**Controls:** `{p}vc allow <@user>` • `{p}vc deny <@user>` • `{p}vc unguard`",
            )
        )

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        try:
            guild = member.guild
            if not guild or member.bot:
                return

            guard = get_guard(self.bot, guild.id)
            if not guard:
                return

            guard_channel_id = int(guard["channelId"])
            member_id = str(member.id)
            old_in_guard = (before.channel.id == guard_channel_id) if before.channel else False
            new_in_guard = (after.channel.id == guard_channel_id) if after.channel else False
            is_owner = member_id == str(guard["ownerId"])

            if is_owner:
                if new_in_guard:
                    cancel_owner_grace(self.bot, guild.id, "owner_returned")
                elif old_in_guard and not new_in_guard:
                    await schedule_owner_grace(self.bot, guild.id)
                return

            if not new_in_guard:
                return

            if is_allowed(self.bot, member_id, guard, member):
                return

            channel = guild.get_channel(guard_channel_id)
            if not channel:
                return

            disconnected = False
            fail_reason = ""
            try:
                await member.move_to(None, reason="NYLIA VC Guard: unauthorized join attempt")
                disconnected = True
            except discord.Forbidden as e:
                fail_reason = "Missing **Move Members** permission."
                logger.warning(f"[VC Guard] Forbidden disconnecting {member} from {channel}: {e}")
            except discord.HTTPException as e:
                try:
                    await member.edit(voice_channel=None, reason="NYLIA VC Guard: unauthorized join attempt")
                    disconnected = True
                except Exception as e2:
                    fail_reason = f"Disconnect failed: `{e2}`"
                    logger.warning(f"[VC Guard] Fallback disconnect failed for {member}: {e2}")

            print(
                f"[VC Guard] BLOCKED {member} ({member.id}) in #{channel.name} ({guild.name}) | disconnected={disconnected}"
            )

            attempt_key = (guild.id, guard_channel_id, member.id)
            attempts = attempt_counts.get(attempt_key, 0) + 1
            attempt_counts[attempt_key] = attempts

            # Send the block alert privately to the guard session owner only (via DM)
            owner_id = int(guard["ownerId"])
            owner = guild.get_member(owner_id)
            alert_view = _vc_guard_box(
                "<:guard:1584642166683074683> VC Guard • Unauthorized Join Blocked",
                (
                    f"**Server:** {guild.name}\n"
                    f"**User:** {member.mention} (`{member.id}`)\n"
                    f"**Channel:** {channel.mention}\n"
                    f"**Attempt:** `#{attempts}`\n"
                    f"**Action:** {'Disconnected immediately.' if disconnected else (fail_reason or 'Could not disconnect.')}"
                ),
                f"To allow this member, run **`vc allow {member.mention}`** in **{guild.name}**.",
            )
            if owner is not None:
                try:
                    await owner.send(view=alert_view)
                except (discord.Forbidden, discord.HTTPException):
                    # Owner has DMs disabled — log quietly without spamming public chat
                    logger.warning(f"[VC Guard] Could not DM session owner {owner_id} (DMs closed).")

            await server_logger(
                client=self.bot,
                guild_id=guild.id,
                category="security",
                title="<:guard:1584642166683074683> VC Guard • Unauthorized Join",
                fields=[
                    {"name": "Member", "value": f"{member.mention} • `{member_id}`", "inline": True},
                    {"name": "Channel", "value": f"{channel.mention} • `{channel.id}`", "inline": True},
                    {"name": "Attempt", "value": f"`#{attempts}`", "inline": True},
                    {"name": "Result", "value": "Disconnected" if disconnected else "Failed / Perm missing", "inline": True},
                    {"name": "Owner", "value": f"<@{guard['ownerId']}>", "inline": True},
                ],
                user=member,
            )
        except Exception as error:
            logger.warning(f"[VC Guard] Handler error: {error}")


async def setup(client):
    await client.add_cog(Voice(client))
