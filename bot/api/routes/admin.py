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

from fastapi import APIRouter, Depends, HTTPException, Request
from api.dependencies import get_bot, owner_ids
from api.schemas import AdminStats, AdminNodeStatus, AdminConfig, AdminConfigUpdate
from typing import TYPE_CHECKING, List
import os
import aiosqlite

if TYPE_CHECKING:
    from core.nylia import nylia

router = APIRouter()

CONFIG_DB = "db/admin_config.db"

async def init_db():
    async with aiosqlite.connect(CONFIG_DB) as db:
        await db.execute("CREATE TABLE IF NOT EXISTS config (key TEXT PRIMARY KEY, value TEXT)")
        await db.execute(
            "CREATE TABLE IF NOT EXISTS audit_log (id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "actor_id TEXT, action TEXT, detail TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, "
            "guild_id TEXT, module TEXT, result TEXT)"
        )
        async with db.execute("PRAGMA table_info(audit_log)") as cur:
            cols = {row[1] for row in await cur.fetchall()}
        for col in ("guild_id", "module", "result"):
            if col not in cols:
                await db.execute(f"ALTER TABLE audit_log ADD COLUMN {col} TEXT")
        for col, ddl in (
            ("scope", "ALTER TABLE audit_log ADD COLUMN scope TEXT DEFAULT 'guild'"),
            ("target_id", "ALTER TABLE audit_log ADD COLUMN target_id TEXT"),
            ("metadata", "ALTER TABLE audit_log ADD COLUMN metadata TEXT"),
        ):
            if col not in cols:
                await db.execute(ddl)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_audit_guild ON audit_log (guild_id, created_at)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_audit_scope ON audit_log (scope, created_at)")
        await db.commit()
        # Default values
        await db.execute("INSERT OR IGNORE INTO config (key, value) VALUES ('maintenance_mode', 'false')")
        await db.execute("INSERT OR IGNORE INTO config (key, value) VALUES ('global_notification', '')")
        await db.commit()

import psutil
import time

@router.get("/stats", response_model=AdminStats)
async def get_admin_stats(bot: "nylia" = Depends(get_bot)):
    # Calculate DB size and shard info
    total_size: float = 0.0
    db_count = 0
    db_dir = "db"
    if os.path.exists(db_dir):
        for f in os.listdir(db_dir):
            if f.endswith(".db"):
                total_size += float(os.path.getsize(os.path.join(db_dir, f)))
                db_count += 1
    
    mb_size = total_size / (1024 * 1024)
    db_size_str = f"{mb_size:.2f} MB"
    if mb_size > 1024:
        db_size_str = f"{(mb_size / 1024):.2f} GB"

    # System Metrics
    process = psutil.Process(os.getpid())
    # Use a non-blocking interval check or global state for CPU
    cpu_usage = psutil.cpu_percent() 
    ram_raw = process.memory_info().rss
    ram_mb = ram_raw / (1024 * 1024)
    
    total_commands = len(bot.commands)
    loaded_cogs = len(bot.cogs or {})

    # Node Healths
    nodes = [
        AdminNodeStatus(
            name="Primary API Cluster", 
            status="Healthy", 
            load=f"CPU: {cpu_usage}% | RAM: {ram_mb:.1f}MB", 
            icon="Globe"
        ),
        AdminNodeStatus(
            name="Database Shards", 
            status="Healthy" if db_count > 0 else "Warning", 
            load=f"{db_count} SQLite DBs | {db_size_str}", 
            icon="Database"
        ),
        AdminNodeStatus(
            name="Bot Microservices", 
            status="Healthy" if bot.is_ready() else "Booting", 
            load=f"{loaded_cogs} Modules", 
            icon="Cpu"
        ),
        AdminNodeStatus(
            name="Auth Sockets", 
            status="Healthy", 
            load=f"Shard: {bot.shard_count} | Latency: {round(bot.latency * 1000)}ms", 
            icon="Lock"
        )
    ]

    total_members = sum(g.member_count or 0 for g in bot.guilds)

    return AdminStats(
        total_users=str(total_members),
        active_servers=str(len(bot.guilds)),
        api_latency=f"{round(bot.latency * 1000, 2)}ms",
        db_size=db_size_str,
        nodes=nodes
    )

@router.get("/config", response_model=AdminConfig)
async def get_admin_config():
    await init_db()
    async with aiosqlite.connect(CONFIG_DB) as db:
        async with db.execute("SELECT value FROM config WHERE key = 'maintenance_mode'") as cursor:
            mm = await cursor.fetchone()
        async with db.execute("SELECT value FROM config WHERE key = 'global_notification'") as cursor:
            gn = await cursor.fetchone()
            
    return AdminConfig(
        maintenance_mode=mm[0].lower() == 'true' if mm else False,
        global_notification=gn[0] if gn else None
    )

@router.patch("/config")
async def patch_admin_config(data: AdminConfigUpdate, request: Request):
    await init_db()
    async with aiosqlite.connect(CONFIG_DB) as db:
        if data.maintenance_mode is not None:
            await db.execute("UPDATE config SET value = ? WHERE key = 'maintenance_mode'", (str(data.maintenance_mode).lower(),))
        if data.global_notification is not None:
            await db.execute("UPDATE config SET value = ? WHERE key = 'global_notification'", (data.global_notification,))
        actor = getattr(request.state, "auth_user_id", None) or getattr(request.state, "auth_type", "server")
        detail = f"maintenance_mode={data.maintenance_mode} notification_set={data.global_notification is not None}"
        await db.execute(
            "INSERT INTO audit_log (actor_id, action, detail) VALUES (?, 'admin_config_patch', ?)",
            (str(actor), detail),
        )
        await db.commit()
    return {"status": "success"}


def _guild_row(g) -> dict:
    return {
        "id": str(g.id),
        "name": g.name,
        "icon_url": str(g.icon.url) if getattr(g, "icon", None) else None,
        "owner_id": str(g.owner_id) if getattr(g, "owner_id", None) else None,
        "members": g.member_count or 0,
        "channels": len(getattr(g, "channels", []) or []),
        "roles": len(getattr(g, "roles", []) or []),
        "boosts": g.premium_subscription_count or 0,
        "locale": getattr(g, "preferred_locale", None) and str(g.preferred_locale),
        "bot_permissions": str(g.me.guild_permissions.value) if getattr(g, "me", None) else None,
    }


@router.get("/owner/guilds", summary="Owner: all bot-installed guilds")
async def get_owner_guilds(bot: "nylia" = Depends(get_bot)):
    """Global guild inventory for the authorized owner (admin-gated upstream)."""
    guilds = sorted(bot.guilds, key=lambda g: g.member_count or 0, reverse=True)
    return {
        "total": len(guilds),
        "owner_ids_configured": len(owner_ids()),
        "guilds": [_guild_row(g) for g in guilds],
    }


@router.get("/owner/overview", summary="Owner: global bot overview")
async def get_owner_overview(bot: "nylia" = Depends(get_bot)):
    up = getattr(bot, "uptime", None)
    return {
        "bot": {
            "name": bot.user.name if bot.user else None,
            "id": str(bot.user.id) if bot.user else None,
            "avatar_url": str(bot.user.display_avatar.url) if bot.user else None,
            "latency_ms": round(bot.latency * 1000, 2) if bot.latency == bot.latency else None,
            "uptime_seconds": int(up.total_seconds()) if up is not None else None,
            "guild_count": len(bot.guilds),
            "user_count": sum(g.member_count or 0 for g in bot.guilds),
            "cog_count": len(bot.cogs or {}),
            "prefix_command_count": len(list(bot.walk_commands())),
            "slash_top_level_count": len(bot.tree.get_commands()),
        },
        "guilds": [_guild_row(g) for g in sorted(bot.guilds, key=lambda g: g.member_count or 0, reverse=True)],
        "cogs": sorted((bot.cogs or {}).keys()),
    }


@router.get("/owner/audit", summary="Owner: global bot-wide audit log (all guilds + system events)")
async def get_owner_audit(
    guild_id: str | None = None,
    actor_id: str | None = None,
    module: str | None = None,
    scope: str | None = None,
    limit: int = 100,
    offset: int = 0,
):
    await init_db()
    limit = max(1, min(limit, 500))
    offset = max(0, offset)
    clauses, params = [], []
    if guild_id:
        clauses.append("guild_id = ?"); params.append(str(guild_id))
    if actor_id:
        clauses.append("actor_id = ?"); params.append(str(actor_id))
    if module:
        clauses.append("module = ?"); params.append(module)
    if scope:
        clauses.append("scope = ?"); params.append(scope)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    async with aiosqlite.connect(CONFIG_DB) as db:
        async with db.execute(
            f"SELECT actor_id, action, detail, created_at, guild_id, module, result, scope, target_id, metadata FROM audit_log {where} ORDER BY id DESC LIMIT ? OFFSET ?",
            (*params, limit, offset),
        ) as cursor:
            rows = await cursor.fetchall()
        async with db.execute(f"SELECT COUNT(*) FROM audit_log {where}", params) as cursor:
            total = (await cursor.fetchone())[0]
    return {
        "total": total,
        "entries": [
            {
                "actor_id": r[0], "action": r[1], "detail": r[2], "created_at": r[3],
                "guild_id": r[4], "module": r[5], "result": r[6],
                "scope": r[7] or ("guild" if r[4] else "global"),
                "target_id": r[8], "metadata": r[9],
            }
            for r in rows
        ],
    }
