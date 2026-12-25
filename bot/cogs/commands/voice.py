# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█░░░█░█░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
# ║   ░▀▀▀░▀▀▀░▀▀░░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
# ║                                                                  ║
# ║            © 2026 NYLIA Devs — All Rights Reserved              ║
# ║                                                                  ║
# ║   discord  ──  https://discord.gg/nylia                      ║
# ║   youtube  ──  https://youtube.com/@NYLIADevs                   ║
# ║   github   ──  https://github.com/RayExo                        ║
# ║                                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

import discord
from utils.emoji import CROSS, TICK
from discord.ext import commands
from discord.utils import get
import os
from utils.Tools import *
from typing import Optional, Union
from discord.ext.commands import Context
from utils import Paginator, DescriptionEmbedPaginator, FieldPagePaginator, TextPaginator
from utils import *
from utils.vcGuard import (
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


class Voice(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        self.color = 0xFF0000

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
        embed2 = discord.Embed(title=f"{TICK}> Success",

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
        embed2 = discord.Embed(title=f"{TICK}> Success",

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
            title=f"{TICK}> Success",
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
        embed3 = discord.Embed(title=f"{TICK}> Success",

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
        embed2 = discord.Embed(title=f"{TICK}> Success",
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
        embed2 = discord.Embed(title=f"{TICK}> Success",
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
        embed3 = discord.Embed(title=f"{TICK}> Success",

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
        embed3 = discord.Embed(title=f"{TICK}> Success",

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
        embed2 = discord.Embed(title=f"{TICK}> Success",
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
        embed2 = discord.Embed(title=f"{TICK}> Success",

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
            embed2 = discord.Embed(title=f"{TICK}> Success",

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
        embed2 = discord.Embed(title=f"{TICK}> Success",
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
        embed2 = discord.Embed(title=f"{TICK}> Success",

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
        embed2 = discord.Embed(title=f"{TICK}> Success",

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
        embed2 = discord.Embed(title=f"{TICK}> Success",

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
        embed2 = discord.Embed(title=f"{TICK}> Success",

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
        embed2 = discord.Embed(title=f"{TICK}> Success",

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
        embed2 = discord.Embed(title=f"{TICK}> Success",

            description=f"{ch} has been made public.",
            color=self.color)
        embed2.set_footer(text=f"Requested by: {ctx.author}",
                               icon_url=ctx.author.avatar.url if ctx.author.avatar else ctx.author.default_avatar.url)
        embed2.set_thumbnail(url="https://cdn.discordapp.com/emojis/1279464563150032991.png")
        return await ctx.reply(embed=embed2)

    # ── VC Guard System ──────────────────────────────────────────────────────────
    @vc.group(name="guard", invoke_without_command=True, help="Manage the VC Guard protection system.")
    @blacklist_check()
    @ignore_check()
    async def vc_guard(self, ctx: commands.Context):
        if ctx.subcommand_passed is None:
            await ctx.send_help(ctx.command)

    @vc_guard.command(name="setup", help="Set up VC Guard for a voice channel.")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_channels=True)
    async def guard_setup(self, ctx: commands.Context, channel: discord.VoiceChannel, owner: Optional[discord.Member] = None, grace_period: int = 60):
        target_owner = owner or ctx.author
        set_guard(
            client=self.bot,
            guild_id=ctx.guild.id,
            channel_id=channel.id,
            owner_id=target_owner.id,
            grace_period=grace_period
        )
        embed = discord.Embed(
            title=f"{TICK} VC Guard Activated",
            description=(
                f"**Channel:** {channel.mention} (`{channel.id}`)\n"
                f"**Channel Owner:** {target_owner.mention} (`{target_owner.id}`)\n"
                f"**Grace Period:** `{grace_period}` seconds\n\n"
                f"Unauthorized members joining this voice channel will be disconnected automatically."
            ),
            color=self.color
        )
        embed.set_footer(text=f"Activated by {ctx.author}", icon_url=ctx.author.display_avatar.url)
        await ctx.reply(embed=embed)

    @vc_guard.command(name="disable", help="Disable VC Guard in this server.")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_channels=True)
    async def guard_disable(self, ctx: commands.Context):
        guard = get_guard(self.bot, ctx.guild.id)
        if not guard:
            return await ctx.reply(f"{CROSS} VC Guard is not active in this server.")
        disable_guard(self.bot, ctx.guild.id)
        embed = discord.Embed(title=f"{TICK} VC Guard Disabled", description="VC Guard has been disabled for this server.", color=self.color)
        await ctx.reply(embed=embed)

    @vc_guard.command(name="status", aliases=["view", "info"], help="View current VC Guard status.")
    @blacklist_check()
    @ignore_check()
    async def guard_status(self, ctx: commands.Context):
        guard = get_guard(self.bot, ctx.guild.id)
        if not guard:
            return await ctx.reply(f"{CROSS} VC Guard is currently **disabled** in this server.")
        ch = ctx.guild.get_channel(int(guard["channelId"]))
        ch_str = ch.mention if ch else f"`{guard['channelId']}`"
        owner = ctx.guild.get_member(int(guard["ownerId"]))
        owner_str = owner.mention if owner else f"<@{guard['ownerId']}>"
        allowed_users = ", ".join(f"<@{uid}>" for uid in guard.get("allowedUsers", [])) or "None"
        allowed_roles = ", ".join(f"<@&{rid}>" for rid in guard.get("allowedRoles", [])) or "None"

        embed = discord.Embed(
            title="<:guard:1584642166683074683> VC Guard Status",
            description=(
                f"**Guarded Channel:** {ch_str}\n"
                f"**Owner:** {owner_str}\n"
                f"**Grace Period:** `{guard.get('ownerGracePeriod', 60)}`s\n\n"
                f"**Allowed Users:** {allowed_users}\n"
                f"**Allowed Roles:** {allowed_roles}"
            ),
            color=self.color
        )
        embed.set_footer(text=f"Guild ID: {ctx.guild.id}")
        await ctx.reply(embed=embed)

    @vc_guard.group(name="allow", invoke_without_command=True, help="Allow members or roles into the guarded VC.")
    @blacklist_check()
    @ignore_check()
    async def guard_allow(self, ctx: commands.Context):
        if ctx.subcommand_passed is None:
            await ctx.send_help(ctx.command)

    @guard_allow.command(name="user", help="Allow a user into the guarded VC.")
    @blacklist_check()
    @ignore_check()
    async def guard_allow_user(self, ctx: commands.Context, member: discord.Member):
        guard = get_guard(self.bot, ctx.guild.id)
        if not guard:
            return await ctx.reply(f"{CROSS} VC Guard is not active in this server.")
        if ctx.author.id != int(guard["ownerId"]) and not ctx.author.guild_permissions.manage_channels:
            return await ctx.reply(f"{CROSS} Only the guarded VC owner or an admin can allow members.")
        allow_target(self.bot, ctx.guild.id, "user", member.id)
        await ctx.reply(f"{TICK} Allowed {member.mention} to join the guarded voice channel.")

    @guard_allow.command(name="role", help="Allow a role into the guarded VC.")
    @blacklist_check()
    @ignore_check()
    async def guard_allow_role(self, ctx: commands.Context, role: discord.Role):
        guard = get_guard(self.bot, ctx.guild.id)
        if not guard:
            return await ctx.reply(f"{CROSS} VC Guard is not active in this server.")
        if ctx.author.id != int(guard["ownerId"]) and not ctx.author.guild_permissions.manage_channels:
            return await ctx.reply(f"{CROSS} Only the guarded VC owner or an admin can allow roles.")
        allow_target(self.bot, ctx.guild.id, "role", role.id)
        await ctx.reply(f"{TICK} Allowed role {role.mention} into the guarded voice channel.")

    @vc_guard.group(name="remove", invoke_without_command=True, help="Remove members or roles from the allowed list.")
    @blacklist_check()
    @ignore_check()
    async def guard_remove(self, ctx: commands.Context):
        if ctx.subcommand_passed is None:
            await ctx.send_help(ctx.command)

    @guard_remove.command(name="user", help="Remove a user from the allowed list.")
    @blacklist_check()
    @ignore_check()
    async def guard_remove_user(self, ctx: commands.Context, member: discord.Member):
        guard = get_guard(self.bot, ctx.guild.id)
        if not guard:
            return await ctx.reply(f"{CROSS} VC Guard is not active in this server.")
        if ctx.author.id != int(guard["ownerId"]) and not ctx.author.guild_permissions.manage_channels:
            return await ctx.reply(f"{CROSS} Only the guarded VC owner or an admin can manage the allowed list.")
        remove_allowed_target(self.bot, ctx.guild.id, "user", member.id)
        await ctx.reply(f"{TICK} Removed {member.mention} from the allowed list.")

    @guard_remove.command(name="role", help="Remove a role from the allowed list.")
    @blacklist_check()
    @ignore_check()
    async def guard_remove_role(self, ctx: commands.Context, role: discord.Role):
        guard = get_guard(self.bot, ctx.guild.id)
        if not guard:
            return await ctx.reply(f"{CROSS} VC Guard is not active in this server.")
        if ctx.author.id != int(guard["ownerId"]) and not ctx.author.guild_permissions.manage_channels:
            return await ctx.reply(f"{CROSS} Only the guarded VC owner or an admin can manage the allowed list.")
        remove_allowed_target(self.bot, ctx.guild.id, "role", role.id)
        await ctx.reply(f"{TICK} Removed role {role.mention} from the allowed list.")

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        try:
            guild = member.guild
            if not guild or member.bot:
                return

            guard = get_guard(self.bot, guild.id)
            if not guard:
                return

            guard_channel_id = str(guard["channelId"])
            member_id = str(member.id)
            old_in_guard = str(before.channel.id) == guard_channel_id if before.channel else False
            new_in_guard = str(after.channel.id) == guard_channel_id if after.channel else False
            is_owner = member_id == str(guard["ownerId"])

            if is_owner:
                if new_in_guard:
                    cancel_owner_grace(self.bot, guild.id, "owner_returned")
                elif old_in_guard and not new_in_guard:
                    await schedule_owner_grace(self.bot, guild.id)
                return

            if not new_in_guard or is_allowed(self.bot, member_id, guard, member):
                return

            channel = guild.get_channel(int(guard_channel_id))
            if not channel:
                return

            me = guild.me
            perms = channel.permissions_for(me)
            disconnected = False

            if perms.move_members:
                try:
                    await member.move_to(None, reason="NYLIA VC Guard: unauthorized member")
                    disconnected = True
                except Exception as e:
                    logger.warning(f"[VC Guard] Disconnect failed: {e}")
                    disconnected = False

            import time
            key = f"{guild.id}:{member_id}"
            now = time.time()
            if now - notice_cooldown.get(key, 0) < 5:
                return
            notice_cooldown[key] = now

            await server_logger(
                client=self.bot,
                guild_id=guild.id,
                log_type="security",
                title="<:guard:1584642166683074683> VC Guard • Unauthorized Join",
                fields=[
                    {"name": "Member", "value": f"{member.mention} • `{member_id}`", "inline": True},
                    {"name": "Channel", "value": f"{channel.mention} • `{channel.id}`", "inline": True},
                    {"name": "Result", "value": "Disconnected" if disconnected else "Failed / Perm missing", "inline": True},
                    {"name": "Owner", "value": f"<@{guard['ownerId']}>", "inline": True},
                ],
                user=member
            )

            if perms.send_messages:
                try:
                    await channel.send(
                        f"{CROSS} **VC Guard:** {member.mention} tried to join **{channel.name}**, but they are not allowed.\n"
                        f"**Status:** <:guard:1584642166683074683> Guarded • **Owner:** <@{guard['ownerId']}>\n"
                        f"**Result:** {'Disconnected immediately.' if disconnected else 'Could not disconnect; check Move Members permission.'}"
                    )
                except Exception:
                    pass
        except Exception as error:
            logger.warning(f"[VC Guard] Handler error: {error}")


async def setup(client):
    await client.add_cog(Voice(client))
