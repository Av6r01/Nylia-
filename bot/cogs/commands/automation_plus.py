"""Server automation extensions: member events, honeypot, role guard/links,
nickname protection, pin-on-join, bump reminder, partnership announcements.

All behaviour is driven by per-guild JSON config in db/automation_plus.db
(managed from the dashboard Automation page). Nothing fires unless an admin
explicitly enabled it and configured a channel/target.
"""
from __future__ import annotations

import asyncio
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import aiosqlite
import discord
from discord.ext import commands, tasks

DB_PATH = Path(__file__).resolve().parents[2] / "db" / "automation_plus.db"
DISBOARD_ID = 302050872383242


def _parse_color(v: Any, default: int = 0x5865F2) -> int:
    if v is None or v == "":
        return default
    if isinstance(v, int):
        return v & 0xFFFFFF
    s = str(v).strip().lstrip("#")
    try:
        return int(s, 16) & 0xFFFFFF
    except ValueError:
        return default


def _vars(text: str, member: Optional[discord.abc.User], guild: discord.Guild) -> str:
    if not text:
        return text
    name = getattr(member, "name", "unknown")
    mention = getattr(member, "mention", name)
    out = text
    repl = {
        "{user}": mention,
        "{user.mention}": mention,
        "{user_name}": name,
        "{user.name}": name,
        "{user_id}": str(getattr(member, "id", "")),
        "{user.id}": str(getattr(member, "id", "")),
        "{server_name}": guild.name,
        "{server.name}": guild.name,
        "{server}": guild.name,
        "{server_membercount}": str(guild.member_count or 0),
        "{member_count}": str(guild.member_count or 0),
        "{server_icon}": guild.icon.url if guild.icon else "",
        "{user_avatar}": member.display_avatar.url if member else "",
    }
    for k, v in repl.items():
        out = out.replace(k, v)
    return out


async def load_config(guild_id: int) -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "CREATE TABLE IF NOT EXISTS automation_config (guild_id INTEGER PRIMARY KEY, config TEXT NOT NULL DEFAULT '{}')"
        )
        async with db.execute("SELECT config FROM automation_config WHERE guild_id=?", (guild_id,)) as cur:
            row = await cur.fetchone()
    if not row:
        return {}
    try:
        return json.loads(row[0] or "{}")
    except Exception:
        return {}


async def save_config(guild_id: int, config: dict) -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "CREATE TABLE IF NOT EXISTS automation_config (guild_id INTEGER PRIMARY KEY, config TEXT NOT NULL DEFAULT '{}')"
        )
        await db.execute(
            "INSERT OR REPLACE INTO automation_config (guild_id, config) VALUES (?, ?)",
            (guild_id, json.dumps(config)),
        )
        await db.commit()


class AutomationPlus(commands.Cog):
    """Member-event notifications, honeypot, role guard/links, bump, pin-on-join."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._bot_assigned: dict[tuple[int, int, int], float] = {}
        self._cfg_cache: dict[int, tuple[float, dict]] = {}

    async def cog_load(self) -> None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "CREATE TABLE IF NOT EXISTS automation_config (guild_id INTEGER PRIMARY KEY, config TEXT NOT NULL DEFAULT '{}')"
            )
            await db.execute(
                "CREATE TABLE IF NOT EXISTS automation_incidents (id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL, kind TEXT, actor_id INTEGER, target_id INTEGER, detail TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)"
            )
            await db.execute(
                "CREATE TABLE IF NOT EXISTS bump_state (guild_id INTEGER PRIMARY KEY, last_ts REAL, reminded_for REAL)"
            )
            await db.execute(
                "CREATE TABLE IF NOT EXISTS partnerships (id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL, name TEXT, invite_url TEXT, notes TEXT, verified INTEGER DEFAULT 0, created_by INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP)"
            )
            await db.commit()
        self.bump_loop.start()

    async def cog_unload(self) -> None:
        self.bump_loop.cancel()

    async def _cfg(self, guild_id: int) -> dict:
        now = time.time()
        hit = self._cfg_cache.get(guild_id)
        if hit and now - hit[0] < 10:
            return hit[1]
        cfg = await load_config(guild_id)
        self._cfg_cache[guild_id] = (now, cfg)
        return cfg

    def invalidate(self, guild_id: int) -> None:
        self._cfg_cache.pop(guild_id, None)

    async def _incident(self, guild_id: int, kind: str, actor_id=None, target_id=None, detail: str = "") -> None:
        try:
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute(
                    "INSERT INTO automation_incidents (guild_id, kind, actor_id, target_id, detail) VALUES (?,?,?,?,?)",
                    (guild_id, kind, actor_id, target_id, detail[:1000]),
                )
                await db.commit()
        except Exception:
            pass

    def _build_embed(self, section: dict, member, guild, default_title: str) -> discord.Embed:
        title = _vars(str(section.get("title") or default_title), member, guild)
        desc = _vars(str(section.get("description") or ""), member, guild)
        embed = discord.Embed(title=title[:256], description=desc[:4000], color=_parse_color(section.get("color")))
        if section.get("timestamp", True):
            embed.timestamp = datetime.now(timezone.utc)
        thumb = section.get("thumbnail")
        if thumb == "avatar" and member is not None:
            embed.set_thumbnail(url=member.display_avatar.url)
        elif isinstance(thumb, str) and thumb.startswith("http"):
            embed.set_thumbnail(url=thumb)
        if section.get("image_url"):
            embed.set_image(url=str(section["image_url"]))
        if section.get("footer"):
            embed.set_footer(text=str(section["footer"])[:2048])
        else:
            embed.set_footer(text=f"{guild.name}")
        return embed

    async def _deliver(self, guild, section: dict, member, default_title: str, kind: str) -> bool:
        if not section or not section.get("enabled"):
            return False
        ch_id = section.get("channel_id")
        if not ch_id:
            return False
        channel = guild.get_channel(int(ch_id))
        if not isinstance(channel, discord.TextChannel):
            await self._incident(guild.id, f"{kind}_failed", target_id=getattr(member, "id", None), detail="configured channel unavailable")
            return False
        embed = self._build_embed(section, member, guild, default_title)
        content = member.mention if section.get("mention") and member else None
        try:
            await channel.send(content=content, embed=embed)
            await self._incident(guild.id, f"{kind}_sent", target_id=getattr(member, "id", None), detail=default_title)
            return True
        except Exception as e:
            await self._incident(guild.id, f"{kind}_failed", target_id=getattr(member, "id", None), detail=str(e)[:300])
            return False

    # ---------- member events ----------
    async def _recent_ban_actor(self, guild, user_id: int):
        """Return audit actor for a matching recent ban, or None (never guessed)."""
        try:
            async for entry in guild.audit_logs(limit=5, action=discord.AuditLogAction.member_ban_add):
                if entry.target_id == user_id and (datetime.now(timezone.utc) - entry.created_at).total_seconds() < 30:
                    return entry.user
        except Exception:
            return None
        return None

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        if member.bot:
            return
        cfg = await self._cfg(member.guild.id)
        # If this removal was actually a ban, the ban handler owns the notice.
        await asyncio.sleep(2)
        if await self._recent_ban_actor(member.guild, member.id):
            return
        await self._deliver(member.guild, cfg.get("leave", {}), member, "Member Left", "leave")

    @commands.Cog.listener()
    async def on_member_ban(self, guild, user):
        cfg = await self._cfg(guild.id)
        section = dict(cfg.get("ban", {}))
        if section.get("enabled"):
            actor = await self._recent_ban_actor(guild, user.id)
            if actor:
                section["description"] = (str(section.get("description") or "") + f"\nModerator: {actor.mention}").strip()
            await self._deliver(guild, section, user, "Member Banned", "ban")

    @commands.Cog.listener()
    async def on_member_unban(self, guild, user):
        cfg = await self._cfg(guild.id)
        await self._deliver(guild, cfg.get("unban", {}), user, "Member Unbanned", "unban")

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        if member.bot:
            return
        cfg = await self._cfg(member.guild.id)
        pin = cfg.get("pin_on_join", {})
        if pin.get("enabled") and pin.get("channel_id"):
            channel = member.guild.get_channel(int(pin["channel_id"]))
            if isinstance(channel, discord.TextChannel):
                try:
                    target_msg = None
                    if pin.get("message_id"):
                        target_msg = await channel.fetch_message(int(pin["message_id"]))
                    elif pin.get("text_message"):
                        target_msg = await channel.send(_vars(str(pin["text_message"]), member, member.guild))
                    if target_msg is not None:
                        await target_msg.pin(reason="Pin on Join (Automation+)")
                        await self._incident(member.guild.id, "pin_on_join", target_id=member.id, detail=f"pinned message {target_msg.id}")
                except Exception as e:
                    await self._incident(member.guild.id, "pin_on_join_failed", target_id=member.id, detail=str(e)[:300])

    # ---------- member update: boost / nickname / role-links / role-guard ----------
    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        guild = after.guild
        cfg = await self._cfg(guild.id)

        # Boost start/loss (premium_since transitions only -- no fabricated history)
        boost = cfg.get("boost", {})
        if boost.get("enabled"):
            if before.premium_since is None and after.premium_since is not None:
                await self._deliver(guild, boost, after, f"{after.display_name} boosted the server!", "boost_start")
                role_id = boost.get("booster_role_id")
                if role_id:
                    role = guild.get_role(int(role_id))
                    me = guild.me
                    if role and me and role < me.top_role and role not in after.roles:
                        try:
                            self._bot_assigned[(guild.id, after.id, role.id)] = time.time()
                            await after.add_roles(role, reason="Booster role (Automation+)")
                        except Exception:
                            pass
            elif before.premium_since is not None and after.premium_since is None:
                lost = dict(boost)
                await self._deliver(guild, lost, after, f"{after.display_name}'s boost ended", "boost_loss")
                if boost.get("remove_booster_role_on_loss") and boost.get("booster_role_id"):
                    role = guild.get_role(int(boost["booster_role_id"]))
                    if role and role in after.roles:
                        try:
                            self._bot_assigned[(guild.id, after.id, role.id)] = time.time()
                            await after.remove_roles(role, reason="Boost ended (Automation+)")
                        except Exception:
                            pass

        # Nickname protection (only explicit leading-symbol rules; never mass-edit)
        nickcfg = cfg.get("nickname_protection", {})
        if nickcfg.get("enabled") and after.nick and after.nick != before.nick:
            prohibited = str(nickcfg.get("prohibited_leading") or "")
            exempt_roles = {int(x) for x in nickcfg.get("exempt_role_ids") or []}
            if (
                prohibited
                and not (exempt_roles & {r.id for r in after.roles})
                and after.id != guild.owner_id
                and any(ch in prohibited for ch in after.nick[:1])
            ):
                if nickcfg.get("action") == "reset":
                    new_nick = after.name
                else:
                    stripped = after.nick.lstrip(prohibited).strip()
                    new_nick = stripped or after.name
                try:
                    await after.edit(nick=new_nick, reason="Nickname protection (Automation+)")
                    await self._incident(guild.id, "nickname_protection", target_id=after.id, detail=f"{after.nick!r} -> {new_nick!r}")
                except Exception as e:
                    await self._incident(guild.id, "nickname_protection_failed", target_id=after.id, detail=str(e)[:300])

        added = [r for r in after.roles if r not in before.roles]
        removed = [r for r in before.roles if r not in after.roles]
        if not added and not removed:
            return

        # Member-role update notifications (filtered)
        mu = cfg.get("member_update", {})
        if mu.get("enabled"):
            lines = []
            if mu.get("nickname", True) and before.nick != after.nick:
                lines.append(f"Nickname: {before.nick or before.name} -> {after.nick or after.name}")
            if mu.get("username", True) and before.name != after.name:
                lines.append(f"Username: {before.name} -> {after.name}")
            if mu.get("roles", True):
                if added:
                    lines.append("Roles added: " + ", ".join(r.mention for r in added))
                if removed:
                    lines.append("Roles removed: " + ", ".join(r.mention for r in removed))
            if lines:
                section = dict(mu)
                section["description"] = (str(section.get("description") or "") + "\n" + "\n".join(lines)).strip()
                await self._deliver(guild, section, after, "Member Updated", "member_update")

        # Role links
        for link in cfg.get("role_links") or []:
            try:
                src = int(link.get("source_role_id")); tgt = int(link.get("target_role_id"))
            except Exception:
                continue
            tgt_role = guild.get_role(tgt)
            if not tgt_role or guild.me is None or tgt_role >= guild.me.top_role:
                continue
            if any(r.id == src for r in added) and tgt_role not in after.roles:
                self._bot_assigned[(guild.id, after.id, tgt)] = time.time()
                try:
                    await after.add_roles(tgt_role, reason="Role link (Automation+)")
                except Exception:
                    pass
            if link.get("on_remove", True) and any(r.id == src for r in removed) and tgt_role in after.roles:
                self._bot_assigned[(guild.id, after.id, tgt)] = time.time()
                try:
                    await after.remove_roles(tgt_role, reason="Role link removal (Automation+)")
                except Exception:
                    pass

        # Role Guard -- reliable audit attribution only; unknown actor = log only, never remove.
        guard = cfg.get("role_guard", {})
        protected = {int(x) for x in guard.get("protected_role_ids") or []}
        if guard.get("enabled") and protected:
            hits = [r for r in added + removed if r.id in protected]
            for role in hits:
                asyncio.create_task(self._guard_check(guild, after, role, role in added, guard))

    async def _guard_check(self, guild, member, role, added: bool, guard: dict):
        await asyncio.sleep(3)  # audit log propagation delay
        # Bot's own automation (role links / booster role) is never an incident.
        ts = self._bot_assigned.get((guild.id, member.id, role.id))
        if ts and time.time() - ts < 120:
            return
        if self.bot.user and member.id == self.bot.user.id:
            return
        actor = None
        try:
            async for entry in guild.audit_logs(limit=8, action=discord.AuditLogAction.member_role_update):
                if entry.target_id == member.id and (datetime.now(timezone.utc) - entry.created_at).total_seconds() < 20:
                    actor = entry.user
                    break
        except Exception:
            actor = None
        authorized_users = {int(x) for x in guard.get("authorized_user_ids") or []}
        authorized_roles = {int(x) for x in guard.get("authorized_role_ids") or []}
        exempt_bots = {int(x) for x in guard.get("exempt_bot_ids") or []}
        is_authorized = False
        reliable = actor is not None
        if actor is not None:
            if actor.id == guild.owner_id or actor.id in authorized_users or actor.id in (self.bot.user.id if self.bot.user else -1,):
                is_authorized = True
            elif getattr(actor, "bot", False) and actor.id in exempt_bots:
                is_authorized = True
            elif isinstance(actor, discord.Member) and (authorized_roles & {r.id for r in actor.roles}):
                is_authorized = True
        action_text = "added" if added else "removed"
        detail = f"role {role.name} ({role.id}) {action_text} on {member} by {actor} (reliable={reliable})"
        await self._incident(guild.id, "role_guard", actor_id=getattr(actor, "id", None), target_id=member.id, detail=detail)
        if not reliable or is_authorized:
            return
        policy = str(guard.get("policy") or "log_only")
        if policy == "remove" and added and guild.me and role < guild.me.top_role:
            try:
                await member.remove_roles(role, reason="Role Guard: unauthorized assignment removed")
                await self._incident(guild.id, "role_guard_removed", actor_id=actor.id, target_id=member.id, detail=detail)
            except Exception as e:
                await self._incident(guild.id, "role_guard_remove_failed", actor_id=actor.id, target_id=member.id, detail=str(e)[:300])
        if policy in ("notify", "remove") and guard.get("notify_channel_id"):
            ch = guild.get_channel(int(guard["notify_channel_id"]))
            if isinstance(ch, discord.TextChannel):
                embed = discord.Embed(title="🛡️ Role Guard", description=f"Unauthorized role change detected.\n{detail}\nPolicy: `{policy}`", color=0xE74C3C)
                try:
                    await ch.send(embed=embed)
                except Exception:
                    pass

    # ---------- honeypot + bump detection ----------
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.guild is None or message.author is None:
            return
        guild = message.guild
        # Bump success detection: only real Disboard messages count.
        if message.author.id == DISBOARD_ID:
            cfg = await self._cfg(guild.id)
            bump = cfg.get("bump", {})
            if bump.get("enabled"):
                blob = (message.content or "") + " " + " ".join(e.description or "" for e in message.embeds)
                low = blob.lower()
                if "bump" in low and ("done" in low or "2 hours" in low or "see you" in low or "thumbsup" in low or ":+1:" in low):
                    interval = max(30, int(bump.get("interval_minutes") or 120)) * 60
                    async with aiosqlite.connect(DB_PATH) as db:
                        await db.execute(
                            "INSERT INTO bump_state (guild_id, last_ts, reminded_for) VALUES (?, ?, 0) ON CONFLICT(guild_id) DO UPDATE SET last_ts=excluded.last_ts, reminded_for=0",
                            (guild.id, time.time()),
                        )
                        await db.commit()
                    await self._incident(guild.id, "bump_success", target_id=message.author.id, detail=f"next reminder in {interval}s")
            return

        cfg = await self._cfg(guild.id)
        hp = cfg.get("honeypot", {})
        if not hp.get("enabled") or not hp.get("channel_id"):
            return
        if message.channel.id != int(hp["channel_id"]):
            return
        author = message.author
        if getattr(author, "bot", False):
            return
        if hp.get("staff_exempt", True) and isinstance(author, discord.Member):
            if author.guild_permissions.administrator or author.guild_permissions.manage_guild:
                return
        exempt_roles = {int(x) for x in hp.get("exempt_role_ids") or []}
        exempt_users = {int(x) for x in hp.get("exempt_user_ids") or []}
        if isinstance(author, discord.Member) and (exempt_roles & {r.id for r in author.roles}):
            return
        if author.id in exempt_users or author.id == guild.owner_id:
            return
        action = str(hp.get("action") or "log_only")
        test_mode = bool(hp.get("test_mode", False))
        detail = f"message in honeypot #{message.channel.name} by {author} (action={action}, test={test_mode})"
        await self._incident(guild.id, "honeypot", actor_id=author.id, target_id=author.id, detail=detail)
        log_ch = None
        if hp.get("log_channel_id"):
            log_ch = guild.get_channel(int(hp["log_channel_id"]))
        if isinstance(log_ch, discord.TextChannel):
            try:
                await log_ch.send(embed=discord.Embed(title="🍯 Honeypot Triggered", description=detail, color=0xF39C12))
            except Exception:
                pass
        if test_mode or action == "log_only":
            return
        if action in ("delete", "delete_timeout", "delete_ban"):
            try:
                await message.delete()
            except Exception:
                pass
        if action == "delete_timeout" and isinstance(author, discord.Member):
            try:
                from datetime import timedelta
                await author.timeout(timedelta(minutes=5), reason="Honeypot (Automation+)")
            except Exception:
                pass
        if action == "delete_ban" and isinstance(author, discord.Member):
            try:
                await author.ban(reason="Honeypot (Automation+)")
            except Exception:
                pass

    @tasks.loop(seconds=60)
    async def bump_loop(self):
        await self.bot.wait_until_ready()
        try:
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute("CREATE TABLE IF NOT EXISTS bump_state (guild_id INTEGER PRIMARY KEY, last_ts REAL, reminded_for REAL)")
                async with db.execute("SELECT guild_id, last_ts, reminded_for FROM bump_state WHERE last_ts IS NOT NULL") as cur:
                    rows = await cur.fetchall()
            for guild_id, last_ts, reminded_for in rows:
                if reminded_for and abs(reminded_for - last_ts) < 1:
                    continue
                guild = self.bot.get_guild(int(guild_id))
                if guild is None:
                    continue
                cfg = await self._cfg(int(guild_id))
                bump = cfg.get("bump", {})
                if not bump.get("enabled") or not bump.get("channel_id"):
                    continue
                interval = max(30, int(bump.get("interval_minutes") or 120)) * 60
                if time.time() - float(last_ts) < interval:
                    continue
                section = dict(bump); section["enabled"] = True
                if await self._deliver(guild, section, None, "Time to bump the server!", "bump_reminder"):
                    async with aiosqlite.connect(DB_PATH) as db:
                        await db.execute("UPDATE bump_state SET reminded_for=? WHERE guild_id=?", (last_ts, guild_id))
                        await db.commit()
        except Exception:
            pass

    @commands.hybrid_group(name="automationplus", invoke_without_command=True, help="Server automation (events, honeypot, role guard, bump).")
    @commands.has_permissions(manage_guild=True)
    async def automationplus(self, ctx: commands.Context):
        await ctx.send("Use the dashboard **Automation** page to configure these systems, or `automationplus bump test` for a bump reminder test.")

    @automationplus.command(name="bumptest", help="Send a test bump reminder to the configured channel.")
    @commands.has_permissions(manage_guild=True)
    async def automationplus_bumptest(self, ctx: commands.Context):
        cfg = await self._cfg(ctx.guild.id)
        bump = dict(cfg.get("bump", {}))
        if not bump.get("channel_id"):
            return await ctx.reply("No bump reminder channel configured — set it on the dashboard Automation page.")
        bump["enabled"] = True
        ok = await self._deliver(ctx.guild, bump, ctx.author, "Test bump reminder", "bump_test")
        await ctx.reply("✅ Test reminder sent." if ok else "❌ Could not deliver (check channel/permissions).")


async def setup(bot: commands.Bot):
    await bot.add_cog(AutomationPlus(bot))
