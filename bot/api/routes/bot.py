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
        shards=bot.shard_count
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
        latency=f"{round(bot.latency * 1000, 2)}ms"
    )


@router.get("/commands", summary="List all live bot commands", description="Returns every loaded command and subcommand grouped by category.")
async def get_commands(bot: "nylia" = Depends(get_bot)):
    from discord.ext import commands as dcommands

    items = []
    seen = set()
    slash_names = {c.name.lower() for c in bot.tree.get_commands()}
    for cmd in sorted(bot.walk_commands(), key=lambda c: c.qualified_name):
        if cmd.hidden:
            continue
        q = cmd.qualified_name
        if q in seen:
            continue
        seen.add(q)
        items.append({
            "name": q,
            "category": cmd.cog_name or "General",
            "description": (cmd.short_doc or cmd.help or f"Run the {q} command.").strip().split("\n")[0][:140],
            "aliases": list(cmd.aliases or []),
            "is_subcommand": cmd.parent is not None,
            "is_slash": (
                isinstance(cmd, (dcommands.HybridCommand, dcommands.HybridGroup))
                or cmd.name.lower() in slash_names
            ),
        })
    return {
        "total": len(items),
        "slash_count": len(slash_names),
        "commands": items,
    }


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
