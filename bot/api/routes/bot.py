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

from fastapi import APIRouter, Depends
from api.dependencies import get_bot
from api.schemas import BotInfo, BotStatus
from typing import TYPE_CHECKING
from utils.config import BRAND_NAME


if TYPE_CHECKING:
    from core.nylia import nylia

router = APIRouter()

def _uptime_seconds(bot) -> Optional[int]:
    try:
        up = getattr(bot, "uptime", None)
        return int(up.total_seconds()) if up is not None else None
    except Exception:
        return None


@router.get("/status", response_model=BotStatus, summary="Get bot status", description="Returns real-time health metrics, latency, and scale information.")
async def get_status(bot: "nylia" = Depends(get_bot)):
    """
    Returns the live status of the bot.
    """
    return BotStatus(
        user=str(bot.user),
        id=str(bot.user.id) if bot.user else None,
        latency=bot.latency * 1000,
        guild_count=len(bot.guilds),
        user_count=sum(g.member_count or 0 for g in bot.guilds),
        shards=bot.shard_count,
        avatar_url=str(bot.user.display_avatar.url) if bot.user else None,
        uptime_seconds=_uptime_seconds(bot),
        cog_count=len(bot.cogs or {}),
    )

@router.get("/info", response_model=BotInfo, summary="Get bot info", description="Returns general information about the bot including command count and user reach.")
async def get_bot_info(bot: "nylia" = Depends(get_bot)):
    """
    Get general information about the Discord bot.
    """
    prefix_cmds = len(set(bot.walk_commands()))
    slash_cmds = len(bot.tree.get_commands())
    total_cmds = prefix_cmds + slash_cmds
    return BotInfo(
        name=bot.user.name if bot.user else BRAND_NAME,
        id=str(bot.user.id) if bot.user else None,
        guilds=len(bot.guilds),
        users=sum(g.member_count or 0 for g in bot.guilds),
        commands=total_cmds,
        latency=f"{round(bot.latency * 1000, 2)}ms",
        avatar_url=str(bot.user.display_avatar.url) if bot.user else None,
        cog_count=len(bot.cogs or {}),
        uptime_seconds=_uptime_seconds(bot),
    )


def _check_metadata(cmd) -> tuple[list[str], list[str], bool]:
    """Extract user/bot permissions + owner flag from discord.py checks.

    has_permissions/bot_has_permissions predicates carry a `perms` closure;
    is_owner checks are identifiable by qualname. Checks we cannot introspect
    are simply not listed (never guessed).
    """
    user_perms: list[str] = []
    bot_perms: list[str] = []
    owner_only = False
    for chk in getattr(cmd, "checks", []) or []:
        qual = getattr(chk, "__qualname__", "") or ""
        if "is_owner" in qual:
            owner_only = True
            continue
        perms = None
        closure = getattr(chk, "__closure__", None)
        code = getattr(chk, "__code__", None)
        if closure and code is not None:
            for var, cell in zip(code.co_freevars, closure):
                if var == "perms":
                    try:
                        perms = cell.cell_contents
                    except Exception:
                        perms = None
        if isinstance(perms, dict):
            names = sorted(k for k, v in perms.items() if v)
            if qual.startswith("bot_has_permissions"):
                bot_perms = names
            elif qual.startswith("has_permissions"):
                user_perms = names
    return user_perms, bot_perms, owner_only


def _usage_params(cmd) -> list[dict]:
    """Derive argument metadata from the callback signature + clean_params."""
    import inspect as _inspect

    params: list[dict] = []
    clean = {}
    try:
        clean = dict(cmd.clean_params or {})
    except Exception:
        clean = {}
    try:
        sig = _inspect.signature(cmd.callback)
    except (TypeError, ValueError):
        sig = None
    for pname, annotation in clean.items():
        if pname in ("ctx", "self", "interaction"):
            continue
        required = True
        ptype = "string"
        if sig is not None and pname in sig.parameters:
            p = sig.parameters[pname]
            required = p.default is _inspect.Parameter.empty and p.kind not in (
                _inspect.Parameter.VAR_POSITIONAL, _inspect.Parameter.VAR_KEYWORD,
            )
            if p.kind == _inspect.Parameter.VAR_POSITIONAL:
                ptype = "text..."
            elif annotation is not None and hasattr(annotation, "__name__"):
                ptype = annotation.__name__
        params.append({"name": pname, "type": ptype, "required": required})
    return params


def _usage_string(prefix: str, qualified: str, params: list[dict]) -> str:
    parts = [prefix + qualified]
    for p in params:
        parts.append(f"<{p['name']}>" if p["required"] else f"[{p['name']}]")
    return " ".join(parts)


def build_command_registry(bot) -> dict:
    """Centralized, deduplicated registry of every live command.

    Single source of truth for the website Command Explorer and owner
    dashboard: prefix/hybrid commands from walk_commands() plus slash-only
    app commands from tree.walk_commands() that have no prefix counterpart.
    """
    from discord.ext import commands as dcommands

    tree_walk = list(bot.tree.walk_commands())
    tree_qualified = {c.qualified_name.lower() for c in tree_walk}
    tree_top = {c.name.lower() for c in bot.tree.get_commands()}

    items: list[dict] = []
    seen: set[str] = set()
    duplicates: list[str] = []

    for cmd in sorted(bot.walk_commands(), key=lambda c: c.qualified_name.lower()):
        q = cmd.qualified_name
        key = q.lower()
        if key in seen:
            duplicates.append(q)
            continue
        seen.add(key)
        is_hybrid = isinstance(cmd, dcommands.HybridCommand)
        is_hybrid_group = isinstance(cmd, dcommands.HybridGroup)
        is_group = isinstance(cmd, (dcommands.Group, dcommands.HybridGroup))
        slash_available = is_hybrid or is_hybrid_group or key in tree_qualified
        user_perms, bot_perms, owner_only = _check_metadata(cmd)
        params = _usage_params(cmd)
        cog_name = cmd.cog_name or "General"
        cd = cmd.cooldown
        cooldown = (
            {
                "rate": cd.rate,
                "per_seconds": cd.per,
                "bucket": str(getattr(cd, "type", getattr(cd, "_type", "default"))),
            }
            if cd is not None else None
        )
        subcommands = (
            sorted(c.qualified_name for c in cmd.commands) if is_group else []
        )
        items.append({
            "id": q.lower().replace(" ", "."),
            "name": cmd.name,
            "qualified_name": q,
            "category": cog_name,
            "module": cog_name,
            "cog": cog_name,
            "command_type": (
                "hybrid_group" if is_hybrid_group else
                "hybrid" if is_hybrid else
                "prefix_group" if is_group else "prefix"
            ),
            "prefix_available": True,
            "slash_available": slash_available,
            "aliases": list(cmd.aliases or []),
            "description": " ".join((cmd.short_doc or cmd.help or "").split())[:300],
            "usage_prefix": _usage_string(">", q, params),
            "usage_slash": _usage_string("/", q, params) if slash_available else None,
            "parameters": params,
            "permissions": user_perms,
            "bot_permissions": bot_perms,
            "owner_only": owner_only,
            "cooldown": cooldown,
            "parent_command": cmd.parent.qualified_name if getattr(cmd, "parent", None) else None,
            "subcommands": subcommands,
            "is_subcommand": cmd.parent is not None,
            "is_slash": slash_available,
            "hidden": bool(cmd.hidden),
            "enabled": not bool(cmd.hidden),
            "examples": [_usage_string(">", q, params)],
            "related": [],
        })

    # Slash-only app commands (e.g. /help) with no prefix counterpart.
    for tc in tree_walk:
        q = tc.qualified_name
        key = q.lower()
        if key in seen:
            continue
        seen.add(key)
        params = []
        try:
            for p in (tc.parameters or []):
                params.append({
                    "name": p.name,
                    "type": p.type.name if hasattr(p.type, "name") else "string",
                    "required": bool(p.required),
                })
        except Exception:
            params = []
        parent = getattr(tc, "parent", None)
        items.append({
            "id": q.lower().replace(" ", "."),
            "name": tc.name,
            "qualified_name": q,
            "category": "Utility" if tc.name.lower() == "help" else "General",
            "module": "General",
            "cog": None,
            "command_type": "slash_group" if hasattr(tc, "commands") and getattr(tc, "commands", None) else "slash",
            "prefix_available": False,
            "slash_available": True,
            "aliases": [],
            "description": " ".join((tc.description or "").split())[:300],
            "usage_prefix": None,
            "usage_slash": _usage_string("/", q, params),
            "parameters": params,
            "permissions": [],
            "bot_permissions": [],
            "owner_only": False,
            "cooldown": None,
            "parent_command": parent.qualified_name if parent else None,
            "subcommands": sorted(c.qualified_name for c in getattr(tc, "commands", []) or []),
            "is_subcommand": parent is not None,
            "is_slash": True,
            "hidden": bool(getattr(tc, "default_member_permissions", None) and False),
            "enabled": True,
            "examples": [_usage_string("/", q, params)],
            "related": [],
        })

    # Related commands: same cog, top-level only.
    by_cog: dict[str, list[dict]] = {}
    for it in items:
        if not it["is_subcommand"]:
            by_cog.setdefault(it["cog"] or it["category"], []).append(it)
    for it in items:
        siblings = by_cog.get(it["cog"] or it["category"], [])
        it["related"] = [s["qualified_name"] for s in siblings if s is not it][:5]

    categories: dict[str, int] = {}
    for it in items:
        categories[it["category"]] = categories.get(it["category"], 0) + 1

    cogs = []
    for cog_name, cog in sorted((bot.cogs or {}).items()):
        cog_cmds = [c.qualified_name for c in cog.walk_commands()]
        cogs.append({
            "name": cog_name,
            "command_count": len(set(cog_cmds)),
            "commands": sorted(set(cog_cmds)),
        })

    counts = {
        "total_unique": len(items),
        "prefix": sum(1 for i in items if i["prefix_available"]),
        "slash_available": sum(1 for i in items if i["slash_available"]),
        "slash_top_level": len(tree_top),
        "hybrid": sum(1 for i in items if i["command_type"] in ("hybrid", "hybrid_group")),
        "prefix_only": sum(1 for i in items if i["prefix_available"] and not i["slash_available"]),
        "slash_only": sum(1 for i in items if i["slash_available"] and not i["prefix_available"]),
        "subcommands": sum(1 for i in items if i["is_subcommand"]),
        "aliases": sum(len(i["aliases"]) for i in items),
        "hidden": sum(1 for i in items if i["hidden"]),
        "owner_only": sum(1 for i in items if i["owner_only"]),
        "cogs": len(cogs),
        "duplicates_skipped": len(duplicates),
    }
    return {
        "total": len(items),
        "slash_count": len(tree_top),
        "counts": counts,
        "scope_policy": {
            "canonical_scope": "global",
            "guild_only_overflow": ["snipe"],
            "global_top_level": len(tree_top),
            "local_duplicates": duplicates,
            "note": "Guild copies of global commands are deleted by the authoritative sync controller (utils/slash_sync.py); see releases/NYLIA-SLASH-COMMAND-DEDUPLICATION-REPORT.md",
        },
        "categories": dict(sorted(categories.items())),
        "cogs": cogs,
        "commands": items,
    }


import time as _time

_REGISTRY_CACHE: dict = {"ts": 0.0, "data": None}
_REGISTRY_TTL = 30.0


@router.get("/commands", summary="List all live bot commands", description="Returns every loaded command and subcommand grouped by category.")
async def get_commands(bot: "nylia" = Depends(get_bot)):
    import json as _json
    from fastapi.responses import Response

    now = _time.monotonic()
    payload: bytes | None = _REGISTRY_CACHE.get("bytes")
    if payload is None or now - float(_REGISTRY_CACHE.get("ts", 0)) > _REGISTRY_TTL:
        data = build_command_registry(bot)
        payload = _json.dumps(data, separators=(",", ":")).encode("utf-8")
        _REGISTRY_CACHE["data"] = data
        _REGISTRY_CACHE["bytes"] = payload
        _REGISTRY_CACHE["ts"] = now
    return Response(content=payload, media_type="application/json", headers={"Cache-Control": "public, max-age=30"})


@router.get("/servers", summary="Public server list", description="Returns a summary of servers where Nylia is active.")
async def get_servers(bot: "nylia" = Depends(get_bot)):
    guilds = sorted(bot.guilds, key=lambda g: g.member_count or 0, reverse=True)
    return {
        "total": len(guilds),
        "servers": [
            {
                "id": str(g.id),
                "name": g.name,
                "members": g.member_count or 0,
                "boosts": g.premium_subscription_count or 0,
                "boost_level": g.premium_tier,
                "icon_url": str(g.icon.url) if g.icon else None,
            }
            for g in guilds[:50]
        ],
    }
