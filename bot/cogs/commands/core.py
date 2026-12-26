# Core bot-level commands (formerly registered directly on the Bot in
# CodeX.py, which left them with cog=None -> "No Category" in help).
# Grouped into named cogs so prefix help, category help and the custom
# help dashboard all classify them correctly. Behavior is unchanged.

from __future__ import annotations

import asyncio
import random
import time
from pathlib import Path
from typing import Optional

import aiohttp
import discord
from discord import Spotify
from discord.ext import commands

from core import Context
from utils.emoji import SUCCESS, ERROR

BOT_DIR = Path(__file__).resolve().parents[2]


class Utility(commands.Cog, name="Utility"):
    """General utility, owner and fun commands."""

    def __init__(self, bot):
        self.bot = bot

    @commands.command(name='spotify')
    async def spotify(self, ctx: Context, user: Optional[discord.Member] = None):
        """Shows what a user is listening to on Spotify."""
        target = user or ctx.author
        spotify_activity = next((activity for activity in target.activities if isinstance(activity, Spotify)), None)

        if not spotify_activity:
            return await ctx.send(f"{target.name} is not listening to Spotify.")

        embed = discord.Embed(
            title=f"{target.name}'s Spotify",
            description=f"**Listening to:** {spotify_activity.title}",
            color=0x1DB954  # Spotify Green
        )
        embed.set_thumbnail(url=spotify_activity.album_cover_url)
        embed.add_field(name="Artist", value=spotify_activity.artist)
        embed.add_field(name="Album", value=spotify_activity.album)
        if spotify_activity.created_at is not None:
            embed.set_footer(text=f"Song started at {spotify_activity.created_at.strftime('%H:%M')}")
        await ctx.send(embed=embed)

    @commands.hybrid_command(name='info', help="Shows information about the bot.")
    async def info(self, ctx: Context):
        """Bot info (works as prefix `>info` and slash `/info`)."""
        from utils.config import SUPPORT_SERVER, get_invite_url
        bot = self.bot
        guilds = len(bot.guilds)
        users = sum(g.member_count or 0 for g in bot.guilds)
        latency_ms = round(bot.latency * 1000) if bot.latency == bot.latency else 0
        embed = discord.Embed(
            title=f"{bot.user.name if bot.user else 'Nylia'} — Bot Info",
            color=0x5865F2,
            description=(
                f"**Application ID:** `{bot.user.id if bot.user else 'unknown'}`\n"
                f"**Servers:** `{guilds}` • **Users:** `{users}`\n"
                f"**Latency:** `{latency_ms}ms` • **Prefix:** `{ctx.clean_prefix or '>'}`\n"
                f"[Support Server]({SUPPORT_SERVER}) • [Invite Me]({get_invite_url(bot.user.id if bot.user else 0)})"
            ),
        )
        await ctx.send(embed=embed)

    # No 'sync' alias: Owner cog owns the primary `sync` command.
    @commands.command(name='syncslash')
    @commands.is_owner()
    async def syncslash(self, ctx: Context, mode: str = "global"):
        """Force sync slash commands globally, to this guild, to all guilds, or check status (owner only)."""
        client = self.bot
        mode = mode.strip().lower()
        tree_cmds = list(client.tree.get_commands())
        walked = list(client.tree.walk_commands())
        if mode == "status":
            lines = [
                f"Local tree: **{len(tree_cmds)}** top-level, **{len(walked)}** incl. subcommands (Discord limit: `100` top-level)."
            ]
            try:
                remote_global = await client.tree.fetch_commands()
                lines.append(f"Remote global: **{len(remote_global)}** commands.")
            except discord.HTTPException as e:
                lines.append(f"Remote global fetch failed: HTTP {e.status} code={e.code} ({e})")
            if ctx.guild is not None:
                try:
                    remote_guild = await client.tree.fetch_commands(guild=ctx.guild)
                    lines.append(f"Remote guild (**{ctx.guild.name}**): **{len(remote_guild)}** commands.")
                except discord.HTTPException as e:
                    lines.append(f"Remote guild fetch failed: HTTP {e.status} code={e.code} ({e})")
            return await ctx.send("\n".join(lines))
        try:
            if mode == "guild" and ctx.guild is not None:
                client.tree.copy_global_to(guild=ctx.guild)
                synced = await client.tree.sync(guild=ctx.guild)
                verified = await client.tree.fetch_commands(guild=ctx.guild)
                await ctx.send(f"{SUCCESS} Synced **{len(synced)}** slash commands to **{ctx.guild.name}** (verified remote: **{len(verified)}**).")
            elif mode in ("allguilds", "guilds"):
                results = []
                for guild in list(client.guilds):
                    try:
                        client.tree.copy_global_to(guild=guild)
                        synced = await client.tree.sync(guild=guild)
                        verified = await client.tree.fetch_commands(guild=guild)
                        results.append(f"{guild.name}: synced {len(synced)}, verified {len(verified)}")
                    except discord.HTTPException as e:
                        results.append(f"{guild.name}: FAILED HTTP {e.status} code={e.code} retry_after={e.retry_after}")
                await ctx.send(f"{SUCCESS} Guild sync results:\n" + "\n".join(results))
            else:
                import hashlib
                import json
                synced = await client.tree.sync()
                verified_global = await client.tree.fetch_commands()
                payload = sorted(
                    (c.name, json.dumps(c.to_dict(client.tree), sort_keys=True))
                    for c in tree_cmds
                )
                bot_id = client.user.id if client.user else 0
                current_hash = hashlib.sha256(
                    f"{bot_id}:{json.dumps(payload)}".encode("utf-8")
                ).hexdigest()
                hash_file = BOT_DIR / "db" / "slash_sync_hash.txt"
                hash_file.parent.mkdir(parents=True, exist_ok=True)
                hash_file.write_text(current_hash, encoding="utf-8")
                await ctx.send(f"{SUCCESS} Globally synced **{len(synced)}** slash commands (verified remote: **{len(verified_global)}**).")
        except discord.HTTPException as e:
            if e.status == 429:
                await ctx.send(f"{ERROR} Discord rate-limited slash sync (429 code={e.code} retry_after={e.retry_after}s). Do not retry until it expires; guild sync uses separate buckets: `{ctx.clean_prefix}syncslash guilds`.")
            else:
                await ctx.send(f"{ERROR} Slash sync failed: HTTP {e.status} code={e.code} `{e}`")

    @commands.command(name='makeinvite', aliases=['createinvite', 'makeinv'])
    @commands.is_owner()
    async def make_invite(self, ctx: Context, guild_id: Optional[int] = None):
        """Creates an invite for a specified server (owner only)."""
        client = self.bot
        if guild_id is None:
            return await ctx.send("Please provide a Guild ID.")

        guild = client.get_guild(guild_id)
        if not guild:
            return await ctx.send("Invalid Guild ID. I am not in that server.")

        if guild.system_channel and guild.system_channel.permissions_for(guild.me).create_instant_invite:
            try:
                invite = await guild.system_channel.create_invite(max_age=0, max_uses=0, unique=True, reason="Owner requested invite.")
                return await ctx.send(f"Invite for **{guild.name}**:\n{invite.url}")
            except Exception:
                pass

        for channel in guild.text_channels:
            if channel.permissions_for(guild.me).create_instant_invite:
                try:
                    invite = await channel.create_invite(max_age=0, max_uses=0, unique=True, reason="Owner requested invite.")
                    return await ctx.send(f"Invite for **{guild.name}** (from #{channel.name}):\n{invite.url}")
                except Exception:
                    continue

        await ctx.send(f"I don't have 'Create Instant Invite' permission in any channel in **{guild.name}**.")

    @commands.command()
    async def reaction(self, ctx: Context):
        """See how fast you can react to the correct emoji."""
        emojis = ["🍪", "🎉", "🧋", "🍒", "🍑", "💸", "🌙", "💕"]
        correct_emoji = random.choice(emojis)
        random.shuffle(emojis)

        embed = discord.Embed(
            title="Reaction Test",
            description="I will show an emoji in a few seconds. Get ready to click it!",
            color=0xFF0000
        )
        message = await ctx.send(embed=embed)

        for emoji in emojis:
            await message.add_reaction(emoji)

        await asyncio.sleep(random.uniform(2.0, 7.0))

        embed.description = f"**GET THE {correct_emoji} EMOJI!**"
        await message.edit(embed=embed)
        start_time = time.time()

        def check(reaction, user):
            return (
                reaction.message.id == message.id
                and str(reaction.emoji) == correct_emoji
                and user == ctx.author
            )

        try:
            reaction, user = await self.bot.wait_for("reaction_add", timeout=15.0, check=check)
            end_time = time.time()
            reaction_time = end_time - start_time

            embed.description = f"{user.mention} got the {correct_emoji} in **{reaction_time:.2f} seconds**!"
            await message.edit(embed=embed)
        except asyncio.TimeoutError:
            embed.description = "Timeout! You were too slow."
            await message.edit(embed=embed)


class Webhooks(commands.Cog, name="Webhooks"):
    """Webhook management commands."""

    def __init__(self, bot):
        self.bot = bot

    @commands.command(name='create_hook', aliases=['makehook'])
    @commands.has_permissions(administrator=True)
    async def create_hook(self, ctx: Context, *, name: Optional[str] = None):
        """Creates a webhook in the current channel."""
        if name is None:
            return await ctx.send("Please provide a name for the webhook.")

        try:
            webhook = await ctx.channel.create_webhook(name=name, reason=f"Created by {ctx.author}")
        except discord.Forbidden:
            return await ctx.send("I don't have permission to create webhooks here.")
        except discord.HTTPException as e:
            return await ctx.send(f"{ERROR} Failed to create webhook: `{e}`")

        embed = discord.Embed(
            title=f"{SUCCESS} Webhook Created",
            description=f"A webhook named **{webhook.name}** was created.",
            color=0xFF0000
        )
        try:
            await ctx.author.send(
                f"Webhook URL for **{webhook.name}** in **{ctx.channel.name}**:\n||{webhook.url}||",
                embed=embed,
            )
            await ctx.send("Webhook created. I've sent the URL to your DMs.")
        except (discord.Forbidden, discord.HTTPException):
            await ctx.send(f"Webhook created: **{webhook.name}**\n||{webhook.url}||\n(I could not DM you the URL.)")

    @commands.command(name='delete_hook', aliases=['delhook'])
    @commands.has_permissions(administrator=True)
    async def delete_hook(self, ctx: Context, webhook_url: Optional[str] = None):
        """Deletes a webhook using its URL."""
        if webhook_url is None:
            return await ctx.send("Please provide the webhook URL to delete.")

        try:
            async with aiohttp.ClientSession() as session:
                webhook = discord.Webhook.from_url(webhook_url, session=session)
                await webhook.delete(reason=f"Deleted by {ctx.author}")
            await ctx.send(f"{SUCCESS} Webhook deleted successfully.")
        except (discord.NotFound, ValueError):
            await ctx.send(f"{ERROR} Webhook not found or URL is invalid.")

    @commands.command(name='list_hooks', aliases=['hooks'])
    @commands.has_permissions(administrator=True)
    async def list_hooks(self, ctx: Context):
        """Lists all webhooks in the current channel."""
        try:
            webhooks = await ctx.channel.webhooks()
        except discord.Forbidden:
            return await ctx.send("I don't have permission to view webhooks in this channel.")
        if not webhooks:
            return await ctx.send("No webhooks found in this channel.")

        embed = discord.Embed(title=f"Webhooks in #{ctx.channel.name}", color=0xFF0000)
        description = "\n".join([f"**Name:** {wh.name} | **ID:** `{wh.id}`" for wh in webhooks])
        embed.description = description
        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(Utility(bot))
    await bot.add_cog(Webhooks(bot))
