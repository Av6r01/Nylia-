# ╔══════════════════════════════════════════════════════════════════╗
# ║                  NYLIA VC Guard Utility Module                   ║
# ╚══════════════════════════════════════════════════════════════════╝

from __future__ import annotations
import os
import json
import asyncio
import time
from typing import Optional, Dict, Any, List
from pathlib import Path
import aiosqlite
import discord
from utils.config import OWNER_IDS
from utils.cv2 import CV2Embed

DB_DIR = Path(__file__).resolve().parents[1] / "db"
DB_DIR.mkdir(parents=True, exist_ok=True)
VC_GUARD_DB = str(DB_DIR / "vc_guard.db")

_guards_cache: Dict[int, Dict[str, Any]] = {}
_grace_tasks: Dict[int, asyncio.Task] = {}
_notice_cooldown: Dict[str, float] = {}

async def init_vc_guard_db():
    async with aiosqlite.connect(VC_GUARD_DB) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS vc_guard (
                guild_id INTEGER PRIMARY KEY,
                channel_id INTEGER NOT NULL,
                owner_id INTEGER NOT NULL,
                allowed_users TEXT DEFAULT '[]',
                allowed_roles TEXT DEFAULT '[]',
                grace_period INTEGER DEFAULT 60,
                enabled INTEGER DEFAULT 1
            )
        """)
        await db.commit()

async def load_all_guards():
    await init_vc_guard_db()
    async with aiosqlite.connect(VC_GUARD_DB) as db:
        async with db.execute("SELECT guild_id, channel_id, owner_id, allowed_users, allowed_roles, grace_period, enabled FROM vc_guard WHERE enabled = 1") as cursor:
            rows = await cursor.fetchall()
            for row in rows:
                g_id, c_id, o_id, u_json, r_json, grace, en = row
                try:
                    users = json.loads(u_json) if u_json else []
                except Exception:
                    users = []
                try:
                    roles = json.loads(r_json) if r_json else []
                except Exception:
                    roles = []
                _guards_cache[g_id] = {
                    "guild_id": g_id,
                    "channelId": c_id,
                    "ownerId": o_id,
                    "allowed_users": [str(u) for u in users],
                    "allowed_roles": [str(r) for r in roles],
                    "grace_period": grace or 60,
                    "enabled": bool(en),
                }

def get_guard(client, guild_id: int) -> Optional[Dict[str, Any]]:
    guard = _guards_cache.get(guild_id)
    if guard and guard.get("enabled"):
        return guard
    return None

async def set_guard(client, guild_id: int, channel_id: int, owner_id: int, grace_period: int = 60) -> Dict[str, Any]:
    await init_vc_guard_db()
    current = _guards_cache.get(guild_id, {})
    allowed_users = current.get("allowed_users", [])
    allowed_roles = current.get("allowed_roles", [])
    
    data = {
        "guild_id": guild_id,
        "channelId": channel_id,
        "ownerId": owner_id,
        "allowed_users": allowed_users,
        "allowed_roles": allowed_roles,
        "grace_period": grace_period,
        "enabled": True,
    }
    _guards_cache[guild_id] = data

    async with aiosqlite.connect(VC_GUARD_DB) as db:
        await db.execute("""
            INSERT OR REPLACE INTO vc_guard (guild_id, channel_id, owner_id, allowed_users, allowed_roles, grace_period, enabled)
            VALUES (?, ?, ?, ?, ?, ?, 1)
        """, (guild_id, channel_id, owner_id, json.dumps(allowed_users), json.dumps(allowed_roles), grace_period))
        await db.commit()
    return data

async def disable_guard(client, guild_id: int):
    cancel_owner_grace(client, guild_id, "guard_disabled")
    if guild_id in _guards_cache:
        _guards_cache[guild_id]["enabled"] = False
    async with aiosqlite.connect(VC_GUARD_DB) as db:
        await db.execute("UPDATE vc_guard SET enabled = 0 WHERE guild_id = ?", (guild_id,))
        await db.commit()

async def allow_target(client, guild_id: int, user_id: Optional[int] = None, role_id: Optional[int] = None):
    guard = _guards_cache.get(guild_id)
    if not guard:
        return False
    if user_id:
        uid_str = str(user_id)
        if uid_str not in guard["allowed_users"]:
            guard["allowed_users"].append(uid_str)
    if role_id:
        rid_str = str(role_id)
        if rid_str not in guard["allowed_roles"]:
            guard["allowed_roles"].append(rid_str)
            
    async with aiosqlite.connect(VC_GUARD_DB) as db:
        await db.execute("""
            UPDATE vc_guard SET allowed_users = ?, allowed_roles = ? WHERE guild_id = ?
        """, (json.dumps(guard["allowed_users"]), json.dumps(guard["allowed_roles"]), guild_id))
        await db.commit()
    return True

async def remove_allowed_target(client, guild_id: int, user_id: Optional[int] = None, role_id: Optional[int] = None):
    guard = _guards_cache.get(guild_id)
    if not guard:
        return False
    if user_id:
        uid_str = str(user_id)
        if uid_str in guard["allowed_users"]:
            guard["allowed_users"].remove(uid_str)
    if role_id:
        rid_str = str(role_id)
        if rid_str in guard["allowed_roles"]:
            guard["allowed_roles"].remove(rid_str)

    async with aiosqlite.connect(VC_GUARD_DB) as db:
        await db.execute("""
            UPDATE vc_guard SET allowed_users = ?, allowed_roles = ? WHERE guild_id = ?
        """, (json.dumps(guard["allowed_users"]), json.dumps(guard["allowed_roles"]), guild_id))
        await db.commit()
    return True

def is_allowed(client, member_id: str, guard: Dict[str, Any], member: discord.Member) -> bool:
    s_member_id = str(member_id)
    if s_member_id == str(guard.get("ownerId")):
        return True
    if int(s_member_id) in OWNER_IDS:
        return True
    if getattr(member, "guild_permissions", None) and member.guild_permissions.administrator:
        return True
    if getattr(member, "guild", None) and member.guild.owner_id == int(s_member_id):
        return True
    if s_member_id in guard.get("allowed_users", []):
        return True
    member_roles = [str(r.id) for r in getattr(member, "roles", [])]
    if any(r_id in guard.get("allowed_roles", []) for r_id in member_roles):
        return True
    return False

def cancel_owner_grace(client, guild_id: int, reason: str = "owner_returned"):
    task = _grace_tasks.pop(guild_id, None)
    if task and not task.done():
        task.cancel()

async def schedule_owner_grace(client, guild_id: int):
    cancel_owner_grace(client, guild_id, "reschedule")
    guard = get_guard(client, guild_id)
    if not guard:
        return

    grace_seconds = guard.get("grace_period", 60)

    async def _grace_coro():
        try:
            await asyncio.sleep(grace_seconds)
            # When grace period ends and owner hasn't returned
            guild = client.get_guild(guild_id)
            if guild:
                channel = guild.get_channel(int(guard["channelId"]))
                if channel and channel.permissions_for(guild.me).send_messages:
                    await channel.send(
                        f"⏳ **VC Guard Notice:** Owner <@{guard['ownerId']}> did not return within the {grace_seconds}s grace period. "
                        f"VC Guard is now standing down until the owner rejoins."
                    ).catch(lambda: None)
        except asyncio.CancelledError:
            pass

    _grace_tasks[guild_id] = client.loop.create_task(_grace_coro())

async def update_voice_channel_status(client, guild_id: int, channel_id: int):
    # Safe no-op or status sync
    pass

async def server_logger(client, guild_id: int, category: str, title: str, fields: List[Dict[str, Any]], user: Optional[discord.User] = None):
    guild = client.get_guild(guild_id)
    if not guild:
        return
    log_ch_env = os.getenv("VC_LOG_CHANNEL_ID", os.getenv("LOG_CHANNEL_ID", "1396794297386532978"))
    log_ch_id = int(log_ch_env) if log_ch_env.isdigit() else 0
    channel = guild.get_channel(log_ch_id) if log_ch_id else None
    
    embed = discord.Embed(
        title=title,
        color=0xFF0000,
        timestamp=discord.utils.utcnow()
    )
    for field in fields:
        embed.add_field(name=field["name"], value=field["value"], inline=field.get("inline", True))
    if user:
        embed.set_thumbnail(url=user.display_avatar.url)
    
    if channel and channel.permissions_for(guild.me).send_messages:
        try:
            await channel.send(embed=embed)
        except Exception:
            pass

