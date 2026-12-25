from __future__ import annotations

from pathlib import Path
from typing import Optional

import aiosqlite
import discord
from discord.ext import commands

from utils.config import BRAND_NAME, OWNER_IDS

DB_PATH = Path(__file__).resolve().parents[2] / "db" / "vcadmin.db"


def _extract_id(raw: str) -> Optional[int]:
    s = str(raw).strip().strip("<@!#&>")
    return int(s) if s.isdigit() and len(s) >= 15 else None


async def is_vc_mod_or_admin(ctx: commands.Context) -> bool:
    if not ctx.guild:
        return False
    if ctx.author.id in OWNER_IDS or ctx.author.id == ctx.guild.owner_id:
        return True
    perms = ctx.author.guild_permissions
    if perms.administrator or perms.move_members or perms.mute_members or perms.deafen_members:
        return True
    if not DB_PATH.exists():
        return False
    role_ids = {r.id for r in getattr(ctx.author, "roles", [])}
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            async with db.execute("SELECT role_id FROM vc_mod_roles WHERE guild_id = ?", (ctx.guild.id,)) as cur:
                rows = await cur.fetchall()
            return any(r[0] in role_ids for r in rows)
        except Exception:
            return False


class VCAdmin(commands.Cog):
    """VC Roles (>vcrole), VC Mod roles (>vcmod), and VC Bans (>vcban)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self) -> None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "CREATE TABLE IF NOT EXISTS vc_mod_roles ("
                "guild_id INTEGER, role_id INTEGER, PRIMARY KEY (guild_id, role_id))"
            )
            await db.execute(
                "CREATE TABLE IF NOT EXISTS vc_bans ("
                "guild_id INTEGER, user_id INTEGER, reason TEXT, banned_by INTEGER, "
                "PRIMARY KEY (guild_id, user_id))"
            )
            await db.execute(
                "CREATE TABLE IF NOT EXISTS vc_roles ("
                "guild_id INTEGER, channel_id INTEGER, role_id INTEGER, "
                "PRIMARY KEY (guild_id, channel_id))"
            )
            await db.commit()

    # ── >vcmod ──────────────────────────────────────────────────
    @commands.group(name="vcmod", invoke_without_command=True, help="Manage VC Moderator roles (>vcmod add|remove|list @role).")
    @commands.guild_only()
    async def vcmod(self, ctx: commands.Context):
        await self.vcmod_list(ctx)

    @vcmod.command(name="add", help="Make a role a VC Mod role.")
    @commands.guild_only()
    async def vcmod_add(self, ctx: commands.Context, role: discord.Role):
        if not (ctx.author.id in OWNER_IDS or ctx.author.guild_permissions.administrator):
            return await ctx.reply("Only **Administrators** or **Bot Owners** can manage VC mod roles.", mention_author=False)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("INSERT OR IGNORE INTO vc_mod_roles (guild_id, role_id) VALUES (?, ?)", (ctx.guild.id, role.id))
            await db.commit()
        await ctx.reply(f"✅ {role.mention} is now a **VC Mod** role.", mention_author=False)

    @vcmod.command(name="remove", help="Remove a VC Mod role.")
    @commands.guild_only()
    async def vcmod_remove(self, ctx: commands.Context, role: discord.Role):
        if not (ctx.author.id in OWNER_IDS or ctx.author.guild_permissions.administrator):
            return await ctx.reply("Only **Administrators** or **Bot Owners** can manage VC mod roles.", mention_author=False)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("DELETE FROM vc_mod_roles WHERE guild_id = ? AND role_id = ?", (ctx.guild.id, role.id))
            await db.commit()
        await ctx.reply(f"🗑️ Removed {role.mention} from **VC Mod** roles.", mention_author=False)

    @vcmod.command(name="list", help="List all VC Mod roles.")
    @commands.guild_only()
    async def vcmod_list(self, ctx: commands.Context):
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT role_id FROM vc_mod_roles WHERE guild_id = ?", (ctx.guild.id,)) as cur:
                rows = await cur.fetchall()
        desc = "\n".join(f"• <@&{r[0]}> (`{r[0]}`)" for r in rows) or "*No VC Mod roles configured.*"
        await ctx.reply(embed=discord.Embed(title="🎙️ VC Mod Roles", description=desc, color=0x5865F2), mention_author=False)

    # ── >vcban ──────────────────────────────────────────────────
    @commands.group(name="vcban", invoke_without_command=True, help="Ban a member from joining any voice channel (>vcban <@user|ID> [reason]).")
    @commands.guild_only()
    async def vcban(self, ctx: commands.Context, user: Optional[str] = None, *, reason: str = "Voice banned"):
        if not await is_vc_mod_or_admin(ctx):
            return await ctx.reply("You need a **VC Mod** role, Voice permissions, or **Bot Owner** access.", mention_author=False)
        if not user:
            return await self.vcban_list(ctx)
        uid = _extract_id(user)
        if not uid:
            return await ctx.reply("Please provide a valid **@mention** or **User ID**.", mention_author=False)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT OR REPLACE INTO vc_bans (guild_id, user_id, reason, banned_by) VALUES (?, ?, ?, ?)",
                (ctx.guild.id, uid, reason[:200], ctx.author.id),
            )
            await db.commit()
        member = ctx.guild.get_member(uid)
        if member and member.voice and member.voice.channel:
            try:
                await member.move_to(None, reason=f"VC Banned: {reason}")
            except discord.HTTPException:
                pass
        await ctx.reply(
            embed=discord.Embed(
                title="🚫 Member Voice Banned",
                description=f"**User:** <@{uid}> (`{uid}`)\n**Reason:** {reason[:200]}\nThey will be disconnected from all voice channels.",
                color=0xE74C3C,
            ),
            mention_author=False,
        )

    @vcban.command(name="remove", aliases=["unban", "lift"], help="Lift a voice ban from a member.")
    @commands.guild_only()
    async def vcban_remove(self, ctx: commands.Context, user: str):
        if not await is_vc_mod_or_admin(ctx):
            return await ctx.reply("You need a **VC Mod** role, Voice permissions, or **Bot Owner** access.", mention_author=False)
        uid = _extract_id(user)
        if not uid:
            return await ctx.reply("Please provide a valid **@mention** or **User ID**.", mention_author=False)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("DELETE FROM vc_bans WHERE guild_id = ? AND user_id = ?", (ctx.guild.id, uid))
            await db.commit()
        await ctx.reply(f"✅ Lifted voice ban for <@{uid}> (`{uid}`).", mention_author=False)

    @vcban.command(name="list", help="View everyone who is voice banned.")
    @commands.guild_only()
    async def vcban_list(self, ctx: commands.Context):
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT user_id, reason FROM vc_bans WHERE guild_id = ?", (ctx.guild.id,)) as cur:
                rows = await cur.fetchall()
        desc = "\n".join(f"• <@{u}> (`{u}`) — {r}" for u, r in rows[:25]) or "*No voice banned members.*"
        await ctx.reply(embed=discord.Embed(title=f"🚫 Voice Bans ({len(rows)})", description=desc, color=0xE74C3C), mention_author=False)

    # ── >vcrole ─────────────────────────────────────────────────
    @commands.group(name="voicerole", aliases=["vcr"], invoke_without_command=True, help="Auto-assign global or per-channel VC roles (>voicerole add|remove|config).")
    @commands.guild_only()
    async def vcrole(self, ctx: commands.Context):
        await self.vcrole_config(ctx)

    @vcrole.command(name="add", help="Add a global VC role (>vcrole add @role) or per-channel (>vcrole add #vc @role).")
    @commands.guild_only()
    async def vcrole_add(self, ctx: commands.Context, first: str, second: Optional[discord.Role] = None):
        if not (ctx.author.id in OWNER_IDS or ctx.author.guild_permissions.manage_roles or ctx.author.guild_permissions.administrator):
            return await ctx.reply("You need **Manage Roles** permission.", mention_author=False)
        if second is not None:
            ch_id = _extract_id(first)
            if not ch_id:
                return await ctx.reply("Invalid voice channel.", mention_author=False)
            role = second
            label = f"<#{ch_id}>"
        else:
            r_id = _extract_id(first)
            role = ctx.guild.get_role(r_id) if r_id else None
            if not role:
                return await ctx.reply("Usage: `>vcrole add @role` or `>vcrole add #voice-channel @role`.", mention_author=False)
            ch_id = 0
            label = "**All Voice Channels (Global)**"
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT OR REPLACE INTO vc_roles (guild_id, channel_id, role_id) VALUES (?, ?, ?)",
                (ctx.guild.id, ch_id, role.id),
            )
            await db.commit()
        await ctx.reply(f"✅ VC Role set: {label} → {role.mention}", mention_author=False)

    @vcrole.command(name="remove", help="Remove global or per-channel VC role.")
    @commands.guild_only()
    async def vcrole_remove(self, ctx: commands.Context, channel: Optional[discord.VoiceChannel] = None):
        if not (ctx.author.id in OWNER_IDS or ctx.author.guild_permissions.manage_roles or ctx.author.guild_permissions.administrator):
            return await ctx.reply("You need **Manage Roles** permission.", mention_author=False)
        ch_id = channel.id if channel else 0
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("DELETE FROM vc_roles WHERE guild_id = ? AND channel_id = ?", (ctx.guild.id, ch_id))
            await db.commit()
        target = channel.mention if channel else "**Global VC Role**"
        await ctx.reply(f"🗑️ Removed VC Role for {target}.", mention_author=False)

    @vcrole.command(name="config", aliases=["list", "show"], help="View current VC role configuration.")
    @commands.guild_only()
    async def vcrole_config(self, ctx: commands.Context):
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT channel_id, role_id FROM vc_roles WHERE guild_id = ?", (ctx.guild.id,)) as cur:
                rows = await cur.fetchall()
        lines = [
            f"• {'**Global (Any VC)**' if ch == 0 else f'<#{ch}>'} → <@&{rid}>"
            for ch, rid in rows
        ]
        await ctx.reply(
            embed=discord.Embed(
                title=f"🎙️ {BRAND_NAME} VC Role Config",
                description="\n".join(lines) or "*No VC roles configured.*",
                color=0x5865F2,
            ),
            mention_author=False,
        )

    # ── Enforcement listener ────────────────────────────────────
    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        if member.bot or not member.guild or not DB_PATH.exists():
            return
        guild = member.guild

        # 1. Enforce VC bans immediately on join/switch
        if after.channel:
            async with aiosqlite.connect(DB_PATH) as db:
                async with db.execute(
                    "SELECT reason FROM vc_bans WHERE guild_id = ? AND user_id = ?",
                    (guild.id, member.id),
                ) as cur:
                    banned = await cur.fetchone()
            if banned:
                try:
                    await member.move_to(None, reason=f"VC Banned: {banned[0]}")
                except discord.HTTPException:
                    pass
                return

        # 2. Enforce global & per-channel VC roles
        if before.channel == after.channel:
            return
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT channel_id, role_id FROM vc_roles WHERE guild_id = ?", (guild.id,)) as cur:
                role_map = dict(await cur.fetchall())
        if not role_map:
            return

        # Remove old channel-specific role on leave/switch
        if before.channel and before.channel.id in role_map:
            old_role = guild.get_role(role_map[before.channel.id])
            if old_role and old_role in member.roles:
                try:
                    await member.remove_roles(old_role, reason="Left VC")
                except discord.HTTPException:
                    pass
        # Remove global role only when fully leaving voice
        if not after.channel and 0 in role_map:
            g_role = guild.get_role(role_map[0])
            if g_role and g_role in member.roles:
                try:
                    await member.remove_roles(g_role, reason="Left VC")
                except discord.HTTPException:
                    pass
        # Add global and/or channel-specific role on join/switch
        if after.channel:
            for key in (0, after.channel.id):
                if key in role_map:
                    r = guild.get_role(role_map[key])
                    if r and r not in member.roles:
                        try:
                            await member.add_roles(r, reason="Joined VC")
                        except discord.HTTPException:
                            pass


async def setup(bot: commands.Bot):
    await bot.add_cog(VCAdmin(bot))
