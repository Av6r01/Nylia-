# ╔══════════════════════════════════════════════════════════════════╗
# ║                  NYLIA VC Guard Utility Module                   ║
# ╚══════════════════════════════════════════════════════════════════╝

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import aiosqlite
import discord

from utils.config import OWNER_IDS

DB_DIR = Path(__file__).resolve().parents[1] / "db"
DB_DIR.mkdir(parents=True, exist_ok=True)
VC_GUARD_DB = str(DB_DIR / "vc_guard.db")

_guards_cache: Dict[int, Dict[str, Any]] = {}
_grace_tasks: Dict[int, asyncio.Task] = {}


async def init_vc_guard_db() -> None:
    async with aiosqlite.connect(VC_GUARD_DB) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS vc_guard (
                guild_id INTEGER PRIMARY KEY,
                channel_id INTEGER NOT NULL,
                owner_id INTEGER NOT NULL,
                allowed_users TEXT DEFAULT '[]',
                allowed_roles TEXT DEFAULT '[]',
                grace_period INTEGER DEFAULT 60,
                enabled INTEGER DEFAULT 1
            )
            """
        )
        await db.commit()


async def load_all_guards() -> None:
    await init_vc_guard_db()
    async with aiosqlite.connect(VC_GUARD_DB) as db:
        async with db.execute(
            "SELECT guild_id, channel_id, owner_id, allowed_users, allowed_roles, grace_period, enabled "
            "FROM vc_guard WHERE enabled = 1"
        ) as cursor:
            rows = await cursor.fetchall()
            for g_id, c_id, o_id, u_json, r_json, grace, en in rows:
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


async def set_guard(
    client,
    guild_id: int,
    channel_id: int,
    owner_id: int,
    grace_period: int = 60,
    allowed_users: Optional[List[int | str]] = None,
    allowed_roles: Optional[List[int | str]] = None,
    reset_access: bool = True,
) -> Dict[str, Any]:
    await init_vc_guard_db()
    current = _guards_cache.get(guild_id, {})

    if allowed_users is not None:
        users_list = list(dict.fromkeys(str(u) for u in allowed_users))
    elif reset_access:
        users_list = []
    else:
        users_list = list(current.get("allowed_users", []))

    if allowed_roles is not None:
        roles_list = list(dict.fromkeys(str(r) for r in allowed_roles))
    elif reset_access:
        roles_list = []
    else:
        roles_list = list(current.get("allowed_roles", []))

    data: Dict[str, Any] = {
        "guild_id": guild_id,
        "channelId": channel_id,
        "ownerId": owner_id,
        "allowed_users": users_list,
        "allowed_roles": roles_list,
        "grace_period": grace_period,
        "enabled": True,
    }
    _guards_cache[guild_id] = data

    async with aiosqlite.connect(VC_GUARD_DB) as db:
        await db.execute(
            """
            INSERT OR REPLACE INTO vc_guard
                (guild_id, channel_id, owner_id, allowed_users, allowed_roles, grace_period, enabled)
            VALUES (?, ?, ?, ?, ?, ?, 1)
            """,
            (
                guild_id,
                channel_id,
                owner_id,
                json.dumps(users_list),
                json.dumps(roles_list),
                grace_period,
            ),
        )
        await db.commit()
    return data


async def disable_guard(client, guild_id: int) -> None:
    cancel_owner_grace(client, guild_id, "guard_disabled")
    _guards_cache.pop(guild_id, None)
    await init_vc_guard_db()
    async with aiosqlite.connect(VC_GUARD_DB) as db:
        await db.execute(
            "DELETE FROM vc_guard WHERE guild_id = ?",
            (guild_id,),
        )
        await db.commit()


async def allow_target(
    client,
    guild_id: int,
    user_id: Optional[int] = None,
    role_id: Optional[int] = None,
) -> bool:
    guard = _guards_cache.get(guild_id)
    if not guard or not guard.get("enabled"):
        return False
    if user_id is not None:
        uid_str = str(user_id)
        if uid_str not in guard["allowed_users"]:
            guard["allowed_users"].append(uid_str)
    if role_id is not None:
        rid_str = str(role_id)
        if rid_str not in guard["allowed_roles"]:
            guard["allowed_roles"].append(rid_str)

    async with aiosqlite.connect(VC_GUARD_DB) as db:
        await db.execute(
            "UPDATE vc_guard SET allowed_users = ?, allowed_roles = ? WHERE guild_id = ?",
            (json.dumps(guard["allowed_users"]), json.dumps(guard["allowed_roles"]), guild_id),
        )
        await db.commit()
    return True


async def remove_allowed_target(
    client,
    guild_id: int,
    user_id: Optional[int] = None,
    role_id: Optional[int] = None,
) -> bool:
    guard = _guards_cache.get(guild_id)
    if not guard or not guard.get("enabled"):
        return False
    if user_id is not None:
        uid_str = str(user_id)
        if uid_str in guard["allowed_users"]:
            guard["allowed_users"].remove(uid_str)
    if role_id is not None:
        rid_str = str(role_id)
        if rid_str in guard["allowed_roles"]:
            guard["allowed_roles"].remove(rid_str)

    async with aiosqlite.connect(VC_GUARD_DB) as db:
        await db.execute(
            "UPDATE vc_guard SET allowed_users = ?, allowed_roles = ? WHERE guild_id = ?",
            (json.dumps(guard["allowed_users"]), json.dumps(guard["allowed_roles"]), guild_id),
        )
        await db.commit()
    return True


def is_allowed(client, member_id: str, guard: Dict[str, Any], member: discord.Member) -> bool:
    s_member_id = str(member_id)
    if s_member_id == str(guard.get("ownerId")):
        return True
    if int(s_member_id) in OWNER_IDS:
        return True
    if s_member_id in guard.get("allowed_users", []):
        return True
    member_roles = [str(r.id) for r in getattr(member, "roles", [])]
    if any(r_id in guard.get("allowed_roles", []) for r_id in member_roles):
        return True
    return False


def cancel_owner_grace(client, guild_id: int, reason: str = "owner_returned") -> None:
    task = _grace_tasks.pop(guild_id, None)
    if task and not task.done():
        task.cancel()


async def schedule_owner_grace(client, guild_id: int) -> None:
    cancel_owner_grace(client, guild_id, "reschedule")
    guard = get_guard(client, guild_id)
    if not guard:
        return

    grace_seconds = guard.get("grace_period", 60)

    async def _grace_coro() -> None:
        try:
            await asyncio.sleep(grace_seconds)
            guild = client.get_guild(guild_id)
            if guild:
                channel = guild.get_channel(int(guard["channelId"]))
                if channel and channel.permissions_for(guild.me).send_messages:
                    try:
                        await channel.send(
                            f"⏳ **VC Guard Notice:** Owner <@{guard['ownerId']}> did not return within the {grace_seconds}s grace period. "
                            f"VC Guard is now standing down until the owner rejoins."
                        )
                    except discord.HTTPException:
                        pass
        except asyncio.CancelledError:
            pass

    _grace_tasks[guild_id] = asyncio.get_running_loop().create_task(_grace_coro())


async def update_voice_channel_status(client, guild_id: int, channel_id: int) -> None:
    pass


async def server_logger(
    client,
    guild_id: int,
    category: str,
    title: str,
    fields: List[Dict[str, Any]],
    user: Optional[discord.User | discord.Member] = None,
) -> None:
    guild = client.get_guild(guild_id)
    if not guild:
        return
    log_ch_env = os.getenv("VC_LOG_CHANNEL_ID", os.getenv("LOG_CHANNEL_ID", "1396794297386532978"))
    log_ch_id = int(log_ch_env) if log_ch_env.isdigit() else 0
    channel = guild.get_channel(log_ch_id) if log_ch_id else None

    embed = discord.Embed(
        title=title,
        color=0xFF0000,
        timestamp=discord.utils.utcnow(),
    )
    for field in fields:
        embed.add_field(
            name=field["name"],
            value=field["value"],
            inline=field.get("inline", True),
        )
    if user:
        embed.set_thumbnail(url=user.display_avatar.url)

    if channel and channel.permissions_for(guild.me).send_messages:
        try:
            await channel.send(embed=embed)
        except discord.HTTPException:
            pass
