from __future__ import annotations

import secrets
import string
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import aiosqlite
import discord
from discord import app_commands
from discord.ext import commands

from utils.config import BRAND_NAME, OWNER_IDS
from utils.team_manager import is_team_member

DB_PATH = Path(__file__).resolve().parents[2] / "db" / "premium.db"


def _now_ts() -> int:
    return int(datetime.now(timezone.utc).timestamp())


def _fmt_expiry(expires_at: Optional[int]) -> str:
    if expires_at is None or expires_at == 0:
        return "Lifetime"
    return f"<t:{expires_at}:F> (<t:{expires_at}:R>)"


def _parse_duration(raw: str) -> Optional[int]:
    """Return expiry unix timestamp (0 = lifetime), or None if invalid."""
    s = raw.strip().lower()
    if s in ("lifetime", "perm", "permanent", "forever", "0"):
        return 0
    if s.endswith("d") and s[:-1].isdigit():
        return _now_ts() + int(s[:-1]) * 86400
    if s.endswith("h") and s[:-1].isdigit():
        return _now_ts() + int(s[:-1]) * 3600
    if s.endswith("m") and s[:-1].isdigit():
        return _now_ts() + int(s[:-1]) * 2592000
    if s.endswith("y") and s[:-1].isdigit():
        return _now_ts() + int(s[:-1]) * 31536000
    if s.isdigit():
        return _now_ts() + int(s) * 86400
    return None


def _gen_code(prefix: str = "NYLIA") -> str:
    alphabet = string.ascii_uppercase + string.digits
    parts = ["".join(secrets.choice(alphabet) for _ in range(4)) for _ in range(3)]
    return f"{prefix}-{'-'.join(parts)}"


async def is_user_premium(user_id: int) -> bool:
    if user_id in OWNER_IDS:
        return True
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "CREATE TABLE IF NOT EXISTS user_premium ("
            "user_id INTEGER PRIMARY KEY, tier TEXT DEFAULT 'Pro', "
            "expires_at INTEGER DEFAULT 0, added_by INTEGER, added_at INTEGER)"
        )
        async with db.execute(
            "SELECT expires_at FROM user_premium WHERE user_id = ?", (user_id,)
        ) as cur:
            row = await cur.fetchone()
        if not row:
            return False
        exp = row[0] or 0
        if exp != 0 and exp <= _now_ts():
            await db.execute("DELETE FROM user_premium WHERE user_id = ?", (user_id,))
            await db.commit()
            return False
        return True


async def is_guild_premium(guild_id: int) -> bool:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "CREATE TABLE IF NOT EXISTS guild_premium ("
            "guild_id INTEGER PRIMARY KEY, tier TEXT DEFAULT 'Pro', "
            "expires_at INTEGER DEFAULT 0, added_by INTEGER, added_at INTEGER)"
        )
        async with db.execute(
            "SELECT expires_at FROM guild_premium WHERE guild_id = ?", (guild_id,)
        ) as cur:
            row = await cur.fetchone()
        if not row:
            return False
        exp = row[0] or 0
        if exp != 0 and exp <= _now_ts():
            await db.execute("DELETE FROM guild_premium WHERE guild_id = ?", (guild_id,))
            await db.commit()
            return False
        return True


def _extract_id(raw: Optional[str]) -> Optional[int]:
    if not raw:
        return None
    s = str(raw).strip().strip("<@!#&>")
    if s.isdigit() and len(s) >= 15:
        return int(s)
    return None


async def _resolve_user(bot: commands.Bot, raw: str) -> Optional[discord.User]:
    uid = _extract_id(raw)
    if uid:
        u = bot.get_user(uid)
        if u is not None:
            return u
        try:
            return await bot.fetch_user(uid)
        except Exception:
            return None
    low = raw.strip().lower()
    for u in bot.users:
        if u.name.lower() == low or u.display_name.lower() == low:
            return u
    return None


class Premium(commands.Cog):
    """User & Server Premium system (inspired by Arrkiii & Pogy)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self) -> None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "CREATE TABLE IF NOT EXISTS user_premium ("
                "user_id INTEGER PRIMARY KEY, tier TEXT DEFAULT 'Pro', "
                "expires_at INTEGER DEFAULT 0, added_by INTEGER, added_at INTEGER)"
            )
            await db.execute(
                "CREATE TABLE IF NOT EXISTS guild_premium ("
                "guild_id INTEGER PRIMARY KEY, tier TEXT DEFAULT 'Pro', "
                "expires_at INTEGER DEFAULT 0, added_by INTEGER, added_at INTEGER)"
            )
            await db.execute(
                "CREATE TABLE IF NOT EXISTS premium_keys ("
                "code TEXT PRIMARY KEY, target_type TEXT DEFAULT 'guild', "
                "tier TEXT DEFAULT 'Pro', duration_days INTEGER DEFAULT 30, "
                "created_by INTEGER, created_at INTEGER, redeemed_by INTEGER)"
            )
            await db.commit()

    def _is_manager(self, user_id: int) -> bool:
        return user_id in OWNER_IDS or is_team_member(user_id)

    @commands.hybrid_group(name="premium", invoke_without_command=True, help="Manage and check Nylia Premium for users and servers.")
    async def premium(self, ctx: commands.Context):
        embed = discord.Embed(
            title=f"✨ {BRAND_NAME} Premium System",
            description=(
                "Unlock exclusive perks for your account or Discord server.\n\n"
                "**Available Commands:**\n"
                "`/premium status` — Check your or this server's premium status\n"
                "`/premium perks` — View all Premium benefits\n"
                "`/premium redeem <code>` — Redeem a premium license key\n"
                "`/premium add` — *(Owner/Team)* Grant user premium\n"
                "`/premium remove` — *(Owner/Team)* Revoke user premium\n"
                "`/premium addserver` — *(Owner/Team)* Grant server premium\n"
                "`/premium removeserver` — *(Owner/Team)* Revoke server premium\n"
                "`/premium genkey` — *(Owner)* Generate a redeemable key\n"
                "`/premium list` — *(Owner)* List active premium users & servers"
            ),
            color=0x9B59B6,
        )
        embed.set_footer(text=f"{BRAND_NAME} • Prefix >premium or Slash /premium")
        await ctx.send(embed=embed)

    @premium.command(name="perks", help="View all Nylia Premium perks and tiers.")
    async def premium_perks(self, ctx: commands.Context):
        embed = discord.Embed(
            title=f"💎 {BRAND_NAME} Premium Perks",
            color=0xF1C40F,
        )
        embed.add_field(
            name="👤 User Premium",
            value=(
                "• Automatic **No-Prefix** access\n"
                "• Custom profile badge & priority support\n"
                "• Reduced command cooldowns\n"
                "• Extended AI chat history & image prompts"
            ),
            inline=False,
        )
        embed.add_field(
            name="🏠 Server Premium",
            value=(
                "• Priority Music playback & 24/7 mode\n"
                "• Unlimited Autoresponders, Reaction Roles & Sticky messages\n"
                "• Advanced Antinuke & Automod thresholds\n"
                "• Custom branding & priority dashboard sync"
            ),
            inline=False,
        )
        embed.set_footer(text=f"{BRAND_NAME} Premium • Use /premium redeem <code> to activate")
        await ctx.send(embed=embed)

    @premium.command(name="status", help="Check premium status for a user/ID or server ID.")
    @app_commands.describe(target="User @mention, User ID, or Server ID (leave blank for you + current server)")
    async def premium_status(self, ctx: commands.Context, target: Optional[str] = None):
        now = _now_ts()
        target_uid = ctx.author.id
        target_user_label = ctx.author.display_name
        target_gid = ctx.guild.id if ctx.guild else 0
        target_guild_label = ctx.guild.name if ctx.guild else None

        if target:
            resolved_id = _extract_id(target)
            if resolved_id:
                guild_match = self.bot.get_guild(resolved_id)
                if guild_match:
                    target_gid = guild_match.id
                    target_guild_label = guild_match.name
                else:
                    u = await _resolve_user(self.bot, target)
                    if u:
                        target_uid = u.id
                        target_user_label = f"{u.display_name} ({u.id})"
                    else:
                        target_uid = resolved_id
                        target_user_label = f"ID {resolved_id}"
                        target_gid = resolved_id
                        target_guild_label = f"Server ID {resolved_id}"
            else:
                u = await _resolve_user(self.bot, target)
                if u:
                    target_uid = u.id
                    target_user_label = f"{u.display_name} ({u.id})"

        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute(
                "SELECT tier, expires_at FROM user_premium WHERE user_id = ?", (target_uid,)
            ) as cur:
                u_row = await cur.fetchone()
            g_row = None
            if target_gid:
                async with db.execute(
                    "SELECT tier, expires_at FROM guild_premium WHERE guild_id = ?", (target_gid,)
                ) as cur:
                    g_row = await cur.fetchone()

        u_active = bool(u_row and (u_row[1] == 0 or u_row[1] > now))
        g_active = bool(g_row and (g_row[1] == 0 or g_row[1] > now))

        embed = discord.Embed(title=f"✨ {BRAND_NAME} Premium Status", color=0x2ECC71 if (u_active or g_active) else 0x95A5A6)
        embed.add_field(
            name=f"User: {target_user_label}",
            value=(
                f"**Active:** Yes (`{u_row[0]}`)\n**Expires:** {_fmt_expiry(u_row[1])}"
                if u_active
                else "**Active:** No"
            ),
            inline=False,
        )
        if target_gid:
            embed.add_field(
                name=f"Server: {target_guild_label or target_gid}",
                value=(
                    f"**Active:** Yes (`{g_row[0]}`)\n**Expires:** {_fmt_expiry(g_row[1])}"
                    if g_active
                    else "**Active:** No"
                ),
                inline=False,
            )
        await ctx.send(embed=embed)

    @premium.command(name="add", help="Grant user premium by @mention or User/Client ID (default: lifetime).")
    @app_commands.describe(user="User @mention or User/Client ID", duration="Default: lifetime (or 30d, 12h, 3m, 1y)", tier="Tier name (default: Pro)")
    async def premium_add(self, ctx: commands.Context, user: str, duration: str = "lifetime", tier: str = "Pro"):
        if not self._is_manager(ctx.author.id):
            return await ctx.send("Only bot owners or team members can grant premium.", ephemeral=True)
        resolved = await _resolve_user(self.bot, user)
        uid = resolved.id if resolved else _extract_id(user)
        if not uid:
            return await ctx.send(f"Could not find a valid user or ID from `{user}`.", ephemeral=True)
        exp = _parse_duration(duration)
        if exp is None:
            return await ctx.send("Invalid duration. Use e.g. `30d`, `12h`, `3m`, `1y`, or `lifetime`.", ephemeral=True)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT OR REPLACE INTO user_premium (user_id, tier, expires_at, added_by, added_at) VALUES (?, ?, ?, ?, ?)",
                (uid, tier, exp, ctx.author.id, _now_ts()),
            )
            await db.commit()
        label = f"{resolved.mention} (`{uid}`)" if resolved else f"<@{uid}> (`{uid}`)"
        embed = discord.Embed(
            title="✅ User Premium Granted",
            description=f"**User:** {label}\n**Tier:** `{tier}`\n**Expires:** {_fmt_expiry(exp)}",
            color=0x2ECC71,
        )
        await ctx.send(embed=embed)

    @premium.command(name="remove", help="Revoke user premium by @mention or User ID (Owner/Team only).")
    async def premium_remove(self, ctx: commands.Context, user: str):
        if not self._is_manager(ctx.author.id):
            return await ctx.send("Only bot owners or team members can revoke premium.", ephemeral=True)
        resolved = await _resolve_user(self.bot, user)
        uid = resolved.id if resolved else _extract_id(user)
        if not uid:
            return await ctx.send(f"Could not find a valid user or ID from `{user}`.", ephemeral=True)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("DELETE FROM user_premium WHERE user_id = ?", (uid,))
            await db.commit()
        label = f"{resolved.mention} (`{uid}`)" if resolved else f"<@{uid}> (`{uid}`)"
        await ctx.send(embed=discord.Embed(
            title="🗑️ User Premium Removed",
            description=f"Removed premium from {label}.",
            color=0xE74C3C,
        ))

    @premium.command(name="addserver", help="Grant server premium by Server ID (default: lifetime).")
    @app_commands.describe(guild_id="Server ID (or duration like 30d for current server)", duration="Default: lifetime (or 30d, 3m, 1y)", tier="Tier name (default: Pro)")
    async def premium_addserver(self, ctx: commands.Context, guild_id: Optional[str] = None, duration: str = "lifetime", tier: str = "Pro"):
        if not self._is_manager(ctx.author.id):
            return await ctx.send("Only bot owners or team members can grant server premium.", ephemeral=True)

        # Smart detection: if someone ran `/premium addserver 30d` or `lifetime` without a guild_id
        gid = _extract_id(guild_id)
        if guild_id and gid is None and _parse_duration(guild_id) is not None:
            tier = duration if duration != "lifetime" else tier
            duration = guild_id
            gid = ctx.guild.id if ctx.guild else 0
        elif not gid:
            gid = ctx.guild.id if ctx.guild else 0

        if not gid:
            return await ctx.send("Please provide a valid **Server ID** (15+ digits) or run inside a server.", ephemeral=True)
        exp = _parse_duration(duration)
        if exp is None:
            return await ctx.send("Invalid duration. Use e.g. `30d`, `3m`, `1y`, or `lifetime`.", ephemeral=True)

        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT OR REPLACE INTO guild_premium (guild_id, tier, expires_at, added_by, added_at) VALUES (?, ?, ?, ?, ?)",
                (gid, tier, exp, ctx.author.id, _now_ts()),
            )
            await db.commit()
        g_obj = self.bot.get_guild(gid)
        g_name = f"**{g_obj.name}** (`{gid}`)" if g_obj else f"`{gid}` *(not currently in bot cache)*"
        await ctx.send(embed=discord.Embed(
            title="✅ Server Premium Granted",
            description=f"**Server:** {g_name}\n**Tier:** `{tier}`\n**Expires:** {_fmt_expiry(exp)}",
            color=0x2ECC71,
        ))

    @premium.command(name="removeserver", help="Revoke server premium by Server ID (or current server).")
    async def premium_removeserver(self, ctx: commands.Context, guild_id: Optional[str] = None):
        if not self._is_manager(ctx.author.id):
            return await ctx.send("Only bot owners or team members can revoke server premium.", ephemeral=True)
        gid = _extract_id(guild_id) or (ctx.guild.id if ctx.guild else 0)
        if not gid:
            return await ctx.send("Please provide a valid **Server ID**.", ephemeral=True)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("DELETE FROM guild_premium WHERE guild_id = ?", (gid,))
            await db.commit()
        g_obj = self.bot.get_guild(gid)
        g_name = f"**{g_obj.name}** (`{gid}`)" if g_obj else f"`{gid}`"
        await ctx.send(embed=discord.Embed(
            title="🗑️ Server Premium Removed",
            description=f"Removed premium from server {g_name}.",
            color=0xE74C3C,
        ))

    @premium.command(name="genkey", help="Generate a redeemable premium key (Owner only).")
    @app_commands.describe(days="Number of days (0 = lifetime)", target_type="user or guild", tier="Tier name (default: Pro)")
    async def premium_genkey(self, ctx: commands.Context, days: int = 30, target_type: str = "guild", tier: str = "Pro"):
        if ctx.author.id not in OWNER_IDS:
            return await ctx.send("Only bot owners can generate premium keys.", ephemeral=True)
        ttype = target_type.lower()
        if ttype not in ("user", "guild"):
            return await ctx.send("`target_type` must be `user` or `guild`.", ephemeral=True)
        code = _gen_code()
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT INTO premium_keys (code, target_type, tier, duration_days, created_by, created_at, redeemed_by) VALUES (?, ?, ?, ?, ?, ?, NULL)",
                (code, ttype, tier, max(0, days), ctx.author.id, _now_ts()),
            )
            await db.commit()
        dur_label = "Lifetime" if days <= 0 else f"{days} day(s)"
        embed = discord.Embed(
            title="🔑 Premium Key Generated",
            description=f"**Key:** ||`{code}`||\n**Type:** `{ttype}`\n**Tier:** `{tier}`\n**Duration:** `{dur_label}`",
            color=0xF1C40F,
        )
        await ctx.send(embed=embed, ephemeral=True)

    @premium.command(name="redeem", help="Redeem a Nylia Premium license key.")
    @app_commands.describe(code="Your premium key (e.g. NYLIA-XXXX-XXXX-XXXX)")
    async def premium_redeem(self, ctx: commands.Context, code: str):
        clean_code = code.strip().upper()
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute(
                "SELECT target_type, tier, duration_days, redeemed_by FROM premium_keys WHERE code = ?",
                (clean_code,),
            ) as cur:
                row = await cur.fetchone()
            if not row:
                return await ctx.send("Invalid premium key.", ephemeral=True)
            ttype, tier, days, redeemed_by = row
            if redeemed_by is not None:
                return await ctx.send("This key has already been redeemed.", ephemeral=True)

            exp = 0 if days <= 0 else _now_ts() + days * 86400
            if ttype == "guild":
                if not ctx.guild:
                    return await ctx.send("Run this command inside the server you want to upgrade.", ephemeral=True)
                await db.execute(
                    "INSERT OR REPLACE INTO guild_premium (guild_id, tier, expires_at, added_by, added_at) VALUES (?, ?, ?, ?, ?)",
                    (ctx.guild.id, tier, exp, ctx.author.id, _now_ts()),
                )
                target_label = f"Server **{ctx.guild.name}**"
            else:
                await db.execute(
                    "INSERT OR REPLACE INTO user_premium (user_id, tier, expires_at, added_by, added_at) VALUES (?, ?, ?, ?, ?)",
                    (ctx.author.id, tier, exp, ctx.author.id, _now_ts()),
                )
                target_label = f"User {ctx.author.mention}"

            await db.execute("UPDATE premium_keys SET redeemed_by = ? WHERE code = ?", (ctx.author.id, clean_code))
            await db.commit()

        await ctx.send(embed=discord.Embed(
            title="🎉 Premium Activated!",
            description=f"{target_label} now has **{tier}** premium!\n**Expires:** {_fmt_expiry(exp)}",
            color=0x2ECC71,
        ))

    @premium.command(name="list", help="List active premium users and servers (Owner only).")
    async def premium_list(self, ctx: commands.Context):
        if ctx.author.id not in OWNER_IDS:
            return await ctx.send("Only bot owners can view the full premium list.", ephemeral=True)
        now = _now_ts()
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT user_id, tier, expires_at FROM user_premium") as cur:
                u_rows = [r for r in await cur.fetchall() if r[2] == 0 or r[2] > now]
            async with db.execute("SELECT guild_id, tier, expires_at FROM guild_premium") as cur:
                g_rows = [r for r in await cur.fetchall() if r[2] == 0 or r[2] > now]

        u_text = "\n".join(f"• <@{r[0]}> (`{r[1]}`) — {_fmt_expiry(r[2])}" for r in u_rows[:15]) or "None"
        g_text = "\n".join(f"• `{r[0]}` (`{r[1]}`) — {_fmt_expiry(r[2])}" for r in g_rows[:15]) or "None"

        embed = discord.Embed(title=f"📋 {BRAND_NAME} Active Premium", color=0x9B59B6)
        embed.add_field(name=f"Users ({len(u_rows)})", value=u_text, inline=False)
        embed.add_field(name=f"Servers ({len(g_rows)})", value=g_text, inline=False)
        await ctx.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Premium(bot))
