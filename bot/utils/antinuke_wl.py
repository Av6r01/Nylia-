# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█░░░█░█░█░█░█░▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
# ║   ░▀▀▀░▀▀▀░▀▀░░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
# ║                                                                  ║
# ║            © 2026 NYLIA Devs — All Rights Reserved              ║
# ║                                                                  ║
# ║   discord  ──  https://discord.gg/TWtY6JDnVr                      ║
# ║   youtube  ──  https://youtube.com/@NYLIADevs                   ║
# ║   github   ──  https://github.com/RayExo                        ║
# ║                                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

"""
Central Anti-Nuke whitelist utilities.

Provides:
- The canonical registry of all 25 whitelisted permissions.
- Idempotent schema migration for `whitelisted_users` (25 permission
  columns) and the `whitelisted_roles` table (identical columns) in
  db/anti.db, preserving all existing data.
- `is_whitelisted()` — used by every Antinuke cog. Checks the user
  whitelist first, then falls back to whitelisted roles.
"""

from pathlib import Path
from typing import List, Optional, Set, Union

import asyncio

import aiosqlite
import discord

DB_PATH = Path(__file__).resolve().parents[1] / "db" / "anti.db"
USERS_TABLE = "whitelisted_users"
ROLES_TABLE = "whitelisted_roles"

# ══════════════════ Canonical 25-permission registry ══════════════════
#
# Each entry is a single database column shared by whitelisted_users
# and whitelisted_roles. The order below is the canonical ordering used
# by the bot commands, the REST API and the dashboard.

WHITELIST_PERMISSIONS: dict = {
    # ── Core destructive actions ──
    "ban":      ("Ban", "Ban members"),
    "unban":    ("Unban", "Unban banned members"),
    "kick":     ("Kick", "Kick members"),
    "prune":    ("Prune", "Mass prune / delete member punishments"),
    "botadd":   ("Bot Add", "Add dangerous bots to the server"),
    # ── Server & members ──
    "serverup": ("Server Update", "Edit guild icon, name, vanity URL, etc"),
    "memup":    ("Member Update", "Edit members (nickname, roles)"),
    # ── Channels ──
    "chcr":     ("Channel Create", "Create channels"),
    "chdl":     ("Channel Delete", "Delete channels"),
    "chup":     ("Channel Update", "Update channels"),
    # ── Roles ──
    "rlcr":     ("Role Create", "Create roles"),
    "rlup":     ("Role Update", "Update roles"),
    "rldl":     ("Role Delete", "Delete roles"),
    # ── Mentions ──
    "meneve":   ("Mention Everyone", "Mention @everyone / @here"),
    # ── Webhooks ──
    "whcr":     ("Webhook Create", "Create webhooks"),
    "whdl":     ("Webhook Delete", "Delete webhooks"),
    "whup":     ("Webhook Update", "Update webhooks"),
    # ── Integrations ──
    "intcr":    ("Integration Create", "Create integrations/apps"),
    "intdl":    ("Integration Delete", "Delete integrations/apps"),
    # ── Emojis ──
    "emocr":    ("Emoji Create", "Create emojis"),
    "emodl":    ("Emoji Delete", "Delete emojis"),
    "emoup":    ("Emoji Update", "Update emojis"),
    # ── Stickers ──
    "stickcr":  ("Sticker Create", "Create stickers"),
    "stickdl":  ("Sticker Delete", "Delete stickers"),
    "stickup":  ("Sticker Update", "Update stickers"),
}

WHITELIST_COLUMNS: List[str] = list(WHITELIST_PERMISSIONS.keys())
ALL_PERMISSIONS: Set[str] = set(WHITELIST_COLUMNS)

# Legacy Defence columns that were folded into finer-grained ones.
_LEGACY_MIGRATIONS: dict = {
    "mngweb":   ["whcr", "whdl", "whup", "intcr", "intdl"],
    "mngstemo": ["emocr", "emodl", "emoup", "stickcr", "stickdl", "stickup"],
}

SCHEMA_READY = False
_SCHEMA_LOCK = asyncio.Lock()


def validate_column(column: str) -> str:
    """Raise ValueError unless *column* is a known whitelist permission."""
    if column not in ALL_PERMISSIONS:
        raise ValueError(f"Unknown antinuke whitelist permission: {column!r}")
    return column


async def ensure_whitelist_schema() -> None:
    """
    Idempotently prepare both whitelist tables in db/anti.db:

    - Add any of the 25 permission columns that are missing from
      `whitelisted_users` (existing rows keep their data).
    - One-time migration: carry legacy `mngweb` / `mngstemo` values into
      the new finer-grained columns.
    - Create `whitelisted_roles` with the identical column layout.
    """
    global SCHEMA_READY
    if SCHEMA_READY:
        return

    async with _SCHEMA_LOCK:
        if SCHEMA_READY:
            return
        await _ensure_tables()
        SCHEMA_READY = True


async def _ensure_tables() -> None:
    pk = {"whitelisted_users": "user_id", "whitelisted_roles": "role_id"}

    async with aiosqlite.connect(DB_PATH) as db:
        for table in (USERS_TABLE, ROLES_TABLE):
            name = pk[table]
            await db.execute(
                f"CREATE TABLE IF NOT EXISTS {table} ("
                f"guild_id INTEGER, {name} INTEGER, "
                + ", ".join(f"{c} BOOLEAN DEFAULT FALSE" for c in WHITELIST_COLUMNS)
                + f", PRIMARY KEY (guild_id, {name}))"
            )
            await db.commit()

            async with db.execute(f"PRAGMA table_info({table})") as cursor:
                present = {row[1].lower() for row in (await cursor.fetchall())}

            # The registry columns.
            for column in WHITELIST_COLUMNS:
                if column not in present:
                    await db.execute(
                        f"ALTER TABLE {table} ADD COLUMN {column} BOOLEAN DEFAULT FALSE"
                    )
            await db.commit()

            # One-time copy of the legacy grouped columns into the new
            # fine-grained ones so no existing whitelists lose coverage.
            for legacy, targets in _LEGACY_MIGRATIONS.items():
                if legacy in present:
                    for target in targets:
                        if target in WHITELIST_COLUMNS:
                            await db.execute(
                                f"UPDATE {table} SET {target} = COALESCE({legacy}, {target}) "
                                f"WHERE COALESCE({legacy}, 0) = 1"
                            )
                    await db.commit()


async def _member_roles(
    guild: discord.Guild, user: discord.abc.User
) -> list:
    """Role IDs of *user* in *guild* (only when they are actually a member)."""
    if isinstance(user, discord.Member):
        if user.guild is not None and user.guild.id == guild.id:
            return [r.id for r in user.roles]
        user = discord.Object(id=user.id)
    member = guild.get_member(user.id)
    if member is None:
        try:
            member = await guild.fetch_member(user.id)
        except (discord.HTTPException, discord.Forbidden, discord.NotFound):
            return []
    return [r.id for r in member.roles]


async def is_whitelisted(
    guild: Union[discord.Guild, int],
    user: Union[discord.abc.User, int],
    permission: str,
) -> bool:
    """
    True when *user* bypasses the anti-nuke punishment for *permission*.

    Order of checks:
    1. Direct user whitelist row (`whitelisted_users`).
    2. Any of the member's roles whitelisted for that permission
       (`whitelisted_roles`).

    Unknown permissions return False (safe default — never bypass).
    """
    global SCHEMA_READY
    if permission not in ALL_PERMISSIONS:
        return False
    if not SCHEMA_READY:
        await ensure_whitelist_schema()

    guild_id = guild.id if isinstance(guild, discord.Guild) else guild
    user_id = user.id if isinstance(user, discord.abc.User) else user

    async with aiosqlite.connect(DB_PATH) as db:
        # 1) Direct user whitelist.
        async with db.execute(
            f"SELECT {permission} FROM {USERS_TABLE} "
            f"WHERE guild_id = ? AND user_id = ?",
            (guild_id, user_id),
        ) as cursor:
            row = await cursor.fetchone()
        if row and row[0]:
            return True

        # 2) Role whitelist fallback.
        role_ids: list = []
        if isinstance(guild, discord.Guild):
            role_ids = await _member_roles(guild, user)
        if role_ids:
            placeholders = ", ".join("?" * len(role_ids))
            async with db.execute(
                f"SELECT {permission} FROM {ROLES_TABLE} "
                f"WHERE guild_id = ? AND role_id IN ({placeholders}) AND {permission} = 1",
                (guild_id, *role_ids),
            ) as cursor:
                hint = await cursor.fetchone()
            if hint:
                return True

    return False
