# ╔══════════════════════════════════════════════════════════════════╗
# ║                  NYLIA Nickname Management Cog                   ║
# ╚══════════════════════════════════════════════════════════════════╝

from __future__ import annotations
import asyncio
import discord
from discord.ext import commands
from discord import app_commands
from discord.ui import View, Button, Select
import aiosqlite
import json
import re
import os
from typing import Optional, Union, List
from pathlib import Path

from utils.Tools import blacklist_check, ignore_check
from utils.cv2 import CV2, CV2Embed
from utils.emoji import TICK, CROSS, ZWARNING

DB_DIR = Path(__file__).resolve().parents[2] / "db"
DB_DIR.mkdir(parents=True, exist_ok=True)
NICK_DB = str(DB_DIR / "nicknames.db")

async def init_nickname_db():
    async with aiosqlite.connect(NICK_DB) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS nickname_locks (
                guild_id INTEGER,
                user_id INTEGER,
                locked_nick TEXT,
                locked_by INTEGER,
                created_at INTEGER,
                PRIMARY KEY (guild_id, user_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS nickname_channels (
                guild_id INTEGER PRIMARY KEY,
                channel_id INTEGER,
                log_channel_id INTEGER,
                auto_accept INTEGER DEFAULT 0
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS nickname_restrictions (
                guild_id INTEGER,
                restriction_type TEXT,
                value TEXT,
                PRIMARY KEY (guild_id, restriction_type, value)
            )
        """)
        await db.commit()


class NicknameConfigView(View):
    def __init__(self, cog, guild_id: int, channel_id: Optional[int], auto_accept: bool):
        super().__init__(timeout=180)
        self.cog = cog
        self.guild_id = guild_id
        self.channel_id = channel_id
        self.auto_accept = auto_accept

        self.update_buttons()

    def update_buttons(self):
        self.clear_items()
        
        status_label = "Auto-Accept: ON" if self.auto_accept else "Auto-Accept: OFF"
        status_style = discord.ButtonStyle.green if self.auto_accept else discord.ButtonStyle.secondary
        btn_toggle = Button(label=status_label, style=status_style, custom_id="toggle_auto")
        btn_toggle.callback = self.toggle_auto_accept
        self.add_item(btn_toggle)

        btn_disable = Button(label="Disable Request Channel", style=discord.ButtonStyle.danger, custom_id="disable_ch")
        btn_disable.callback = self.disable_channel
        self.add_item(btn_disable)

    async def toggle_auto_accept(self, interaction: discord.Interaction):
        if not interaction.user.guild_permissions.manage_guild:
            return await interaction.response.send_message("You lack Manage Server permissions.", ephemeral=True)
        self.auto_accept = not self.auto_accept
        async with aiosqlite.connect(NICK_DB) as db:
            await db.execute("""
                UPDATE nickname_channels SET auto_accept = ? WHERE guild_id = ?
            """, (1 if self.auto_accept else 0, self.guild_id))
            await db.commit()
        self.update_buttons()
        embed = self.get_embed(interaction.guild)
        await interaction.response.edit_message(embed=embed, view=self)

    async def disable_channel(self, interaction: discord.Interaction):
        if not interaction.user.guild_permissions.manage_guild:
            return await interaction.response.send_message("You lack Manage Server permissions.", ephemeral=True)
        async with aiosqlite.connect(NICK_DB) as db:
            await db.execute("DELETE FROM nickname_channels WHERE guild_id = ?", (self.guild_id,))
            await db.commit()
        self.channel_id = None
        self.auto_accept = False
        self.update_buttons()
        embed = self.get_embed(interaction.guild)
        await interaction.response.edit_message(embed=embed, view=self)

    def get_embed(self, guild: discord.Guild) -> discord.Embed:
        ch = guild.get_channel(self.channel_id) if self.channel_id else None
        embed = discord.Embed(
            title="<:tag:1584642302595305784> Nickname Channel Configuration",
            description="Manage interactive nickname requests and approval settings.",
            color=0xFF0000
        )
        embed.add_field(name="Request Channel", value=ch.mention if ch else "`None (Disabled)`", inline=True)
        embed.add_field(name="Auto-Accept Requests", value="`Enabled`" if self.auto_accept else "`Disabled`", inline=True)
        embed.set_footer(text="Nickname Request System", icon_url=guild.icon.url if guild.icon else None)
        return embed


class Nickname(commands.Cog):
    """Manage nicknames, requests, rules, and locks."""

    def __init__(self, bot):
        self.bot = bot
        self.color = 0xFF0000
        asyncio.get_running_loop().create_task(init_nickname_db())

    # ── Top-level Nick Group ──────────────────────────────────────────────────

    @commands.hybrid_group(
        name="nick",
        aliases=["n", "nickname"],
        help="Manage nicknames, requests, rules, and locks.",
        invoke_without_command=True
    )
    @blacklist_check()
    @ignore_check()
    async def nick_group(self, ctx: commands.Context):
        if ctx.invoked_subcommand is None:
            await ctx.send_help(ctx.command)

    # ── Subcommand: set ───────────────────────────────────────────────────────

    @nick_group.command(name="set", help="Set a user's nickname.")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_nicknames=True)
    @commands.bot_has_permissions(manage_nicknames=True)
    @app_commands.describe(member="The member whose nickname to set", name="The new nickname")
    async def nick_set(self, ctx: commands.Context, member: discord.Member, *, name: str):
        if member == ctx.guild.owner:
            return await ctx.reply("<:cross:1584642130377310228> | Cannot change the nickname of the server owner.")
        if member.top_role >= ctx.guild.me.top_role:
            return await ctx.reply("<:cross:1584642130377310228> | I cannot change the nickname of a member with an equal or higher role than mine.")
        if ctx.author != ctx.guild.owner and ctx.author.top_role <= member.top_role:
            return await ctx.reply("<:cross:1584642130377310228> | You cannot change the nickname of a member with an equal or higher role than yours.")

        # Check restrictions
        valid, reason = await self.check_restrictions(ctx.guild.id, name)
        if not valid:
            return await ctx.reply(f"<:cross:1584642130377310228> | {reason}")

        try:
            await member.edit(nick=name, reason=f"Nickname set by {ctx.author} ({ctx.author.id})")
            await ctx.reply(f"<:tick:1584642316575047690> | Successfully changed {member.mention}'s nickname to **{name}**.")
        except discord.Forbidden:
            await ctx.reply("<:cross:1584642130377310228> | I don't have permission to modify this member's nickname.")
        except Exception as e:
            await ctx.reply(f"<:cross:1584642130377310228> | Failed to change nickname: {e}")

    # ── Subcommand: clear ─────────────────────────────────────────────────────

    @nick_group.command(name="clear", aliases=["reset"], help="Clear a user's nickname.")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_nicknames=True)
    @commands.bot_has_permissions(manage_nicknames=True)
    @app_commands.describe(member="The member whose nickname to clear")
    async def nick_clear(self, ctx: commands.Context, member: discord.Member):
        if member == ctx.guild.owner:
            return await ctx.reply("<:cross:1584642130377310228> | Cannot clear the nickname of the server owner.")
        if member.top_role >= ctx.guild.me.top_role:
            return await ctx.reply("<:cross:1584642130377310228> | Member has an equal or higher role than mine.")
        if ctx.author != ctx.guild.owner and ctx.author.top_role <= member.top_role:
            return await ctx.reply("<:cross:1584642130377310228> | Member has an equal or higher role than yours.")

        try:
            await member.edit(nick=None, reason=f"Nickname cleared by {ctx.author} ({ctx.author.id})")
            await ctx.reply(f"<:tick:1584642316575047690> | Successfully cleared {member.mention}'s nickname.")
        except discord.Forbidden:
            await ctx.reply("<:cross:1584642130377310228> | I don't have permission to modify this member's nickname.")
        except Exception as e:
            await ctx.reply(f"<:cross:1584642130377310228> | Failed to clear nickname: {e}")

    # ── Subcommand: lock ──────────────────────────────────────────────────────

    @nick_group.command(name="lock", aliases=["freeze"], help="Lock a user's nickname to prevent changes.")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_nicknames=True)
    @commands.bot_has_permissions(manage_nicknames=True)
    @app_commands.describe(member="The member to lock", name="Optional nickname to set and lock")
    async def nick_lock(self, ctx: commands.Context, member: discord.Member, *, name: Optional[str] = None):
        if member == ctx.guild.owner:
            return await ctx.reply("<:cross:1584642130377310228> | Cannot lock the nickname of the server owner.")
        if member.top_role >= ctx.guild.me.top_role:
            return await ctx.reply("<:cross:1584642130377310228> | Member has an equal or higher role than mine.")

        target_nick = name if name is not None else (member.nick or member.name)

        if name is not None:
            valid, reason = await self.check_restrictions(ctx.guild.id, target_nick)
            if not valid:
                return await ctx.reply(f"<:cross:1584642130377310228> | {reason}")
            try:
                await member.edit(nick=target_nick, reason=f"Nickname locked by {ctx.author}")
            except Exception as e:
                return await ctx.reply(f"<:cross:1584642130377310228> | Could not apply nickname: {e}")

        async with aiosqlite.connect(NICK_DB) as db:
            await db.execute("""
                INSERT OR REPLACE INTO nickname_locks (guild_id, user_id, locked_nick, locked_by, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (ctx.guild.id, member.id, target_nick, ctx.author.id, int(discord.utils.utcnow().timestamp())))
            await db.commit()

        await ctx.reply(f"<:lock:1584642207174885447> | Successfully locked {member.mention}'s nickname to **{target_nick}**.")

    # ── Subcommand: unlock ────────────────────────────────────────────────────

    @nick_group.command(name="unlock", aliases=["unfreeze"], help="Unlock a user's nickname.")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_nicknames=True)
    @app_commands.describe(member="The member to unlock")
    async def nick_unlock(self, ctx: commands.Context, member: discord.Member):
        async with aiosqlite.connect(NICK_DB) as db:
            async with db.execute("SELECT 1 FROM nickname_locks WHERE guild_id = ? AND user_id = ?", (ctx.guild.id, member.id)) as cursor:
                if not await cursor.fetchone():
                    return await ctx.reply(f"<:cross:1584642130377310228> | {member.mention}'s nickname is not locked.")
            await db.execute("DELETE FROM nickname_locks WHERE guild_id = ? AND user_id = ?", (ctx.guild.id, member.id))
            await db.commit()

        await ctx.reply(f"<:unlock:1584642337416413198> | Successfully unlocked {member.mention}'s nickname.")

    # ── Subcommand: view ──────────────────────────────────────────────────────

    @nick_group.command(name="view", help="Show a user's current nickname and lock status.")
    @blacklist_check()
    @ignore_check()
    @app_commands.describe(member="The member to inspect")
    async def nick_view(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        
        locked_nick = None
        locked_by = None
        created_at = None

        async with aiosqlite.connect(NICK_DB) as db:
            async with db.execute("SELECT locked_nick, locked_by, created_at FROM nickname_locks WHERE guild_id = ? AND user_id = ?", (ctx.guild.id, target.id)) as cursor:
                row = await cursor.fetchone()
                if row:
                    locked_nick, locked_by, created_at = row

        embed = discord.Embed(
            title=f"<:tag:1584642302595305784> Nickname Info • {target.display_name}",
            color=self.color,
            timestamp=discord.utils.utcnow()
        )
        embed.set_thumbnail(url=target.display_avatar.url)
        embed.add_field(name="Username", value=f"`{target.name}`", inline=True)
        embed.add_field(name="Current Nickname", value=f"`{target.nick}`" if target.nick else "*None*", inline=True)
        embed.add_field(name="Lock Status", value="<:lock:1584642207174885447> **Locked**" if locked_nick else "<:unlock:1584642337416413198> **Unlocked**", inline=True)

        if locked_nick:
            embed.add_field(name="Enforced Nickname", value=f"`{locked_nick}`", inline=True)
            embed.add_field(name="Locked By", value=f"<@{locked_by}>", inline=True)
            embed.add_field(name="Locked Since", value=f"<t:{created_at}:R>" if created_at else "Unknown", inline=True)

        await ctx.reply(embed=embed)

    # ── Channel Subcommands ───────────────────────────────────────────────────

    @nick_group.group(name="channel", invoke_without_command=True, help="Manage nickname request channel.")
    @blacklist_check()
    @ignore_check()
    async def nick_channel(self, ctx: commands.Context):
        if ctx.invoked_subcommand is None:
            await ctx.send_help(ctx.command)

    @nick_channel.command(name="set", help="Set the nickname request channel.")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_guild=True)
    async def channel_set(self, ctx: commands.Context, channel: discord.TextChannel):
        async with aiosqlite.connect(NICK_DB) as db:
            await db.execute("""
                INSERT OR REPLACE INTO nickname_channels (guild_id, channel_id, auto_accept)
                VALUES (?, ?, COALESCE((SELECT auto_accept FROM nickname_channels WHERE guild_id = ?), 0))
            """, (ctx.guild.id, channel.id, ctx.guild.id))
            await db.commit()

        await ctx.reply(f"<:tick:1584642316575047690> | Nickname request channel set to {channel.mention}.")

    @nick_channel.command(name="disable", help="Disable the nickname request channel.")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_guild=True)
    async def channel_disable(self, ctx: commands.Context):
        async with aiosqlite.connect(NICK_DB) as db:
            await db.execute("DELETE FROM nickname_channels WHERE guild_id = ?", (ctx.guild.id,))
            await db.commit()

        await ctx.reply("<:tick:1584642316575047690> | Nickname request channel has been disabled.")

    @nick_channel.command(name="config", help="Open the interactive nickname channel dashboard.")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_guild=True)
    async def channel_config(self, ctx: commands.Context):
        channel_id = None
        auto_accept = False
        async with aiosqlite.connect(NICK_DB) as db:
            async with db.execute("SELECT channel_id, auto_accept FROM nickname_channels WHERE guild_id = ?", (ctx.guild.id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    channel_id, auto_accept_int = row
                    auto_accept = bool(auto_accept_int)

        view = NicknameConfigView(self, ctx.guild.id, channel_id, auto_accept)
        embed = view.get_embed(ctx.guild)
        await ctx.reply(embed=embed, view=view)

    # ── Restriction Subcommands ───────────────────────────────────────────────

    @nick_group.group(name="restriction", invoke_without_command=True, help="Manage nickname restrictions.")
    @blacklist_check()
    @ignore_check()
    async def nick_restriction(self, ctx: commands.Context):
        if ctx.invoked_subcommand is None:
            await ctx.send_help(ctx.command)

    @nick_restriction.command(name="add", help="Add a forbidden word/pattern.")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_guild=True)
    async def restriction_add(self, ctx: commands.Context, *, pattern: str):
        pattern = pattern.strip()
        async with aiosqlite.connect(NICK_DB) as db:
            await db.execute("""
                INSERT OR REPLACE INTO nickname_restrictions (guild_id, restriction_type, value)
                VALUES (?, 'banned_word', ?)
            """, (ctx.guild.id, pattern.lower()))
            await db.commit()

        await ctx.reply(f"<:tick:1584642316575047690> | Added `{pattern}` to restricted nickname words.")

    @nick_restriction.command(name="remove", help="Remove a nickname restriction.")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_guild=True)
    async def restriction_remove(self, ctx: commands.Context, *, pattern: str):
        pattern = pattern.strip().lower()
        async with aiosqlite.connect(NICK_DB) as db:
            await db.execute("""
                DELETE FROM nickname_restrictions WHERE guild_id = ? AND restriction_type = 'banned_word' AND value = ?
            """, (ctx.guild.id, pattern))
            await db.commit()

        await ctx.reply(f"<:tick:1584642316575047690> | Removed `{pattern}` from nickname restrictions.")

    @nick_restriction.command(name="length", help="Set the min and max nickname length.")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_guild=True)
    async def restriction_length(self, ctx: commands.Context, min_len: int, max_len: int):
        if min_len < 1 or max_len > 32 or min_len > max_len:
            return await ctx.reply("<:cross:1584642130377310228> | Invalid lengths: min must be >= 1 and max <= 32.")

        async with aiosqlite.connect(NICK_DB) as db:
            await db.execute("DELETE FROM nickname_restrictions WHERE guild_id = ? AND restriction_type IN ('min_len', 'max_len')", (ctx.guild.id,))
            await db.execute("INSERT INTO nickname_restrictions (guild_id, restriction_type, value) VALUES (?, 'min_len', ?)", (ctx.guild.id, str(min_len)))
            await db.execute("INSERT INTO nickname_restrictions (guild_id, restriction_type, value) VALUES (?, 'max_len', ?)", (ctx.guild.id, str(max_len)))
            await db.commit()

        await ctx.reply(f"<:tick:1584642316575047690> | Nickname length restricted to between `{min_len}` and `{max_len}` characters.")

    @nick_restriction.command(name="view", help="View current nickname restrictions.")
    @blacklist_check()
    @ignore_check()
    async def restriction_view(self, ctx: commands.Context):
        banned_words = []
        min_len = 1
        max_len = 32

        async with aiosqlite.connect(NICK_DB) as db:
            async with db.execute("SELECT restriction_type, value FROM nickname_restrictions WHERE guild_id = ?", (ctx.guild.id,)) as cursor:
                rows = await cursor.fetchall()
                for r_type, val in rows:
                    if r_type == 'banned_word':
                        banned_words.append(val)
                    elif r_type == 'min_len':
                        min_len = int(val)
                    elif r_type == 'max_len':
                        max_len = int(val)

        embed = discord.Embed(
            title="<:guard:1584642166683074683> Nickname Restrictions",
            color=self.color
        )
        embed.add_field(name="Length Bounds", value=f"Min: `{min_len}` • Max: `{max_len}`", inline=False)
        embed.add_field(
            name="Banned Words/Patterns",
            value=", ".join(f"`{w}`" for w in banned_words) if banned_words else "*None*",
            inline=False
        )
        await ctx.reply(embed=embed)

    # ── Convenience Aliases ───────────────────────────────────────────────────

    @commands.command(name="setnick", help="Set a user's nickname.")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_nicknames=True)
    async def setnick_alias(self, ctx: commands.Context, member: discord.Member, *, name: str):
        await self.nick_set(ctx, member=member, name=name)

    @commands.command(name="clearnick", aliases=["resetnick"], help="Clear a user's nickname.")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_nicknames=True)
    async def clearnick_alias(self, ctx: commands.Context, member: discord.Member):
        await self.nick_clear(ctx, member=member)

    @commands.command(name="locknick", help="Lock a user's nickname.")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_nicknames=True)
    async def locknick_alias(self, ctx: commands.Context, member: discord.Member, *, name: Optional[str] = None):
        await self.nick_lock(ctx, member=member, name=name)

    @commands.command(name="unlocknick", help="Unlock a user's nickname.")
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_nicknames=True)
    async def unlocknick_alias(self, ctx: commands.Context, member: discord.Member):
        await self.nick_unlock(ctx, member=member)

    @commands.command(name="viewnick", help="View a user's nickname and lock status.")
    @blacklist_check()
    @ignore_check()
    async def viewnick_alias(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        await self.nick_view(ctx, member=member)

    # ── Helpers & Event Listeners ─────────────────────────────────────────────

    async def check_restrictions(self, guild_id: int, nickname: str) -> tuple[bool, str]:
        clean_nick = nickname.strip().lower()
        async with aiosqlite.connect(NICK_DB) as db:
            async with db.execute("SELECT restriction_type, value FROM nickname_restrictions WHERE guild_id = ?", (guild_id,)) as cursor:
                rows = await cursor.fetchall()
                for r_type, val in rows:
                    if r_type == 'min_len' and len(nickname) < int(val):
                        return False, f"Nickname is too short (minimum `{val}` characters)."
                    if r_type == 'max_len' and len(nickname) > int(val):
                        return False, f"Nickname is too long (maximum `{val}` characters)."
                    if r_type == 'banned_word' and val in clean_nick:
                        return False, f"Nickname contains restricted word/pattern: `{val}`"
        return True, ""

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        if before.nick == after.nick:
            return
        guild = after.guild
        if not guild:
            return

        # Check if nickname is locked
        try:
            async with aiosqlite.connect(NICK_DB) as db:
                async with db.execute("SELECT locked_nick FROM nickname_locks WHERE guild_id = ? AND user_id = ?", (guild.id, after.id)) as cursor:
                    row = await cursor.fetchone()
                    if row:
                        locked_nick = row[0]
                        if after.nick != locked_nick:
                            # Revert nickname back to locked value
                            if guild.me.guild_permissions.manage_nicknames and after.top_role < guild.me.top_role:
                                try:
                                    await after.edit(nick=locked_nick, reason="Enforced locked nickname")
                                except Exception:
                                    pass
        except Exception:
            pass

