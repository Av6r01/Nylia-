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
from pydantic import BaseModel
import re
import discord

from api.dependencies import get_bot, limiter, is_owner
from api.db_manager import db_manager
from api.schemas import (
    GuildSummary, GuildDetails, PrefixConfig, AutomodConfig, 
    TicketConfig, LevelingConfig, LevelRoleReward, LoggingConfig, TicketEmbed, 
    TicketCategory, LevelingEmbedStyle, PrefixUpdate, 
    AutomodUpdate, LevelingUpdate, LoggingUpdate, TicketUpdate,
    LeaderboardEntry, DiscordChannel, DiscordRole, WelcomeConfig, WelcomeEmbedData, WelcomeUpdate,
    AntiNukeConfig, AntiNukeUpdate, VerificationConfig, VerificationUpdate,
    VanityRoleSetup, AutoRoleConfig, AutoRoleUpdate,
    TrackingConfig, TrackingUpdate, J2CConfig, J2CUpdate, JoinDMConfig, JoinDMUpdate,
    CustomRoleConfig, CustomRoleUpdate, AutoReactConfig, AutoReactUpdate, AutoReactTrigger,
    InvcConfig, InvcUpdate,
    RRConfig, RRUpdate, ReactionRoleEntry,
    RRPanelIn, RRPanelPublishIn,
    EmbedDataIn, EmbedTemplateIn, EmbedPublishIn, EmbedMessageIn, EmbedScheduleIn, EmbedScheduleOut, EmbedCustomVarIn,
    LavalinkDiagnostics, LavalinkDiagStage, LavalinkNodeSummary,
    InviteStat, InvitesLeaderboard,
    ModerationState, ChannelLockStatus,
    LavalinkStatus, LavalinkNodeStats, LavalinkGuildPlayer,
    GuildStats,
    SecurityStatus,
    MemberRef, WhitelistUser, AuditEntry,
    WHITELIST_COLUMNS
)
from typing import TYPE_CHECKING, List, Optional
import math
import aiosqlite
import json
import os

if TYPE_CHECKING:
    from core.nylia import nylia

router = APIRouter()


@router.get("/", response_model=List[GuildSummary], summary="List all guilds", description="Returns a summary of all guilds the bot is currently in.")
async def list_guilds(request: Request, bot: "nylia" = Depends(get_bot)):
    """
    Lists bot guilds. Discord OAuth callers only receive guilds they can manage.
    """
    guilds_list = []
    allowed_guild_ids = getattr(request.state, "allowed_guild_ids", None)
    auth_type = getattr(request.state, "auth_type", "server")
    actor_is_owner = auth_type == "discord" and is_owner(getattr(request.state, "auth_user_id", None))
    for guild in bot.guilds:
        if auth_type == "discord" and not actor_is_owner and allowed_guild_ids is not None and str(guild.id) not in allowed_guild_ids:
            continue
        guilds_list.append(GuildSummary(
            id=str(guild.id),
            name=guild.name,
            icon_url=str(guild.icon.url) if guild.icon else None,
            owner_id=str(guild.owner_id),
            member_count=guild.member_count or 0
        ))
    return guilds_list

@router.get("/{guild_id}", response_model=GuildDetails, summary="Get guild details", description="Returns detailed metrics and metadata for a specific Discord guild.")
async def get_guild_details(guild_id: int, bot: "nylia" = Depends(get_bot)):
    """
    Returns detailed info for a specific guild by its ID.
    """
    guild = bot.get_guild(guild_id)
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found")
        
    return GuildDetails(
        id=str(guild.id),
        name=guild.name,
        icon=str(guild.icon.url) if guild.icon else None,
        owner_id=str(guild.owner_id),
        member_count=guild.member_count or 0,
        role_count=len(guild.roles),
        channel_count=len(guild.channels)
    )

@router.get("/{guild_id}/prefix", response_model=PrefixConfig, summary="Get guild prefix", description="Retrieves the custom command prefix configured for the guild.")
async def get_guild_prefix(guild_id: int):
    """
    Retrieves the custom prefix for a specific guild.
    """
    db = await db_manager.get_connection('db/prefix.db')
    cursor = await db.execute("SELECT prefix FROM prefixes WHERE guild_id = ?", (guild_id,))
    row = await cursor.fetchone()
    prefix = row[0] if row else ">"
    return PrefixConfig(guild_id=guild_id, prefix=prefix)

@router.post("/{guild_id}/prefix", summary="Update guild prefix", description="Updates or resets the custom command prefix for the specified guild.")
async def update_guild_prefix(guild_id: int, data: PrefixUpdate):
    """
    Updates the custom prefix for a specific guild.
    """
    if not data.prefix or len(data.prefix) > 10:
        raise HTTPException(status_code=400, detail="Invalid prefix. Must be 1-10 characters.")

    db = await db_manager.get_connection('db/prefix.db')
    await db.execute(
        "INSERT OR REPLACE INTO prefixes (guild_id, prefix) VALUES (?, ?)",
        (guild_id, data.prefix.strip())
    )
    await db.commit()
    try:
        from api.dependencies import get_bot
        bot = get_bot()
        if bot is not None and hasattr(bot, "_prefix_cache"):
            bot._prefix_cache[guild_id] = data.prefix.strip()
    except Exception:
        pass
    
    return {"status": "success", "guild_id": guild_id, "new_prefix": data.prefix.strip()}



@router.get("/{guild_id}/automod", response_model=AutomodConfig, summary="Get AutoMod config", description="Retrieves active AutoMod rules, punishments, and ignored entities.")
async def get_guild_automod(guild_id: int):
    """
    Retrieves the AutoMod configuration for a specific guild.
    """
    db = await db_manager.get_connection('db/automod.db')
    # Check enabled status
    cursor = await db.execute("SELECT enabled FROM automod WHERE guild_id = ?", (guild_id,))
    enabled_row = await cursor.fetchone()
    enabled = bool(enabled_row[0]) if enabled_row else False

    # Get punishments
    cursor = await db.execute("SELECT event, punishment FROM automod_punishments WHERE guild_id = ?", (guild_id,))
    punishments = {row[0]: row[1] for row in await cursor.fetchall()}

    # Get ignored items
    cursor = await db.execute("SELECT type, id FROM automod_ignored WHERE guild_id = ?", (guild_id,))
    ignored_items = await cursor.fetchall()
    ignored_roles = [row[1] for row in ignored_items if row[0] == 'role']
    ignored_channels = [row[1] for row in ignored_items if row[0] == 'channel']

    # Get logging channel
    cursor = await db.execute("SELECT log_channel FROM automod_logging WHERE guild_id = ?", (guild_id,))
    logging_row = await cursor.fetchone()
    logging_channel = logging_row[0] if logging_row else None

    return AutomodConfig(
        guild_id=guild_id,
        enabled=enabled,
        punishments=punishments,
        ignored_roles=ignored_roles,
        ignored_channels=ignored_channels,
        logging_channel=logging_channel
    )

@router.patch("/{guild_id}/automod", summary="Update AutoMod config", description="Partially updates the AutoMod configuration components.")
async def patch_guild_automod(guild_id: int, data: AutomodUpdate):
    """
    Updates parts of the AutoMod configuration for a specific guild.
    """
    db = await db_manager.get_connection('db/automod.db')
    if data.enabled is not None:
        await db.execute(
            "INSERT OR REPLACE INTO automod (guild_id, enabled) VALUES (?, ?)",
            (guild_id, 1 if data.enabled else 0)
        )

    if data.punishments is not None:
        for event, punishment in data.punishments.items():
            await db.execute(
                "INSERT OR REPLACE INTO automod_punishments (guild_id, event, punishment) VALUES (?, ?, ?)",
                (guild_id, event, punishment)
            )

    if data.ignored_roles is not None:
        await db.execute("DELETE FROM automod_ignored WHERE guild_id = ? AND type = 'role'", (guild_id,))
        for role_id in data.ignored_roles:
            await db.execute(
                "INSERT OR REPLACE INTO automod_ignored (guild_id, type, id) VALUES (?, 'role', ?)",
                (guild_id, role_id)
            )

    if data.ignored_channels is not None:
        await db.execute("DELETE FROM automod_ignored WHERE guild_id = ? AND type = 'channel'", (guild_id,))
        for channel_id in data.ignored_channels:
            await db.execute(
                "INSERT OR REPLACE INTO automod_ignored (guild_id, type, id) VALUES (?, 'channel', ?)",
                (guild_id, channel_id)
            )

    if data.logging_channel is not None:
        await db.execute(
            "INSERT OR REPLACE INTO automod_logging (guild_id, log_channel) VALUES (?, ?)",
            (guild_id, data.logging_channel)
        )

    await db.commit()
    
    return {"status": "success", "guild_id": guild_id}

@router.get("/{guild_id}/tickets", response_model=TicketConfig, summary="Get Ticket config", description="Retrieves the support ticket system setup, categories, and staff roles.")
async def get_guild_tickets(guild_id: int):
    """
    Retrieves the ticket system configuration for a specific guild.
    """
    db = await db_manager.get_connection('db/ticket.db')
    
    # Get basic config
    cursor = await db.execute(
        "SELECT panel_channel_id, panel_message_id, logging_channel_id, panel_type, embed_title, embed_description, embed_color, embed_image_url, embed_thumbnail_url, closed_category_id, staff_role_ids FROM guild_configs WHERE guild_id = ?",
        (guild_id,)
    )
    config_row = await cursor.fetchone()
    
    # Get categories and identify staff roles
    cursor = await db.execute(
        "SELECT name, emoji, notified_roles, button_style, discord_category_id FROM ticket_categories WHERE guild_id = ?", 
        (guild_id,)
    )
    categories_rows = await cursor.fetchall()
    categories = []
    staff_roles = set()
    if config_row is not None:
        try:
            _raw_staff = config_row["staff_role_ids"]
            if _raw_staff:
                for _rid in json.loads(_raw_staff):
                    staff_roles.add(int(_rid))
        except Exception:
            pass
    for row in categories_rows:
        if row["notified_roles"]:
            roles = [int(r.strip()) for r in row["notified_roles"].split(",") if r.strip()]
            category_roles = roles
            for r in roles:
                staff_roles.add(r)
        else:
            category_roles = []

        categories.append(TicketCategory(
            name=row["name"],
            emoji=row["emoji"],
            staff_roles=category_roles,
            button_style=row["button_style"],
            discord_category_id=row["discord_category_id"]
        ))

    # Get open ticket count
    cursor = await db.execute(
        "SELECT COUNT(*) FROM open_tickets WHERE guild_id = ?", 
        (guild_id,)
    )
    count_row = await cursor.fetchone()
    open_ticket_count = count_row[0] if count_row else 0

    return TicketConfig(
        guild_id=guild_id,
        panel_channel=config_row["panel_channel_id"] if config_row else None,
        panel_message=config_row["panel_message_id"] if config_row else None,
        logging_channel=config_row["logging_channel_id"] if config_row else None,
        closed_category=config_row["closed_category_id"] if config_row else None,
        panel_type=config_row["panel_type"] if config_row else "button",
        embed=TicketEmbed(
            title=config_row["embed_title"] if config_row else "Support Department",
            description=config_row["embed_description"] if config_row else "Open a ticket below to talk to our staff.",
            color=config_row["embed_color"] if config_row else None,
            image_url=config_row["embed_image_url"] if config_row else None,
            thumbnail_url=config_row["embed_thumbnail_url"] if config_row else None
        ),
        categories=categories,
        staff_roles=list(staff_roles),
        open_ticket_count=open_ticket_count
    )

@router.patch("/{guild_id}/tickets", summary="Update Ticket config", description="Updates the ticket system configuration, including categories and embed details.")
async def patch_guild_tickets(guild_id: int, data: TicketUpdate):
    """
    Updates the ticket system configuration for a specific guild.
    """
    db = await db_manager.get_connection('db/ticket.db')
    
    # Initialize config row if not exists
    cursor = await db.execute("SELECT guild_id FROM guild_configs WHERE guild_id = ?", (guild_id,))
    if not await cursor.fetchone():
        await db.execute("INSERT INTO guild_configs (guild_id) VALUES (?)", (guild_id,))

    if data.panel_channel is not None:
        await db.execute("UPDATE guild_configs SET panel_channel_id = ? WHERE guild_id = ?", (data.panel_channel, guild_id))
    
    if data.logging_channel is not None:
        await db.execute("UPDATE guild_configs SET logging_channel_id = ? WHERE guild_id = ?", (data.logging_channel, guild_id))
        
    if data.closed_category is not None:
        await db.execute("UPDATE guild_configs SET closed_category_id = ? WHERE guild_id = ?", (data.closed_category, guild_id))

    if data.panel_type is not None:
        await db.execute("UPDATE guild_configs SET panel_type = ? WHERE guild_id = ?", (data.panel_type, guild_id))
        
    if data.embed_title is not None:
        await db.execute("UPDATE guild_configs SET embed_title = ? WHERE guild_id = ?", (data.embed_title, guild_id))

    if data.embed_description is not None:
        await db.execute("UPDATE guild_configs SET embed_description = ? WHERE guild_id = ?", (data.embed_description, guild_id))

    if data.embed_color is not None:
        await db.execute("UPDATE guild_configs SET embed_color = ? WHERE guild_id = ?", (data.embed_color, guild_id))

    if data.embed_image_url is not None:
        await db.execute("UPDATE guild_configs SET embed_image_url = ? WHERE guild_id = ?", (data.embed_image_url, guild_id))

    if data.embed_thumbnail_url is not None:
        await db.execute("UPDATE guild_configs SET embed_thumbnail_url = ? WHERE guild_id = ?", (data.embed_thumbnail_url, guild_id))

    if data.staff_roles is not None:
        # guild_configs stores staff role IDs as JSON in staff_role_ids
        # (see TicketDatabase in cogs/commands/ticket.py); there is no
        # "staff_roles" column — writing it crashed every tickets save.
        roles_json = json.dumps([int(r) for r in data.staff_roles])
        await db.execute("UPDATE guild_configs SET staff_role_ids = ? WHERE guild_id = ?", (roles_json, guild_id))

    if data.categories is not None:
        # Clear existing categories
        await db.execute("DELETE FROM ticket_categories WHERE guild_id = ?", (guild_id,))
        for cat in data.categories:
            roles_str = ",".join(map(str, cat.staff_roles))
            await db.execute(
                "INSERT INTO ticket_categories (guild_id, name, emoji, notified_roles, button_style, discord_category_id) VALUES (?, ?, ?, ?, ?, ?)",
                (guild_id, cat.name, cat.emoji, roles_str, cat.button_style, cat.discord_category_id)
            )

    await db.commit()
    return {"status": "success", "guild_id": guild_id}
    return {"status": "success", "guild_id": guild_id}



@router.get("/{guild_id}/leveling", response_model=LevelingConfig, summary="Get Leveling config", description="Retrieves experience points settings, cooldowns, and rank card styles.")
async def get_guild_leveling(guild_id: int):
    """
    Retrieves the leveling system configuration for a specific guild.
    """
    db = await db_manager.get_connection('db/leveling.db')
    cursor = await db.execute("SELECT * FROM leveling_settings WHERE guild_id = ?", (guild_id,))
    row = await cursor.fetchone()
    
    if not row:
        return LevelingConfig(
            guild_id=guild_id,
            enabled=False,
            xp_per_message=20,
            cooldown=60,
            level_up_channel=None,
            embed_style=LevelingEmbedStyle(color="#000000")
        )

    embed_color = row["embed_color"] if row["embed_color"] is not None else 0
    color_hex = f"#{embed_color:06x}"

    ignored_channels, ignored_roles, rewards = [], [], []
    try:
        cur = await db.execute("SELECT target_id, target_type FROM leveling_blacklist WHERE guild_id = ?", (guild_id,))
        for tid, ttype in await cur.fetchall():
            if ttype == "channel":
                ignored_channels.append(int(tid))
            elif ttype == "role":
                ignored_roles.append(int(tid))
        cur = await db.execute("SELECT level, role_id FROM level_rewards WHERE guild_id = ? ORDER BY level", (guild_id,))
        rewards = [LevelRoleReward(level=int(lv), role_id=int(rid)) for lv, rid in await cur.fetchall()]
    except Exception:
        pass

    return LevelingConfig(
        guild_id=guild_id,
        enabled=bool(row["enabled"]),
        xp_per_message=row["xp_per_message"],
        cooldown=row["cooldown_seconds"],
        level_up_channel=row["channel_id"],
        embed_style=LevelingEmbedStyle(
            color=color_hex,
            thumbnail=bool(row["thumbnail_enabled"]),
            image=row["level_image"]
        ),
        level_message=row["level_message"] if "level_message" in row.keys() else None,
        dm_level_up=bool(row["dm_level_up"]) if "dm_level_up" in row.keys() and row["dm_level_up"] is not None else False,
        ignored_channels=ignored_channels,
        ignored_roles=ignored_roles,
        level_role_rewards=rewards,
    )

@router.patch("/{guild_id}/leveling", summary="Update Leveling config", description="Modifies the leveling system settings including XP rates and channel notifications.")
async def patch_guild_leveling(guild_id: int, data: LevelingUpdate):
    """
    Updates parts of the leveling configuration for a specific guild.
    """
    db = await db_manager.get_connection('db/leveling.db')
    # We use a series of updates or a single dynamic update.
    # For simplicity and robustness with INSERT OR REPLACE:
    
    cursor = await db.execute("SELECT * FROM leveling_settings WHERE guild_id = ?", (guild_id,))
    row = await cursor.fetchone()
    
    if not row:
        # Create default entry first if it doesn't exist
        await db.execute("INSERT INTO leveling_settings (guild_id) VALUES (?)", (guild_id,))
        await db.commit()

    if data.enabled is not None:
        await db.execute("UPDATE leveling_settings SET enabled = ? WHERE guild_id = ?", (1 if data.enabled else 0, guild_id))
    
    if data.xp_per_message is not None:
        await db.execute("UPDATE leveling_settings SET xp_per_message = ? WHERE guild_id = ?", (data.xp_per_message, guild_id))
        
    if data.cooldown is not None:
        await db.execute("UPDATE leveling_settings SET cooldown_seconds = ? WHERE guild_id = ?", (data.cooldown, guild_id))
        
    if data.level_up_channel is not None:
        await db.execute("UPDATE leveling_settings SET channel_id = ? WHERE guild_id = ?", (data.level_up_channel, guild_id))
        
    if data.embed_color is not None:
        try:
            # Convert hex to int
            clean_hex = data.embed_color.lstrip('#')
            color_int = int(clean_hex, 16)
            await db.execute("UPDATE leveling_settings SET embed_color = ? WHERE guild_id = ?", (color_int, guild_id))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid hex color format.")

    if data.level_message is not None:
        await db.execute("UPDATE leveling_settings SET level_message = ? WHERE guild_id = ?", (data.level_message[:500], guild_id))

    if data.thumbnail_enabled is not None:
        await db.execute("UPDATE leveling_settings SET thumbnail_enabled = ? WHERE guild_id = ?", (1 if data.thumbnail_enabled else 0, guild_id))

    if data.dm_level_up is not None:
        await db.execute("UPDATE leveling_settings SET dm_level_up = ? WHERE guild_id = ?", (1 if data.dm_level_up else 0, guild_id))

    if data.ignored_channels is not None:
        await db.execute("DELETE FROM leveling_blacklist WHERE guild_id = ? AND target_type = 'channel'", (guild_id,))
        for cid in data.ignored_channels:
            await db.execute("INSERT OR IGNORE INTO leveling_blacklist (guild_id, target_id, target_type) VALUES (?, ?, 'channel')", (guild_id, int(cid)))

    if data.ignored_roles is not None:
        await db.execute("DELETE FROM leveling_blacklist WHERE guild_id = ? AND target_type = 'role'", (guild_id,))
        for rid in data.ignored_roles:
            await db.execute("INSERT OR IGNORE INTO leveling_blacklist (guild_id, target_id, target_type) VALUES (?, ?, 'role')", (guild_id, int(rid)))

    if data.level_role_rewards is not None:
        await db.execute("DELETE FROM level_rewards WHERE guild_id = ?", (guild_id,))
        await db.execute("DELETE FROM level_roles WHERE guild_id = ?", (guild_id,))
        for r in data.level_role_rewards:
            await db.execute("INSERT OR REPLACE INTO level_rewards (guild_id, level, role_id, remove_previous) VALUES (?, ?, ?, 0)", (guild_id, int(r.level), int(r.role_id)))
            await db.execute("INSERT OR REPLACE INTO level_roles (guild_id, level, role_id) VALUES (?, ?, ?)", (guild_id, int(r.level), int(r.role_id)))

    await db.commit()
    
    return {"status": "success", "guild_id": guild_id}


def _resolve_user_ref(bot, user_id: int) -> MemberRef:
    """Resolve a user id to a MemberRef using the member/user cache."""
    guild_user = None
    for g in bot.guilds:
        m = g.get_member(user_id)
        if m:
            guild_user = m
            break
    if guild_user:
        return MemberRef(
            id=str(user_id),
            name=guild_user.display_name,
            avatar_url=str(guild_user.display_avatar.url) if guild_user.display_avatar else None,
        )
    user = bot.get_user(user_id)
    if user:
        return MemberRef(
            id=str(user_id),
            name=user.name,
            avatar_url=str(user.display_avatar.url) if user.display_avatar else None,
        )
    return MemberRef(id=str(user_id), name=str(user_id))


@router.get("/{guild_id}/antinuke", response_model=AntiNukeConfig, summary="Get AntiNuke config")
async def get_guild_antinuke(guild_id: int, bot: "nylia" = Depends(get_bot)):
    import aiosqlite

    from utils.antinuke_wl import WHITELIST_COLUMNS as WB_COLS, ensure_whitelist_schema
    await ensure_whitelist_schema()

    async with aiosqlite.connect("db/anti.db") as db:
        async with db.execute("SELECT status FROM antinuke WHERE guild_id = ?", (guild_id,)) as cursor:
            row = await cursor.fetchone()

        whitelisted = []
        whitelist_entries = []
        whitelist_role_entries = []
        extra_owner_ids = []

        cols_sql = ", ".join(WB_COLS)
        async with db.execute(
            f"SELECT user_id, {cols_sql} FROM whitelisted_users WHERE guild_id = ?", (guild_id,)
        ) as wl_cursor:
            wl_rows = await wl_cursor.fetchall()
            for r in wl_rows:
                uid = str(r[0])
                whitelisted.append(uid)
                perms = {col: bool(r[i + 1]) for i, col in enumerate(WB_COLS)}
                ref = _resolve_user_ref(bot, int(r[0]))
                whitelist_entries.append(WhitelistUser(
                    user_id=uid,
                    name=ref.name,
                    avatar_url=ref.avatar_url,
                    permissions=perms,
                ))

        def _role_ref(role_id: int) -> WhitelistRoleEntry:
            guild = bot.get_guild(guild_id)
            role = guild.get_role(role_id) if guild else None
            return WhitelistRoleEntry(
                role_id=str(role_id),
                name=role.name if role else None,
                color=f"#{role.color.value:06x}" if role else None,
            )

        async with db.execute(
            f"SELECT role_id, {cols_sql} FROM whitelisted_roles WHERE guild_id = ?", (guild_id,)
        ) as wr_cursor:
            for r in await wr_cursor.fetchall():
                entry = _role_ref(int(r[0]))
                entry.permissions = {col: bool(r[i + 1]) for i, col in enumerate(WB_COLS)}
                whitelist_role_entries.append(entry)

        cursor = await db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='extraowners'")
        if await cursor.fetchone():
            async with db.execute("SELECT owner_id FROM extraowners WHERE guild_id = ?", (guild_id,)) as eo_cursor:
                extra_owner_ids = [str(r[0]) for r in await eo_cursor.fetchall()]
                
    guild = bot.get_guild(guild_id)
    guild_owner_id = str(guild.owner_id) if guild else None
    # Guild owner should never be listed as an extra owner row for clarity
    extra_owners = [
        _resolve_user_ref(bot, int(uid)) for uid in extra_owner_ids
        if guild_owner_id is None or uid != guild_owner_id
    ]
    
    return AntiNukeConfig(
        guild_id=guild_id,
        status=bool(row[0]) if row else False,
        whitelisted_users=whitelisted,
        whitelist=whitelist_entries,
        whitelisted_roles=whitelist_role_entries,
        extra_owners=extra_owners,
        guild_owner_id=guild_owner_id,
    )

@router.patch("/{guild_id}/antinuke", summary="Update AntiNuke config")
async def patch_guild_antinuke(guild_id: int, data: AntiNukeUpdate, bot: "nylia" = Depends(get_bot)):
    import aiosqlite

    from utils.antinuke_wl import WHITELIST_COLUMNS as WB_COLS, ensure_whitelist_schema
    await ensure_whitelist_schema()

    async with aiosqlite.connect("db/anti.db") as db:
        if data.status is not None:
            # Get existing or create
            async with db.execute("SELECT status FROM antinuke WHERE guild_id = ?", (guild_id,)) as cursor:
                row = await cursor.fetchone()

            if not row:
                await db.execute(
                    "INSERT INTO antinuke (guild_id, status) VALUES (?, ?)",
                    (guild_id, data.status)
                )
            else:
                await db.execute(
                    "UPDATE antinuke SET status = ? WHERE guild_id = ?",
                    (data.status, guild_id)
                )

        if data.add_whitelist:
            try:
                user_id = int(data.add_whitelist)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid user_id (must be a snowflake)")
            async with db.execute("SELECT 1 FROM whitelisted_users WHERE guild_id = ? AND user_id = ?", (guild_id, user_id)) as wl_cursor:
                if not await wl_cursor.fetchone():
                    cols_sql = ", ".join(WB_COLS)
                    vals = ",".join(["True"] * len(WB_COLS))
                    await db.execute(
                        f"INSERT INTO whitelisted_users (guild_id, user_id, {cols_sql}) VALUES (?, ?, {vals})",
                        (guild_id, user_id)
                    )

        if data.remove_whitelist:
            try:
                user_id = int(data.remove_whitelist)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid user_id (must be a snowflake)")
            await db.execute("DELETE FROM whitelisted_users WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))

        if data.whitelist_set:
            try:
                user_id = int(data.whitelist_set.user_id)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid user_id (must be a snowflake)")

            # Validate columns strictly — column names cannot be parameterised in SQL
            for col, val in data.whitelist_set.permissions.items():
                if col not in WB_COLS:
                    raise HTTPException(status_code=400, detail=f"Unknown whitelist permission: {col}")
                if not isinstance(val, bool):
                    raise HTTPException(status_code=400, detail=f"Permission '{col}' must be a boolean")

            async with db.execute("SELECT 1 FROM whitelisted_users WHERE guild_id = ? AND user_id = ?", (guild_id, user_id)) as c:
                exists = await c.fetchone()
            if exists:
                for col, val in data.whitelist_set.permissions.items():
                    await db.execute(f"UPDATE whitelisted_users SET {col} = ? WHERE guild_id = ? AND user_id = ?", (1 if val else 0, guild_id, user_id))
            else:
                vals = [1 if data.whitelist_set.permissions.get(col, False) else 0 for col in WB_COLS]
                await db.execute(
                    "INSERT INTO whitelisted_users (guild_id, user_id, " + ", ".join(WB_COLS) + ") VALUES (?, ?, " + ", ".join(["?"] * len(WB_COLS)) + ")",
                    (guild_id, user_id, *vals)
                )

        if data.whitelist_reset:
            await db.execute("DELETE FROM whitelisted_users WHERE guild_id = ?", (guild_id,))

        # ── Whitelisted roles ──
        async def _parse_role_id(raw: str) -> int:
            try:
                return int(raw)
            except (TypeError, ValueError):
                raise HTTPException(status_code=400, detail="Invalid role_id (must be a snowflake)")

        if data.role_whitelist_add:
            role_id = await _parse_role_id(data.role_whitelist_add)
            async with db.execute("SELECT 1 FROM whitelisted_roles WHERE guild_id = ? AND role_id = ?", (guild_id, role_id)) as c:
                if not await c.fetchone():
                    cols_sql = ", ".join(WB_COLS)
                    vals = ",".join(["True"] * len(WB_COLS))
                    await db.execute(
                        f"INSERT INTO whitelisted_roles (guild_id, role_id, {cols_sql}) VALUES (?, ?, {vals})",
                        (guild_id, role_id)
                    )

        if data.role_whitelist_remove:
            role_id = await _parse_role_id(data.role_whitelist_remove)
            await db.execute("DELETE FROM whitelisted_roles WHERE guild_id = ? AND role_id = ?", (guild_id, role_id))

        if data.role_whitelist_set:
            role_id = await _parse_role_id(data.role_whitelist_set.role_id)
            for col, val in data.role_whitelist_set.permissions.items():
                if col not in WB_COLS:
                    raise HTTPException(status_code=400, detail=f"Unknown whitelist permission: {col}")
                if not isinstance(val, bool):
                    raise HTTPException(status_code=400, detail=f"Permission '{col}' must be a boolean")

            async with db.execute("SELECT 1 FROM whitelisted_roles WHERE guild_id = ? AND role_id = ?", (guild_id, role_id)) as c:
                exists = await c.fetchone()
            if exists:
                for col, val in data.role_whitelist_set.permissions.items():
                    await db.execute(f"UPDATE whitelisted_roles SET {col} = ? WHERE guild_id = ? AND role_id = ?", (1 if val else 0, guild_id, role_id))
            else:
                vals = [1 if data.role_whitelist_set.permissions.get(col, False) else 0 for col in WB_COLS]
                await db.execute(
                    "INSERT INTO whitelisted_roles (guild_id, role_id, " + ", ".join(WB_COLS) + ") VALUES (?, ?, " + ", ".join(["?"] * len(WB_COLS)) + ")",
                    (guild_id, role_id, *vals)
                )

        if data.role_whitelist_reset:
            await db.execute("DELETE FROM whitelisted_roles WHERE guild_id = ?", (guild_id,))

        if data.extraowner_add is not None:
            try:
                owner_id = int(data.extraowner_add)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid user_id (must be a snowflake)")
            guild = bot.get_guild(guild_id)
            if guild and owner_id == guild.owner_id:
                raise HTTPException(status_code=400, detail="The guild owner is already the supreme owner")
            # Single slot: bot semantics replace the existing extra owner
            await db.execute("DELETE FROM extraowners WHERE guild_id = ?", (guild_id,))
            await db.execute("INSERT INTO extraowners (guild_id, owner_id) VALUES (?, ?)", (guild_id, owner_id))

        if data.extraowner_remove:
            try:
                owner_id = int(data.extraowner_remove)
                await db.execute("DELETE FROM extraowners WHERE guild_id = ? AND owner_id = ?", (guild_id, owner_id))
            except ValueError:
                pass

        if data.extraowner_reset:
            await db.execute("DELETE FROM extraowners WHERE guild_id = ?", (guild_id,))

        await db.commit()

    return {"status": "success", "guild_id": guild_id}


@router.get("/{guild_id}/members", response_model=List[MemberRef], summary="Search guild members", description="Returns members visible to the bot, optionally filtered by a name query.")
async def get_guild_members(guild_id: int, q: Optional[str] = None, limit: int = 25, bot: "nylia" = Depends(get_bot)):
    guild = bot.get_guild(guild_id)
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found")
    limit = max(1, min(limit, 100))
    query = (q or "").strip().lower()
    results = []
    total = 0
    for m in guild.members:
        if total >= limit and not query:
            break
        name = m.display_name
        if query and query not in name.lower() and query not in m.name.lower() and query != str(m.id):
            continue
        total += 1
        if len(results) < limit:
            results.append(MemberRef(
                id=str(m.id),
                name=name,
                avatar_url=str(m.display_avatar.url) if m.display_avatar else None,
            ))
    return results


@router.get("/{guild_id}/security/audit", response_model=List[AuditEntry], summary="Recent audit log entries", description="Returns the most recent moderation audit-log entries Discord recorded for this guild.")
async def get_guild_audit(guild_id: int, limit: int = 30, bot: "nylia" = Depends(get_bot)):
    guild = bot.get_guild(guild_id)
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found")
    limit = max(1, min(limit, 100))
    out = []
    try:
        async for e in guild.audit_logs(limit=limit):
            executor = None
            if e.user is not None:
                try:
                    executor = _resolve_user_ref(bot, e.user.id)
                except Exception:
                    executor = MemberRef(id=str(getattr(e.user, 'id', 0)), name=str(e.user))
            target_name = None
            if getattr(e, "_target_id", None) is not None:
                try:
                    target = e.target
                except (AttributeError, TypeError, ValueError):
                    target = None
                if target is not None:
                    target_name = getattr(target, "name", None) or getattr(target, "display_name", None) or str(target)
            out.append(AuditEntry(
                action=str(e.action),
                action_label=e.action.name.replace("_", " ").title() if e.action is not None else str(e.action),
                executor_id=executor.id if executor else None,
                executor_name=executor.name if executor else None,
                target=target_name,
                reason=e.reason,
                created_at=e.created_at.isoformat() if e.created_at else None,
            ))
    except discord.Forbidden:
        raise HTTPException(status_code=403, detail="The bot is missing the View Audit Log permission in this server")
    return out


@router.get("/{guild_id}/verification", response_model=VerificationConfig, summary="Get Verification config")
async def get_guild_verification(guild_id: int):
    import aiosqlite
    
    async with aiosqlite.connect("db/verification.db") as db:
        async with db.execute("SELECT verification_channel_id, verified_role_id, log_channel_id, verification_method, enabled FROM verification_config WHERE guild_id = ?", (guild_id,)) as cursor:
            row = await cursor.fetchone()
            
    if row:
        return VerificationConfig(
            guild_id=guild_id,
            verification_channel_id=row[0],
            verified_role_id=row[1],
            log_channel_id=row[2],
            verification_method=row[3],
            enabled=bool(row[4])
        )
    return VerificationConfig(
        guild_id=guild_id,
        verification_channel_id=None,
        verified_role_id=None,
        log_channel_id=None,
        verification_method="both",
        enabled=True
    )

@router.patch("/{guild_id}/verification", summary="Update Verification config")
async def patch_guild_verification(guild_id: int, data: VerificationUpdate):
    import aiosqlite
    
    async with aiosqlite.connect("db/verification.db") as db:
        async with db.execute("SELECT * FROM verification_config WHERE guild_id = ?", (guild_id,)) as cursor:
            row = await cursor.fetchone()
            
        if not row:
            await db.execute(
                "INSERT INTO verification_config (guild_id, verification_channel_id, verified_role_id, log_channel_id, verification_method, enabled) VALUES (?, ?, ?, ?, ?, ?)",
                (guild_id, data.verification_channel_id or 0, data.verified_role_id or 0, data.log_channel_id or 0, data.verification_method or "both", data.enabled if data.enabled is not None else True)
            )
        else:
            await db.execute(
                "UPDATE verification_config SET verification_channel_id = COALESCE(?, verification_channel_id), verified_role_id = COALESCE(?, verified_role_id), log_channel_id = COALESCE(?, log_channel_id), verification_method = COALESCE(?, verification_method), enabled = COALESCE(?, enabled) WHERE guild_id = ?",
                (data.verification_channel_id, data.verified_role_id, data.log_channel_id, data.verification_method, data.enabled, guild_id)
            )
            
        await db.commit()
        
    return {"status": "success", "guild_id": guild_id}


@router.get("/{guild_id}/vanityroles", response_model=List[VanityRoleSetup], summary="Get Vanity Roles setups")
async def get_guild_vanityroles(guild_id: int):
    import aiosqlite
    
    setups = []
    async with aiosqlite.connect("db/vanity.db") as db:
        async with db.execute("SELECT vanity, role_id, log_channel_id FROM vanity_roles WHERE guild_id = ?", (guild_id,)) as cursor:
            rows = await cursor.fetchall()
            for row in rows:
                setups.append(VanityRoleSetup(
                    vanity=row[0],
                    role_id=row[1],
                    log_channel_id=row[2]
                ))
    return setups

@router.post("/{guild_id}/vanityroles", summary="Add/Update a Vanity Role setup")
async def post_guild_vanityroles(guild_id: int, data: VanityRoleSetup):
    import aiosqlite
    
    async with aiosqlite.connect("db/vanity.db") as db:
        await db.execute(
            "INSERT OR REPLACE INTO vanity_roles (guild_id, vanity, role_id, log_channel_id, current_status) VALUES (?, ?, ?, ?, NULL)",
            (guild_id, data.vanity.lower(), data.role_id, data.log_channel_id)
        )
        await db.commit()
        
    return {"status": "success", "vanity": data.vanity}

@router.delete("/{guild_id}/vanityroles/{vanity}", summary="Delete a Vanity Role setup")
async def delete_guild_vanityroles(guild_id: int, vanity: str):
    import aiosqlite
    
    async with aiosqlite.connect("db/vanity.db") as db:
        await db.execute("DELETE FROM vanity_roles WHERE guild_id = ? AND vanity = ?", (guild_id, vanity.lower()))
        await db.commit()
        
    return {"status": "success"}


@router.get("/{guild_id}/autorole", response_model=AutoRoleConfig, summary="Get AutoRole config")
async def get_guild_autorole(guild_id: int):
    import aiosqlite
    
    async with aiosqlite.connect("db/autorole.db") as db:
        # Ensure table exists
        await db.execute("""
            CREATE TABLE IF NOT EXISTS autorole (
                guild_id INTEGER PRIMARY KEY,
                bots TEXT NOT NULL DEFAULT '[]',
                humans TEXT NOT NULL DEFAULT '[]'
            )
        """)
        await db.commit()
        
        async with db.execute("SELECT bots, humans FROM autorole WHERE guild_id = ?", (guild_id,)) as cursor:
            row = await cursor.fetchone()
            
    if row:
        bots_str, humans_str = row
        try:
            bots = [r.strip() for r in bots_str.replace('[','').replace(']','').split(',') if r.strip()]
        except Exception:
            bots = []
            
        try:
            humans = [r.strip() for r in humans_str.replace('[','').replace(']','').split(',') if r.strip()]
        except Exception:
            humans = []
            
        return AutoRoleConfig(guild_id=str(guild_id), bots=bots, humans=humans)
        
    return AutoRoleConfig(guild_id=str(guild_id), bots=[], humans=[])

@router.patch("/{guild_id}/autorole", summary="Update AutoRole config")
async def patch_guild_autorole(guild_id: int, data: AutoRoleUpdate):
    import aiosqlite
    
    async with aiosqlite.connect("db/autorole.db") as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS autorole (
                guild_id INTEGER PRIMARY KEY,
                bots TEXT NOT NULL DEFAULT '[]',
                humans TEXT NOT NULL DEFAULT '[]'
            )
        """)
        
        # Build the bracket-format strings the bot cog expects
        if data.bots is not None:
            bots_str = str([int(b) for b in data.bots if b and b.isdigit()])
        else:
            # Get existing to keep
            async with db.execute("SELECT bots FROM autorole WHERE guild_id = ?", (guild_id,)) as cursor:
                old = await cursor.fetchone()
            bots_str = old[0] if old else '[]'
            
        if data.humans is not None:
            humans_str = str([int(h) for h in data.humans if h and h.isdigit()])
        else:
            async with db.execute("SELECT humans FROM autorole WHERE guild_id = ?", (guild_id,)) as cursor:
                old = await cursor.fetchone()
            humans_str = old[0] if old else '[]'
            
        await db.execute(
            "INSERT OR REPLACE INTO autorole (guild_id, bots, humans) VALUES (?, ?, ?)",
            (guild_id, bots_str, humans_str)
        )
        await db.commit()
        
    return {"status": "success"}


@router.get("/{guild_id}/welcome", response_model=WelcomeConfig, summary="Get Welcome config")
async def get_guild_welcome(guild_id: int):
    import aiosqlite
    import json
    
    async with aiosqlite.connect("db/welcome.db") as db:
        async with db.execute("SELECT welcome_type, welcome_message, channel_id, embed_data, auto_delete_duration FROM welcome WHERE guild_id = ?", (guild_id,)) as cursor:
            row = await cursor.fetchone()
            
    if row:
        w_type, w_msg, channel_id, embed_data_str, auto_del = row
        edata = None
        if embed_data_str:
            try:
                edata_dict = json.loads(embed_data_str)
                edata = WelcomeEmbedData(**edata_dict)
            except:
                pass
        return WelcomeConfig(
            guild_id=guild_id,
            welcome_type=w_type,
            welcome_message=w_msg,
            channel_id=channel_id,
            embed_data=edata,
            auto_delete_duration=auto_del
        )
        
    return WelcomeConfig(guild_id=guild_id)

@router.patch("/{guild_id}/welcome", summary="Update Welcome config")
async def patch_guild_welcome(guild_id: int, data: WelcomeUpdate):
    import aiosqlite
    import json
    
    async with aiosqlite.connect("db/welcome.db") as db:
        async with db.execute("SELECT welcome_type, welcome_message, channel_id, embed_data, auto_delete_duration FROM welcome WHERE guild_id = ?", (guild_id,)) as cursor:
            row = await cursor.fetchone()
            
        current_type = row[0] if row else None
        current_msg = row[1] if row else None
        current_channel = row[2] if row else None
        current_embed_str = row[3] if row else None
        current_auto = row[4] if row else None
        
        new_type = data.welcome_type if data.welcome_type is not None else current_type
        new_msg = data.welcome_message if data.welcome_message is not None else current_msg
        new_channel = data.channel_id if data.channel_id is not None else current_channel
        new_auto = data.auto_delete_duration if data.auto_delete_duration is not None else current_auto
        
        new_embed_str = current_embed_str
        if data.embed_data is not None:
            new_embed_str = data.embed_data.json(exclude_none=True)
            
        if not row:
            await db.execute(
                "INSERT INTO welcome (guild_id, welcome_type, welcome_message, channel_id, embed_data, auto_delete_duration) VALUES (?, ?, ?, ?, ?, ?)",
                (guild_id, new_type, new_msg, new_channel, new_embed_str, new_auto)
            )
        else:
            await db.execute(
                "UPDATE welcome SET welcome_type=?, welcome_message=?, channel_id=?, embed_data=?, auto_delete_duration=? WHERE guild_id=?",
                (new_type, new_msg, new_channel, new_embed_str, new_auto, guild_id)
            )
            
        await db.commit()
    return {"status": "success", "guild_id": guild_id}

@router.delete("/{guild_id}/welcome", summary="Delete Welcome config")
async def delete_guild_welcome(guild_id: int):
    import aiosqlite
    async with aiosqlite.connect("db/welcome.db") as db:
        await db.execute("DELETE FROM welcome WHERE guild_id = ?", (guild_id,))
        await db.commit()
    return {"status": "success"}


@router.get("/{guild_id}/tracking", response_model=TrackingConfig, summary="Get Tracking config")
async def get_guild_tracking(guild_id: int):
    import aiosqlite
    async with aiosqlite.connect("db/invite.db") as db:
        async with db.execute("SELECT channel_id FROM logging WHERE guild_id = ?", (guild_id,)) as cursor:
            row = await cursor.fetchone()
    return TrackingConfig(guild_id=guild_id, channel_id=row[0] if row else None)

@router.patch("/{guild_id}/tracking", summary="Update Tracking config")
async def patch_guild_tracking(guild_id: int, data: TrackingUpdate):
    import aiosqlite
    async with aiosqlite.connect("db/invite.db") as db:
        await db.execute("INSERT OR REPLACE INTO logging (guild_id, channel_id) VALUES (?, ?)", (guild_id, data.channel_id))
        await db.commit()
    return {"status": "success"}

@router.get("/{guild_id}/j2c", response_model=J2CConfig, summary="Get J2C config")
async def get_guild_j2c(guild_id: int):
    import aiosqlite
    async with aiosqlite.connect("j2c_data.db") as db:
        # Ensure table exists
        await db.execute("""
            CREATE TABLE IF NOT EXISTS guild_setup (
                guild_id INTEGER PRIMARY KEY,
                join_channel_id INTEGER,
                control_channel_id INTEGER,
                control_message_id INTEGER,
                category_id INTEGER
            )
        """)
        try:
            await db.execute("ALTER TABLE guild_setup ADD COLUMN category_id INTEGER")
        except aiosqlite.OperationalError:
            pass
        await db.commit()
        
        async with db.execute("SELECT join_channel_id, control_channel_id, category_id FROM guild_setup WHERE guild_id = ?", (guild_id,)) as cursor:
            row = await cursor.fetchone()
    if row:
        return J2CConfig(
            guild_id=str(guild_id), 
            join_channel_id=str(row[0]) if row[0] else None, 
            control_channel_id=str(row[1]) if row[1] else None,
            category_id=str(row[2]) if row[2] else None
        )
    return J2CConfig(guild_id=str(guild_id))

@router.patch("/{guild_id}/j2c", summary="Update J2C config")
async def patch_guild_j2c(guild_id: int, data: J2CUpdate, bot: "nylia" = Depends(get_bot)):
    import aiosqlite
    
    def to_id(val):
        if not val or val == "none": return None
        try: return int(val)
        except: return None

    join_ch = to_id(data.join_channel_id)
    ctrl_ch = to_id(data.control_channel_id)
    cat_ch = to_id(data.category_id)
    
    async with aiosqlite.connect("j2c_data.db") as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS guild_setup (
                guild_id INTEGER PRIMARY KEY,
                join_channel_id INTEGER,
                control_channel_id INTEGER,
                control_message_id INTEGER,
                category_id INTEGER
            )
        """)
        try:
            await db.execute("ALTER TABLE guild_setup ADD COLUMN category_id INTEGER")
        except aiosqlite.OperationalError:
            pass
        
        async with db.execute("SELECT control_message_id FROM guild_setup WHERE guild_id = ?", (guild_id,)) as cursor:
            existing = await cursor.fetchone()
        
        ctrl_msg_id = existing[0] if existing else None
        
        await db.execute(
            "INSERT OR REPLACE INTO guild_setup (guild_id, join_channel_id, control_channel_id, control_message_id, category_id) VALUES (?, ?, ?, ?, ?)", 
            (guild_id, join_ch, ctrl_ch, ctrl_msg_id, cat_ch)
        )
        await db.commit()

    # Update cog memory cache and send/update the control panel in real-time
    cog = bot.get_cog("JoinToCreate")
    if cog:
        if not join_ch or not ctrl_ch:
            if guild_id in cog.setup_data:
                del cog.setup_data[guild_id]
        else:
            cog.setup_data[guild_id] = {
                "join_channel_id": join_ch,
                "control_channel_id": ctrl_ch,
                "control_message_id": ctrl_msg_id,
                "category_id": cat_ch
            }
            guild = bot.get_guild(guild_id)
            if guild:
                async def update_or_send_panel():
                    try:
                        control_channel = guild.get_channel(ctrl_ch)
                        if control_channel:
                            msg = None
                            if ctrl_msg_id:
                                try:
                                    msg = await control_channel.fetch_message(ctrl_msg_id)
                                except:
                                    pass
                            
                            from cogs.commands.j2c import ControlPanelView
                            if msg:
                                view = ControlPanelView(cog, guild)
                                await msg.edit(view=view, embed=None, content=None)
                            else:
                                view = ControlPanelView(cog, guild)
                                msg = await control_channel.send(view=view)
                                cog.setup_data[guild_id]["control_message_id"] = msg.id
                                await cog.save_guild_setup(guild_id, cog.setup_data[guild_id])
                    except Exception as e:
                        print(f"Error updating/sending control panel via API: {e}")

                bot.loop.create_task(update_or_send_panel())

    return {"status": "success"}


@router.get("/{guild_id}/joindm", response_model=JoinDMConfig, summary="Get JoinDM config")
async def get_guild_joindm(guild_id: int):
    config_file = 'jsondb/joindm_messages.json'
    os.makedirs('jsondb', exist_ok=True)
    
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r') as f:
                content = f.read().strip()
                if not content:
                    data = {}
                else:
                    data = json.loads(content)
                    if not isinstance(data, dict):
                        data = {}
        except (json.JSONDecodeError, Exception):
            data = {}
            
        return JoinDMConfig(guild_id=str(guild_id), message=data.get(str(guild_id)))
    
    return JoinDMConfig(guild_id=str(guild_id))

@router.patch("/{guild_id}/joindm", summary="Update JoinDM config")
async def patch_guild_joindm(guild_id: int, data: JoinDMUpdate):
    config_file = 'jsondb/joindm_messages.json'
    os.makedirs('jsondb', exist_ok=True)
    
    messages = {}
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r') as f:
                content = f.read().strip()
                if content:
                    messages = json.loads(content)
                    if not isinstance(messages, dict):
                        messages = {}
        except (json.JSONDecodeError, Exception):
            messages = {}

    messages[str(guild_id)] = data.message
    
    with open(config_file, 'w') as f:
        json.dump(messages, f, indent=2)
        
    return {"status": "success"}

@router.get("/{guild_id}/customroles", response_model=CustomRoleConfig, summary="Get CustomRoles config")
async def get_guild_customroles(guild_id: int):
    import aiosqlite
    async with aiosqlite.connect('db/customrole.db') as db:
        async with db.execute("SELECT staff, girl, vip, guest, frnd, reqrole FROM roles WHERE guild_id = ?", (guild_id,)) as cursor:
            row = await cursor.fetchone()
    if row:
        return CustomRoleConfig(
            guild_id=str(guild_id),
            staff=str(row[0]) if row[0] else None,
            girl=str(row[1]) if row[1] else None,
            vip=str(row[2]) if row[2] else None,
            guest=str(row[3]) if row[3] else None,
            frnd=str(row[4]) if row[4] else None,
            reqrole=str(row[5]) if row[5] else None
        )
    return CustomRoleConfig(guild_id=str(guild_id))

@router.patch("/{guild_id}/customroles", summary="Update CustomRoles config")
async def patch_guild_customroles(guild_id: int, data: CustomRoleUpdate):
    import aiosqlite
    
    # Convert string IDs to ints for DB INTEGER columns
    def to_int(val):
        if val is None: return None
        try: return int(val)
        except: return None
    
    async with aiosqlite.connect('db/customrole.db') as db:
        async with db.execute("SELECT * FROM roles WHERE guild_id = ?", (guild_id,)) as cursor:
            row = await cursor.fetchone()
        
        if not row:
            await db.execute(
                "INSERT INTO roles (guild_id, staff, girl, vip, guest, frnd, reqrole) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (guild_id, to_int(data.staff), to_int(data.girl), to_int(data.vip), to_int(data.guest), to_int(data.frnd), to_int(data.reqrole))
            )
        else:
            # We have a row, update only provided fields. Column names are
            # restricted to a strict allow-list to prevent SQL injection via
            # dynamically-built SET clauses.
            allowed_roles_columns = {"staff", "girl", "vip", "guest", "frnd", "reqrole"}
            update_fields = []
            params = []
            for field, value in data.dict(exclude_unset=True).items():
                if field not in allowed_roles_columns:
                    continue
                update_fields.append(f"{field} = ?")
                params.append(to_int(value))
            
            if update_fields:
                query = f"UPDATE roles SET {', '.join(update_fields)} WHERE guild_id = ?"
                params.append(guild_id)
                await db.execute(query, params)
        await db.commit()
    return {"status": "success"}

def _logging_config_path():
    """Absolute path to the logging cog's JSON config (bot/jsondb/...).

    The cog previously used a CWD-relative path that never resolved on
    Altare; both sides must anchor at the bot/ directory.
    """
    from pathlib import Path as _P

    return str(_P(__file__).resolve().parents[2] / "jsondb" / "logging_config.json")


@router.get("/{guild_id}/logging", response_model=LoggingConfig, summary="Get Logging config", description="Retrieves the event logging configuration and designated log channels.")
async def get_guild_logging(guild_id: int, bot: "nylia" = Depends(get_bot)):
    """
    Retrieves the logging configuration for a specific guild.
    """
    cog = bot.get_cog("Logging")
    config = None
    
    if cog and guild_id in cog.config_cache:
        config = cog.config_cache[guild_id]
    else:
        # Try reading from file as fallback
        import json
        import os
        config_file = _logging_config_path()
        if os.path.exists(config_file):
            try:
                with open(config_file, "r") as f:
                    data = json.load(f)
                    config = data.get(str(guild_id))
            except:
                pass

    if not config:
        return LoggingConfig(
            guild_id=guild_id,
            log_enabled={},
            log_channels={},
            ignore_channels=[],
            ignore_roles=[],
            ignore_users=[],
            auto_delete_duration=None,
            message_content_mode="full",
        )

    return LoggingConfig(
        guild_id=guild_id,
        log_enabled=config.get("log_enabled", {}),
        log_channels=config.get("log_channels", {}),
        ignore_channels=config.get("ignore_channels", []),
        ignore_roles=config.get("ignore_roles", []),
        ignore_users=config.get("ignore_users", []),
        auto_delete_duration=config.get("auto_delete_duration"),
        message_content_mode=config.get("message_content_mode", "full"),
    )

@router.patch("/{guild_id}/logging", summary="Update Logging config", description="Updates which Discord events are logged and where they are posted.")
async def patch_guild_logging(guild_id: int, data: LoggingUpdate, bot: "nylia" = Depends(get_bot)):
    """
    Updates the logging configuration for a specific guild.
    """
    cog = bot.get_cog("Logging")
    if not cog:
        raise HTTPException(status_code=503, detail="Logging service is currently unavailable.")

    # Get current config or defaults
    current_config = cog.config_cache.get(guild_id, {})
    
    log_channels = current_config.get("log_channels", {})
    if data.log_channels is not None:
        log_channels.update(data.log_channels)
        
    log_enabled = current_config.get("log_enabled", {})
    if data.log_enabled is not None:
        log_enabled.update(data.log_enabled)

    await cog._save_log_config(
        guild_id,
        log_channels,
        log_enabled,
        current_config.get("ignore_channels", []),
        current_config.get("ignore_roles", []),
        current_config.get("ignore_users", []),
        current_config.get("auto_delete_duration"),
        data.message_content_mode or current_config.get("message_content_mode", "full"),
    )

    return {"status": "success", "guild_id": guild_id}


class LoggingTestRequest(BaseModel):
    category: Optional[str] = None


@router.get("/{guild_id}/logging/status", summary="Logging delivery health (real channel/permission/delivery state)")
async def get_guild_logging_status(guild_id: int, bot: "nylia" = Depends(get_bot)):
    """Per-category health derived from live bot state — never fabricated."""
    cog = bot.get_cog("Logging")
    guild = bot.get_guild(guild_id)
    if guild is None:
        raise HTTPException(status_code=404, detail="Guild not found or bot has no access.")
    config = {}
    if cog:
        config = cog.config_cache.get(guild_id, {}) or {}
    categories = {}
    problems = []
    log_channels = config.get("log_channels", {}) or {}
    log_enabled = config.get("log_enabled", {}) or {}
    last_delivery = getattr(cog, "_last_delivery", {}) if cog else {}
    stats_map = getattr(cog, "_delivery_stats", {}) if cog else {}
    for category in sorted(set(list(log_channels) + list(log_enabled))):
        channel_id = log_channels.get(category)
        channel = guild.get_channel(channel_id) if channel_id else None
        perms = channel.permissions_for(guild.me) if channel else None
        entry = {
            "enabled": bool(log_enabled.get(category, False)),
            "channel_id": channel_id,
            "channel_name": getattr(channel, "name", None),
            "channel_exists": channel is not None,
            "bot_can_send": bool(perms and perms.send_messages),
            "bot_can_embed": bool(perms and perms.embed_links),
            "bot_can_view": bool(perms and perms.view_channel),
            "last_delivery": last_delivery.get((guild_id, category)),
            "stats": stats_map.get((guild_id, category), {"delivered": 0, "failed": 0, "skipped": 0, "retries": 0}),
        }
        categories[category] = entry
        if entry["enabled"] and not channel_id:
            problems.append(f"{category}: enabled but no channel configured")
        elif entry["enabled"] and not channel:
            problems.append(f"{category}: configured channel {channel_id} not found")
        elif entry["enabled"] and channel and not entry["bot_can_send"]:
            problems.append(f"{category}: bot cannot send messages in #{channel.name}")
    return {
        "guild_id": guild_id,
        "logging_available": cog is not None,
        "message_content_mode": config.get("message_content_mode", "full"),
        "categories": categories,
        "problems": problems,
        "active_categories": sum(1 for c in categories.values() if c["enabled"]),
        "configured_channels": sum(1 for c in categories.values() if c["channel_id"]),
        "problem_count": len(problems),
    }


@router.post("/{guild_id}/logging/test", summary="Send a real identifiable test log (delivery-verified)")
async def post_guild_logging_test(guild_id: int, data: LoggingTestRequest, bot: "nylia" = Depends(get_bot)):
    cog = bot.get_cog("Logging")
    if not cog:
        raise HTTPException(status_code=503, detail="Logging service is currently unavailable.")
    guild = bot.get_guild(guild_id)
    if guild is None:
        raise HTTPException(status_code=404, detail="Guild not found or bot has no access.")
    from cogs.commands.logging import LOG_CATEGORIES

    targets = [data.category] if data.category else list(LOG_CATEGORIES)
    results = []
    for category in targets:
        if category not in LOG_CATEGORIES:
            results.append({"category": category, "status": "failed", "error_category": "unknown_category", "message_id": None})
            continue
        result = await cog.send_test_log(guild, category)
        results.append({
            "category": category,
            "status": result.get("status"),
            "error_category": result.get("error_category"),
            "error": result.get("error"),
            "message_id": result.get("message_id"),
            "destination_channel_id": result.get("destination_channel_id"),
        })
    return {"guild_id": guild_id, "results": results}


@router.get("/{guild_id}/logging/history", summary="Recent persistent log events for this guild ONLY (strict isolation)")
async def get_guild_logging_history(guild_id: int, limit: int = 50, bot: "nylia" = Depends(get_bot)):
    cog = bot.get_cog("Logging")
    if not cog:
        raise HTTPException(status_code=503, detail="Logging service is currently unavailable.")
    events = await cog.get_recent_events(guild_id, limit=limit)
    return {"guild_id": guild_id, "events": events}


class LoggingRetryRequest(BaseModel):
    category: Optional[str] = None
    limit: int = 20


@router.post("/{guild_id}/logging/retry-failed", summary="Retry eligible failed log deliveries from persistent storage")
async def post_guild_logging_retry(guild_id: int, data: LoggingRetryRequest, bot: "nylia" = Depends(get_bot)):
    cog = bot.get_cog("Logging")
    if not cog:
        raise HTTPException(status_code=503, detail="Logging service is currently unavailable.")
    guild = bot.get_guild(guild_id)
    if guild is None:
        raise HTTPException(status_code=404, detail="Guild not found or bot has no access.")
    results = await cog.retry_failed_deliveries(guild, category=data.category, limit=data.limit)
    return {"guild_id": guild_id, "results": results}


@router.post("/{guild_id}/logging/create-channels", summary="Create or repair the canonical log channels and persist routing")
async def post_guild_logging_create_channels(guild_id: int, bot: "nylia" = Depends(get_bot)):
    cog = bot.get_cog("Logging")
    if not cog:
        raise HTTPException(status_code=503, detail="Logging service is currently unavailable.")
    guild = bot.get_guild(guild_id)
    if guild is None:
        raise HTTPException(status_code=404, detail="Guild not found or bot has no access.")
    if not guild.me.guild_permissions.manage_channels:
        raise HTTPException(status_code=403, detail="Bot lacks Manage Channels permission in this guild.")
    category_obj, channels, _saved = await cog.ensure_log_channels(guild)
    return {
        "status": "success",
        "guild_id": guild_id,
        "category_id": category_obj.id,
        "category_name": category_obj.name,
        "channels": {name: ch.id for name, ch in channels.items()},
    }

@router.get("/{guild_id}/leveling/leaderboard", response_model=List[LeaderboardEntry], summary="Get leveling leaderboard", description="Returns top users by XP for a specific guild.")
async def get_leveling_leaderboard(guild_id: int, bot: "nylia" = Depends(get_bot)):
    db = await db_manager.get_connection('db/leveling.db')
    cursor = await db.execute(
        "SELECT user_id, xp FROM user_xp WHERE guild_id = ? ORDER BY xp DESC LIMIT 100", 
        (guild_id,)
    )
    rows = await cursor.fetchall()
    
    leaderboard = []
    guild = bot.get_guild(guild_id)
    
    for row in rows:
        user_id = row["user_id"]
        xp = row["xp"]
        # Calculate level: sqrt(xp/100)
        level = int(math.sqrt(xp / 100)) if xp >= 0 else 0
        
        # Try to get member name
        name = f"User {user_id}"
        if guild:
            member = guild.get_member(user_id)
            if member:
                name = member.display_name
            else:
                try:
                    user = await bot.fetch_user(user_id)
                    name = user.name
                except:
                    pass
        
        leaderboard.append(LeaderboardEntry(
            user_id=str(user_id),
            name=name,
            level=level,
            xp=xp
        ))
    
    return leaderboard

@router.get("/{guild_id}/channels", response_model=List[DiscordChannel], summary="Get guild channels", description="Returns a list of all channels for the specific guild.")
async def get_guild_channels(guild_id: int, bot: "nylia" = Depends(get_bot)):
    guild = bot.get_guild(guild_id)
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found")
        
    channels = []
    for canal in guild.channels:
        try:
            # Handle both discord.ChannelType enum and literal ints
            c_type = canal.type.value if hasattr(canal.type, 'value') else int(canal.type)
            channels.append(DiscordChannel(
                id=str(canal.id),
                name=canal.name,
                type=str(c_type)
            ))
        except:
            continue
    return channels

@router.get("/{guild_id}/roles", response_model=List[DiscordRole], summary="Get guild roles", description="Returns a list of roles for the specific guild.")
async def get_guild_roles(guild_id: int, bot: "nylia" = Depends(get_bot)):
    guild = bot.get_guild(guild_id)
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found")
        
    roles = []
    for role in guild.roles:
        # Avoid @everyone role if desired, but frontend might need filtering. Let's return all.
        roles.append(DiscordRole(
            id=str(role.id),
            name=role.name,
            color=role.color.value,
            position=role.position
        ))
    # Sort roles by position descending
    roles.sort(key=lambda x: x.position, reverse=True)
    return roles


# ========== INVC ROLE (Voice Role) ==========



# ========== AUTO REACT ==========

# ========== INVC ROLE (Voice Role) ==========

@router.get("/{guild_id}/invcrole", response_model=InvcConfig, summary="Get Invc Role config")
async def get_guild_invcrole(guild_id: int):
    db = await db_manager.get_connection('db/invc.db')
    # Use execute instead of with for shared connection
    await db.execute("""
        CREATE TABLE IF NOT EXISTS vcroles (
            guild_id INTEGER PRIMARY KEY,
            role_id INTEGER NOT NULL,
            enabled INTEGER DEFAULT 0
        )
    """)
    try:
        await db.execute("ALTER TABLE vcroles ADD COLUMN enabled INTEGER DEFAULT 0")
    except:
        pass
    await db.commit()

    cursor = await db.execute("SELECT role_id, enabled FROM vcroles WHERE guild_id = ?", (guild_id,))
    row = await cursor.fetchone()
    
    role_id = str(row['role_id']) if row and row['role_id'] and row['role_id'] != 0 else None
    enabled = bool(row['enabled']) if row else False
    return InvcConfig(guild_id=str(guild_id), role_id=role_id, enabled=enabled)

@router.patch("/{guild_id}/invcrole", summary="Update Invc Role config")
async def patch_guild_invcrole(guild_id: int, data: InvcUpdate):
    db = await db_manager.get_connection('db/invc.db')
    
    # Get existing row to merge
    cursor = await db.execute("SELECT role_id, enabled FROM vcroles WHERE guild_id = ?", (guild_id,))
    row = await cursor.fetchone()
    
    current_role = row['role_id'] if row else 0
    current_enabled = row['enabled'] if row else 0
    
    # Update values only if they are provided in the request
    # If data.role_id is None, it could mean 'unset' (if sent as null) or 'no change' (if omitted).
    # Given our dashboard sends the full object, we treat None as unset if it matches our frontend's behavior.
    new_role = current_role
    if data.role_id is not None:
        try:
            new_role = int(data.role_id) if data.role_id and data.role_id != "none" else 0
        except:
            new_role = 0
    elif data.role_id is None:
        # In our dash, null means "No Role Selected"
        new_role = 0

    new_enabled = current_enabled
    if data.enabled is not None:
        new_enabled = 1 if data.enabled else 0

    await db.execute("INSERT OR REPLACE INTO vcroles (guild_id, role_id, enabled) VALUES (?, ?, ?)", 
                     (guild_id, new_role, new_enabled))
    await db.commit()
    return {"status": "success"}


# ========== AUTO REACT ==========

@router.get("/{guild_id}/autoreact", response_model=AutoReactConfig, summary="Get AutoReact config")
async def get_guild_autoreact(guild_id: int):
    import aiosqlite
    async with aiosqlite.connect("db/autoreact.db") as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS autoreact (
                guild_id INTEGER,
                trigger TEXT,
                emojis TEXT
            )
        """)
        await db.commit()

        async with db.execute("SELECT trigger, emojis FROM autoreact WHERE guild_id = ?", (guild_id,)) as cursor:
            rows = await cursor.fetchall()

    triggers = [AutoReactTrigger(trigger=row[0], emojis=row[1]) for row in rows]
    return AutoReactConfig(guild_id=str(guild_id), triggers=triggers)

@router.patch("/{guild_id}/autoreact", summary="Update AutoReact config")
async def patch_guild_autoreact(guild_id: int, data: AutoReactUpdate):
    db = await db_manager.get_connection("db/autoreact.db")
    await db.execute("""
        CREATE TABLE IF NOT EXISTS autoreact (
            guild_id INTEGER,
            trigger TEXT,
            emojis TEXT
        )
    """)
    await db.execute("DELETE FROM autoreact WHERE guild_id = ?", (guild_id,))
    for t in data.triggers:
        await db.execute("INSERT INTO autoreact (guild_id, trigger, emojis) VALUES (?, ?, ?)",
                         (guild_id, t.trigger, t.emojis))
    await db.commit()
    return {"status": "success"}


# ========== INVITES LEADERBOARD ==========

@router.get("/{guild_id}/invites", response_model=InvitesLeaderboard, summary="Get invite leaderboard")
async def get_guild_invites(guild_id: int):
    # Table names cannot be parameterized in SQL, so validate the guild_id
    # is purely numeric before interpolating into the dynamic table name.
    if not re.fullmatch(r"\d+", str(guild_id)):
        raise HTTPException(status_code=400, detail="Invalid guild id.")
    table_name = f"invites_{guild_id}"
    data_list = []
    
    db = await db_manager.get_connection("db/invite.db")
    # Check if table exists
    async with db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,)) as cursor:
        exists = await cursor.fetchone()
    
    if exists:
        try:
            # Use a safer query that handles missing columns if necessary
            async with db.execute(f"SELECT user_id, total, fake, left, rejoin FROM [{table_name}] ORDER BY total DESC LIMIT 20") as cursor:
                rows = await cursor.fetchall()
            for row in rows:
                data_list.append(InviteStat(
                    user_id=str(row[0]),
                    total=row[1] or 0,
                    fake=row[2] or 0,
                    left=row[3] or 0,
                    rejoin=row[4] or 0
                ))
        except Exception as e:
            print(f"Error fetching invites for {guild_id}: {e}")
    else:
        # If no tracking data yet, just return empty list
        pass
    
    return InvitesLeaderboard(guild_id=str(guild_id), data=data_list)


# ========== REACTION ROLES ==========

@router.get("/{guild_id}/reactionroles", response_model=RRConfig, summary="Get Reaction Roles config")
async def get_guild_rr(guild_id: int):
    db = await db_manager.get_connection("rr.db")
    await db.execute("""
        CREATE TABLE IF NOT EXISTS reaction_roles (
            guild_id INTEGER,
            message_id INTEGER,
            emoji TEXT,
            role_id INTEGER
        )
    """)
    await db.execute("""
        CREATE TABLE IF NOT EXISTS rr_settings (
            guild_id INTEGER PRIMARY KEY,
            dm_enabled INTEGER DEFAULT 1
        )
    """)
    await db.commit()

    async with db.execute("SELECT dm_enabled FROM rr_settings WHERE guild_id = ?", (guild_id,)) as cursor:
        dm_row = await cursor.fetchone()
    dm_enabled = dm_row[0] == 1 if dm_row else True
    
    async with db.execute("SELECT message_id, emoji, role_id FROM reaction_roles WHERE guild_id = ?", (guild_id,)) as cursor:
        rows = await cursor.fetchall()
    
    roles_list = [
        ReactionRoleEntry(
            message_id=str(row[0]),
            emoji=row[1],
            role_id=str(row[2])
        ) for row in rows
    ]
    
    return RRConfig(guild_id=str(guild_id), dm_enabled=dm_enabled, roles=roles_list)

@router.patch("/{guild_id}/reactionroles", summary="Update Reaction Roles config")
async def patch_guild_rr(guild_id: int, data: RRUpdate):
    db = await db_manager.get_connection("rr.db")
    await db.execute("""
        CREATE TABLE IF NOT EXISTS reaction_roles (
            guild_id INTEGER,
            message_id INTEGER,
            emoji TEXT,
            role_id INTEGER
        )
    """)
    await db.execute("""
        CREATE TABLE IF NOT EXISTS rr_settings (
            guild_id INTEGER PRIMARY KEY,
            dm_enabled INTEGER DEFAULT 1
        )
    """)
    
    if data.dm_enabled is not None:
        await db.execute("INSERT OR REPLACE INTO rr_settings (guild_id, dm_enabled) VALUES (?, ?)",
                         (guild_id, 1 if data.dm_enabled else 0))
    
    if data.add_role is not None:
        msg_id = int(data.add_role.message_id)
        role_id = int(data.add_role.role_id)
        await db.execute("INSERT INTO reaction_roles (guild_id, message_id, emoji, role_id) VALUES (?, ?, ?, ?)",
                         (guild_id, msg_id, data.add_role.emoji, role_id))
    
    if data.remove_role_message_id is not None and data.remove_role_emoji is not None:
        msg_id = int(data.remove_role_message_id)
        await db.execute("DELETE FROM reaction_roles WHERE guild_id = ? AND message_id = ? AND emoji = ?",
                         (guild_id, msg_id, data.remove_role_emoji))
    
    await db.commit()
    return {"status": "success"}


# ========== MODERATION (live channel lockdown state) ==========

def _channel_locked(channel) -> bool:
    """A channel counts as locked when @everyone cannot send messages."""
    try:
        perms = channel.permissions_for(channel.guild.default_role)
        return not perms.send_messages
    except Exception:
        return False


@router.get("/{guild_id}/moderation", response_model=ModerationState, summary="Get live moderation state", description="Returns the current channel lockdown status managed by the moderation lock/unlock commands.")
async def get_guild_moderation(guild_id: int, bot: "nylia" = Depends(get_bot)):
    guild = bot.get_guild(guild_id)
    if guild is None:
        raise HTTPException(status_code=404, detail="Bot is not in this Discord server.")

    channels = []
    for channel in guild.text_channels:
        channels.append(ChannelLockStatus(
            id=str(channel.id),
            name=channel.name,
            locked=_channel_locked(channel)
        ))
    channels.sort(key=lambda c: c.name.lower())

    locked_count = sum(1 for c in channels if c.locked)
    return ModerationState(
        guild_id=str(guild_id),
        channels=channels,
        locked_count=locked_count,
        unlocked_count=len(channels) - locked_count
    )


def _get_text_channel_locked(bot, guild_id: int, channel_id: int):
    """Resolve a guild and a text channel, raising HTTP errors when missing."""
    guild = bot.get_guild(guild_id)
    if guild is None:
        raise HTTPException(status_code=404, detail="Bot is not in this Discord server.")
    channel = guild.get_channel(channel_id)
    if channel is None:
        raise HTTPException(status_code=404, detail="Channel not found in this Discord server.")
    if not hasattr(channel, "permissions_for"):
        raise HTTPException(status_code=400, detail="This channel cannot be locked or unlocked.")
    me = guild.me
    if me is None or not channel.permissions_for(me).manage_channels:
        raise HTTPException(status_code=403, detail="The bot lacks the Manage Channels permission for this channel.")
    return channel


@router.post("/{guild_id}/moderation/channel/{channel_id}/lock", summary="Lock a channel", description="Locks the channel for @everyone, mirroring the `lock` command.")
async def post_lock_channel(guild_id: int, channel_id: int, bot: "nylia" = Depends(get_bot)):
    channel = _get_text_channel_locked(bot, guild_id, channel_id)
    overwrite = channel.overwrites_for(channel.guild.default_role)
    overwrite.send_messages = False
    overwrite.send_messages_in_threads = False
    await channel.set_permissions(channel.guild.default_role, overwrite=overwrite, reason="Lockdown from the NYLIA dashboard.")
    return {"status": "success", "channel": str(channel.id), "locked": True}


@router.post("/{guild_id}/moderation/channel/{channel_id}/unlock", summary="Unlock a channel", description="Unlocks the channel for @everyone, mirroring the `unlock` command.")
async def post_unlock_channel(guild_id: int, channel_id: int, bot: "nylia" = Depends(get_bot)):
    channel = _get_text_channel_locked(bot, guild_id, channel_id)
    overwrite = channel.overwrites_for(channel.guild.default_role)
    overwrite.send_messages = True
    overwrite.send_messages_in_threads = True
    await channel.set_permissions(channel.guild.default_role, overwrite=overwrite, reason="Lockdown lifted from the NYLIA dashboard.")
    return {"status": "success", "channel": str(channel.id), "locked": False}


# ========== LAVALINK NODE MONITORING ==========

@router.get("/{guild_id}/lavalink", response_model=LavalinkStatus, summary="Get Lavalink node state", description="Returns the music node configuration, health metrics, and this guild's active player.")
async def get_guild_lavalink(guild_id: int, bot: "nylia" = Depends(get_bot)):
    import wavelink

    host = os.getenv("LAVALINK_HOST", "").strip()
    password_present = bool(os.getenv("LAVALINK_PASSWORD", "").strip())
    configured = bool(host and password_present)
    secure = os.getenv("LAVALINK_SECURE", "true").strip().lower() == "true"
    port_raw = os.getenv("LAVALINK_PORT", "").strip()
    try:
        port_val = int(port_raw) if port_raw else (443 if secure else 80)
    except ValueError:
        port_val = None
    node_name = os.getenv("LAVALINK_NODE_NAME", "").strip() or "jirayu"

    status = LavalinkStatus(
        configured=configured, connected=False, node_name=node_name, secure=secure, port=port_val,
        error_category=None if configured else "not_configured",
    )
    # Per-node summaries (config-level; live connected flags overlaid below).
    try:
        from utils import lavalink_diag as _lldiag

        _pool_nodes = {}
        try:
            _pool_nodes = {str(k): v for k, v in (wavelink.Pool.nodes or {}).items()} if hasattr(wavelink.Pool, "nodes") else {}
        except Exception:
            _pool_nodes = {}
        status.nodes = [
            LavalinkNodeSummary(
                node_name=cfg["node_name"], host=cfg["host"] or None, port=cfg["port"] or None,
                secure=cfg["secure_explicit"], password_present=cfg["password_present"],
                configured=cfg["configured"],
                connected=bool(getattr(_pool_nodes.get(cfg["node_name"]), "connected", False)) if cfg["node_name"] in _pool_nodes else None,
            )
            for cfg in _lldiag.parse_nodes()
        ]
        if status.nodes:
            status.node_name = status.nodes[0].node_name
    except Exception:
        pass

    if not configured:
        return status

    # wavelink.Pool.nodes is a mapping of identifier -> Node in wavelink 3.x.
    node = next(iter(wavelink.Pool.nodes.values()), None) if hasattr(wavelink.Pool, "nodes") else None
    if node is None:
        status.error_category = "node_unavailable"
        return status
    if not getattr(node, "connected", False):
        status.error_category = "node_unavailable"
        return status

    status.connected = True
    status.node = getattr(node, "identifier", None) or f"{getattr(node, 'uri', host)}"
    try:
        status.ping_ms = round(node.ping, 2) if node.ping is not None else None
    except Exception:
        status.ping_ms = None

    try:
        import asyncio as _asyncio

        stats = await _asyncio.wait_for(node.fetch_stats(), timeout=5)
        status.stats = LavalinkNodeStats(
            players=stats.players,
            playing=stats.playing,
            uptime=stats.uptime,
            memory_used=stats.memory.used,
            memory_allocated=stats.memory.allocated,
            cpu_cores=stats.cpu.cores,
            cpu_lavalink_load=round(stats.cpu.lavalink_load, 4)
        )
    except Exception as exc:
        # Node stats are optional; the connection state is still valid.
        print(f"[API] Lavalink stats fetch failed: {type(exc).__name__}: {exc}")

    try:
        player = node.get_player(guild_id)
        if player is not None and player.connected:
            current = player.current
            status.guild_player = LavalinkGuildPlayer(
                connected=True,
                channel_id=str(player.channel.id) if player.channel else None,
                channel=player.channel.name if player.channel else None,
                track=current.title if current else None,
                author=current.author if current else None,
                volume=player.volume,
                paused=bool(player.paused),
                queue_length=len(player.queue)
            )
    except Exception as exc:
        print(f"[API] Lavalink player lookup failed: {type(exc).__name__}: {exc}")

    return status


# ========== GUILD / BOT STATISTICS ==========

@router.get("/{guild_id}/stats", response_model=GuildStats, summary="Get guild and bot statistics", description="Returns per-guild composition metrics alongside bot-wide health numbers.")
async def get_guild_stats(guild_id: int, bot: "nylia" = Depends(get_bot)):
    import time as _time

    guild = bot.get_guild(guild_id)
    if guild is None:
        raise HTTPException(status_code=404, detail="Bot is not in this Discord server.")

    member_count = guild.member_count or 0
    bots = sum(1 for m in guild.members if m.bot) if guild.members else 0
    humans = member_count - bots

    text_channels = len(guild.text_channels)
    voice_channels = len(guild.voice_channels)
    categories = len(guild.categories)

    prefixes_cmds = len(set(bot.walk_commands()))
    slash_cmds = len(bot.tree.get_commands())

    created_at = None
    if getattr(guild, "created_at", None):
        created_at = guild.created_at.strftime("%b %Y")

    uptime_seconds = 0
    try:
        import psutil
        uptime_seconds = max(0, int(_time.time() - psutil.Process(os.getpid()).create_time()))
    except Exception:
        uptime_seconds = 0

    return GuildStats(
        guild_id=str(guild_id),
        name=guild.name,
        owner_id=str(guild.owner.id) if guild.owner else None,
        member_count=member_count,
        bots=bots,
        humans=humans,
        text_channels=text_channels,
        voice_channels=voice_channels,
        categories=categories,
        role_count=len(guild.roles),
        boost_level=guild.premium_tier,
        boost_count=guild.premium_subscription_count,
        created_at=created_at,
        bot_guilds=len(bot.guilds),
        bot_users=sum(g.member_count or 0 for g in bot.guilds),
        bot_commands=prefixes_cmds + slash_cmds,
        bot_latency_ms=round(bot.latency * 1000, 2),
        bot_uptime_seconds=uptime_seconds
    )


# ========== SECURITY OVERVIEW (aggregate read) ==========

@router.get("/{guild_id}/security", response_model=SecurityStatus, summary="Get security overview", description="Aggregates Anti-Nuke, AutoMod, verification and logging statuses into a single security score.")
async def get_guild_security(guild_id: int):
    import aiosqlite

    # --- Anti-Nuke ---
    antinuke_enabled = False
    whitelist_count = 0
    async with aiosqlite.connect("db/anti.db") as db:
        async with db.execute("SELECT status FROM antinuke WHERE guild_id = ?", (guild_id,)) as cursor:
            row = await cursor.fetchone()
        antinuke_enabled = bool(row[0]) if row else False

        # The whitelist table is only created when the Anti-Nuke cog runs.
        cursor = await db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='whitelisted_users'")
        if await cursor.fetchone():
            async with db.execute("SELECT COUNT(*) FROM whitelisted_users WHERE guild_id = ?", (guild_id,)) as wl_cursor:
                wl_row = await wl_cursor.fetchone()
                whitelist_count = wl_row[0] if wl_row else 0

        extraowner_count = 0
        cursor = await db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='extraowners'")
        if await cursor.fetchone():
            async with db.execute("SELECT COUNT(*) FROM extraowners WHERE guild_id = ?", (guild_id,)) as eo_cursor:
                eo_row = await eo_cursor.fetchone()
                extraowner_count = eo_row[0] if eo_row else 0

    # --- AutoMod ---
    automod_enabled = False
    automod_rules: List[str] = []
    async with aiosqlite.connect("db/automod.db") as db:
        async with db.execute("SELECT enabled FROM automod WHERE guild_id = ?", (guild_id,)) as cursor:
            am_row = await cursor.fetchone()
        automod_enabled = bool(am_row[0]) if am_row else False

        cursor = await db.execute("SELECT event, punishment FROM automod_punishments WHERE guild_id = ?", (guild_id,))
        automod_rules = [row[0] for row in await cursor.fetchall()]

    # --- Verification ---
    verification_enabled = False
    async with aiosqlite.connect("db/verification.db") as db:
        async with db.execute("SELECT enabled FROM verification_config WHERE guild_id = ?", (guild_id,)) as cursor:
            v_row = await cursor.fetchone()
        verification_enabled = bool(v_row[0]) if v_row else False

    # --- Logging (stored as JSON config, same source as the logging endpoints) ---
    logging_events: List[str] = []
    try:
        config_file = _logging_config_path()
        if os.path.exists(config_file):
            with open(config_file, "r") as f:
                data = json.load(f)
            guild_logging = data.get(str(guild_id), {}).get("log_enabled", {})
            logging_events = [event for event, enabled in guild_logging.items() if enabled]
    except Exception:
        logging_events = []

    weights = [
        (antinuke_enabled, 40),
        (automod_enabled, 25),
        (bool(automod_rules), 10),
        (verification_enabled, 15),
        (bool(logging_events), 10)
    ]
    score = sum(weight for hit, weight in weights if hit)
    # Hardening bonuses: a configured trust structure lowers nuke blast radius
    if extraowner_count > 0:
        score += 5
    if whitelist_count > 0:
        score += 5
    score = min(100, score)

    return SecurityStatus(
        guild_id=str(guild_id),
        antinuke_enabled=antinuke_enabled,
        antinuke_whitelist_count=whitelist_count,
        antinuke_extraowner_count=extraowner_count,
        automod_enabled=automod_enabled,
        automod_rules=automod_rules,
        verification_enabled=verification_enabled,
        logging_events=logging_events,
        score=score
    )


# --- Per-guild command controls (enforced by the bot in core/nylia.py) ---

COMMAND_CONTROLS_DB = "db/command_controls.db"


async def _controls_db():
    db = await aiosqlite.connect(COMMAND_CONTROLS_DB)
    await db.execute(
        "CREATE TABLE IF NOT EXISTS command_controls ("
        "guild_id TEXT NOT NULL, qualified_name TEXT NOT NULL, "
        "enabled INTEGER NOT NULL DEFAULT 1, allowed_roles TEXT NOT NULL DEFAULT '[]', "
        "allowed_channels TEXT NOT NULL DEFAULT '[]', cooldown_seconds INTEGER, "
        "updated_by TEXT, updated_at TEXT DEFAULT CURRENT_TIMESTAMP, "
        "PRIMARY KEY (guild_id, qualified_name))"
    )
    async with db.execute("PRAGMA table_info(command_controls)") as _cur:
        _cols = {r[1] for r in await _cur.fetchall()}
    for _col in ("allowed_users", "denied_users"):
        if _col not in _cols:
            await db.execute(f"ALTER TABLE command_controls ADD COLUMN {_col} TEXT NOT NULL DEFAULT '[]'")
    await db.commit()
    return db


class CommandControlUpdate(BaseModel):
    enabled: Optional[bool] = None
    allowed_roles: Optional[List[str]] = None
    allowed_channels: Optional[List[str]] = None
    allowed_users: Optional[List[str]] = None
    denied_users: Optional[List[str]] = None
    cooldown_seconds: Optional[int] = None


@router.get("/{guild_id}/command-controls", summary="List per-guild command restrictions")
async def list_command_controls(guild_id: int):
    db = await _controls_db()
    try:
        async with db.execute(
            "SELECT qualified_name, enabled, allowed_roles, allowed_channels, cooldown_seconds, updated_by, updated_at, allowed_users, denied_users "
            "FROM command_controls WHERE guild_id = ? ORDER BY qualified_name",
            (str(guild_id),),
        ) as cursor:
            rows = await cursor.fetchall()
    finally:
        await db.close()
    return {
        "guild_id": str(guild_id),
        "controls": [
            {
                "qualified_name": r[0],
                "enabled": bool(r[1]),
                "allowed_roles": json.loads(r[2] or "[]"),
                "allowed_channels": json.loads(r[3] or "[]"),
                "cooldown_seconds": r[4],
                "updated_by": r[5],
                "updated_at": r[6],
                "allowed_users": json.loads(r[7] or "[]"),
                "denied_users": json.loads(r[8] or "[]"),
            }
            for r in rows
        ],
    }


@router.put("/{guild_id}/command-controls/{qualified_name:path}", summary="Set a per-guild command restriction")
async def set_command_control(guild_id: int, qualified_name: str, data: CommandControlUpdate, request: Request, bot: "nylia" = Depends(get_bot)):
    known = {c.qualified_name.lower() for c in bot.walk_commands()}
    known |= {c.qualified_name.lower() for c in bot.tree.walk_commands()}
    if qualified_name.lower() not in known:
        raise HTTPException(status_code=404, detail=f"Unknown command: {qualified_name}")
    db = await _controls_db()
    try:
        async with db.execute(
            "SELECT enabled, allowed_roles, allowed_channels, cooldown_seconds, allowed_users, denied_users FROM command_controls WHERE guild_id = ? AND qualified_name = ?",
            (str(guild_id), qualified_name.lower()),
        ) as cursor:
            existing = await cursor.fetchone()
        enabled = int(data.enabled) if data.enabled is not None else (existing[0] if existing else 1)
        roles = data.allowed_roles if data.allowed_roles is not None else (json.loads(existing[1]) if existing else [])
        channels = data.allowed_channels if data.allowed_channels is not None else (json.loads(existing[2]) if existing else [])
        cooldown = data.cooldown_seconds if data.cooldown_seconds is not None else (existing[3] if existing else None)
        allowed_users = data.allowed_users if data.allowed_users is not None else (json.loads(existing[4]) if existing else [])
        denied_users = data.denied_users if data.denied_users is not None else (json.loads(existing[5]) if existing else [])
        if cooldown is not None and not (0 <= cooldown <= 86400):
            raise HTTPException(status_code=422, detail="cooldown_seconds must be between 0 and 86400")
        actor = getattr(request.state, "auth_user_id", None) or getattr(request.state, "auth_type", "server")
        await db.execute(
            "INSERT INTO command_controls (guild_id, qualified_name, enabled, allowed_roles, allowed_channels, cooldown_seconds, allowed_users, denied_users, updated_by, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP) "
            "ON CONFLICT(guild_id, qualified_name) DO UPDATE SET enabled=excluded.enabled, allowed_roles=excluded.allowed_roles, "
            "allowed_channels=excluded.allowed_channels, cooldown_seconds=excluded.cooldown_seconds, allowed_users=excluded.allowed_users, denied_users=excluded.denied_users, updated_by=excluded.updated_by, updated_at=CURRENT_TIMESTAMP",
            (str(guild_id), qualified_name.lower(), enabled, json.dumps([str(x) for x in roles]), json.dumps([str(x) for x in channels]), cooldown, json.dumps([str(x) for x in allowed_users]), json.dumps([str(x) for x in denied_users]), str(actor)),
        )
        await db.commit()
    finally:
        await db.close()
    return {"status": "success", "guild_id": str(guild_id), "qualified_name": qualified_name.lower(), "enabled": bool(enabled)}


@router.delete("/{guild_id}/command-controls/{qualified_name:path}", summary="Remove a per-guild command restriction")
async def delete_command_control(guild_id: int, qualified_name: str):
    db = await _controls_db()
    try:
        await db.execute(
            "DELETE FROM command_controls WHERE guild_id = ? AND qualified_name = ?",
            (str(guild_id), qualified_name.lower()),
        )
        await db.commit()
    finally:
        await db.close()
    return {"status": "success"}


@router.get("/{guild_id}/audit-logs", summary="Dashboard configuration audit history for this guild ONLY (strict guild isolation)")
async def get_guild_audit_logs(guild_id: int, limit: int = 100, offset: int = 0, module: str | None = None):
    # STRICT ISOLATION: this endpoint only ever returns rows whose guild_id
    # exactly matches the path guild (server-side verified upstream in
    # verify_api_key). System-wide (global-scope) rows are never included.
    # Legacy rows with NULL scope are treated as guild rows only when their
    # guild_id matches — global rows have guild_id NULL and cannot leak here.
    limit = max(1, min(limit, 500))
    offset = max(0, offset)
    clauses = ["guild_id = ?", "(scope = 'guild' OR scope IS NULL)"]
    params: list = [str(guild_id)]
    if module:
        clauses.append("module = ?")
        params.append(module)
    where = "WHERE " + " AND ".join(clauses)
    db = await aiosqlite.connect("db/admin_config.db")
    try:
        await db.execute(
            "CREATE TABLE IF NOT EXISTS audit_log (id INTEGER PRIMARY KEY AUTOINCREMENT, actor_id TEXT, action TEXT, detail TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, guild_id TEXT, module TEXT, result TEXT, scope TEXT DEFAULT 'guild', target_id TEXT, metadata TEXT)"
        )
        async with db.execute("PRAGMA table_info(audit_log)") as _cur:
            _cols = {row[1] for row in await _cur.fetchall()}
        for _col, _ddl in (
            ("guild_id", "ALTER TABLE audit_log ADD COLUMN guild_id TEXT"),
            ("module", "ALTER TABLE audit_log ADD COLUMN module TEXT"),
            ("result", "ALTER TABLE audit_log ADD COLUMN result TEXT"),
            ("scope", "ALTER TABLE audit_log ADD COLUMN scope TEXT DEFAULT 'guild'"),
            ("target_id", "ALTER TABLE audit_log ADD COLUMN target_id TEXT"),
            ("metadata", "ALTER TABLE audit_log ADD COLUMN metadata TEXT"),
        ):
            if _col not in _cols:
                await db.execute(_ddl)
        await db.execute("CREATE INDEX IF NOT EXISTS idx_audit_guild ON audit_log (guild_id, created_at)")
        await db.commit()
        async with db.execute(
            f"SELECT actor_id, action, detail, created_at, guild_id, module, result, scope, target_id, metadata FROM audit_log {where} ORDER BY id DESC LIMIT ? OFFSET ?",
            (*params, limit, offset),
        ) as cursor:
            rows = await cursor.fetchall()
        async with db.execute(f"SELECT COUNT(*) FROM audit_log {where}", params) as cursor:
            total = (await cursor.fetchone())[0]
    finally:
        await db.close()
    return {
        "guild_id": str(guild_id),
        "scope": "guild",
        "total": total,
        "entries": [
            {
                "actor_id": r[0], "action": r[1], "detail": r[2], "created_at": r[3],
                "guild_id": r[4], "module": r[5], "result": r[6],
                "scope": r[7] or "guild", "target_id": r[8], "metadata": r[9],
            }
            for r in rows
        ],
    }


# --- Role management + backup/restore (Dashboard-driven, hierarchy-checked) ---

ROLE_BACKUPS_DB = "db/role_backups.db"


async def _role_backups_db():
    db = await aiosqlite.connect(ROLE_BACKUPS_DB)
    await db.execute(
        "CREATE TABLE IF NOT EXISTS role_backups (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "guild_id TEXT NOT NULL, created_by TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, payload TEXT NOT NULL)"
    )
    await db.commit()
    return db


class RoleCreateBody(BaseModel):
    name: str
    color: Optional[int] = None
    permissions: Optional[int] = None
    hoist: bool = False
    mentionable: bool = False


class RoleUpdateBody(BaseModel):
    name: Optional[str] = None
    color: Optional[int] = None
    permissions: Optional[int] = None
    hoist: Optional[bool] = None
    mentionable: Optional[bool] = None


class RoleRestoreBody(BaseModel):
    role_names: Optional[List[str]] = None


def _actor_id(request: Request) -> str:
    return str(getattr(request.state, "auth_user_id", None) or getattr(request.state, "auth_type", "server"))


def _role_guild_or_404(bot, guild_id: int):
    guild = bot.get_guild(guild_id)
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found")
    if not guild.me or not guild.me.guild_permissions.manage_roles:
        raise HTTPException(status_code=403, detail="The bot is missing the Manage Roles permission in this server")
    return guild


def _check_role_hierarchy(guild, role) -> None:
    if role.id == guild.id:
        raise HTTPException(status_code=403, detail="The @everyone role cannot be modified")
    if getattr(role, "managed", False):
        raise HTTPException(status_code=403, detail="Managed (integration) roles cannot be modified")
    if guild.me.top_role.position <= role.position:
        raise HTTPException(status_code=403, detail="That role is at or above the bot's highest role")


@router.post("/{guild_id}/roles", summary="Create a role (bot Manage Roles + hierarchy checked)")
async def create_guild_role(guild_id: int, data: RoleCreateBody, request: Request, bot: "nylia" = Depends(get_bot)):
    guild = _role_guild_or_404(bot, guild_id)
    name = (data.name or "").strip()
    if not name or len(name) > 100:
        raise HTTPException(status_code=422, detail="Role name must be 1-100 characters")
    try:
        role = await guild.create_role(
            name=name,
            permissions=discord.Permissions(data.permissions or 0),
            colour=discord.Colour(data.color) if data.color is not None else discord.Colour.default(),
            hoist=data.hoist,
            mentionable=data.mentionable,
            reason=f"Nylia dashboard role create by {_actor_id(request)}",
        )
    except discord.Forbidden:
        raise HTTPException(status_code=403, detail="Discord denied role creation (check bot Manage Roles and hierarchy)")
    except discord.HTTPException as e:
        raise HTTPException(status_code=502, detail=f"Discord role creation failed: {e}")
    return {"id": str(role.id), "name": role.name, "color": role.color.value, "position": role.position}


@router.patch("/{guild_id}/roles/{role_id}", summary="Edit a role (hierarchy checked)")
async def edit_guild_role(guild_id: int, role_id: int, data: RoleUpdateBody, request: Request, bot: "nylia" = Depends(get_bot)):
    guild = _role_guild_or_404(bot, guild_id)
    role = guild.get_role(role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    _check_role_hierarchy(guild, role)
    kwargs = {"reason": f"Nylia dashboard role edit by {_actor_id(request)}"}
    if data.name is not None:
        kwargs["name"] = data.name.strip()[:100]
    if data.color is not None:
        kwargs["colour"] = discord.Colour(data.color)
    if data.permissions is not None:
        kwargs["permissions"] = discord.Permissions(data.permissions)
    if data.hoist is not None:
        kwargs["hoist"] = data.hoist
    if data.mentionable is not None:
        kwargs["mentionable"] = data.mentionable
    try:
        await role.edit(**kwargs)
    except discord.Forbidden:
        raise HTTPException(status_code=403, detail="Discord denied role edit (hierarchy/permission)")
    except discord.HTTPException as e:
        raise HTTPException(status_code=502, detail=f"Discord role edit failed: {e}")
    return {"id": str(role.id), "name": role.name, "color": role.color.value, "position": role.position}


@router.delete("/{guild_id}/roles/{role_id}", summary="Delete a role (hierarchy checked; dashboard confirms first)")
async def delete_guild_role(guild_id: int, role_id: int, request: Request, bot: "nylia" = Depends(get_bot)):
    guild = _role_guild_or_404(bot, guild_id)
    role = guild.get_role(role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    _check_role_hierarchy(guild, role)
    try:
        await role.delete(reason=f"Nylia dashboard role delete by {_actor_id(request)}")
    except discord.Forbidden:
        raise HTTPException(status_code=403, detail="Discord denied role deletion (hierarchy/permission)")
    except discord.HTTPException as e:
        raise HTTPException(status_code=502, detail=f"Discord role deletion failed: {e}")
    return {"status": "success", "deleted_role_id": str(role_id)}


def _role_snapshot(role) -> dict:
    return {
        "name": role.name,
        "color": role.color.value,
        "permissions": role.permissions.value,
        "hoist": bool(role.hoist),
        "mentionable": bool(role.mentionable),
        "position": role.position,
    }


@router.post("/{guild_id}/roles/backup", summary="Create a role backup snapshot")
async def create_role_backup(guild_id: int, request: Request, bot: "nylia" = Depends(get_bot)):
    guild = _role_guild_or_404(bot, guild_id)
    payload = [_role_snapshot(r) for r in guild.roles if r.id != guild.id and not r.managed]
    db = await _role_backups_db()
    try:
        cursor = await db.execute(
            "INSERT INTO role_backups (guild_id, created_by, payload) VALUES (?, ?, ?)",
            (str(guild_id), _actor_id(request), json.dumps(payload)),
        )
        await db.commit()
        backup_id = cursor.lastrowid
    finally:
        await db.close()
    return {"id": backup_id, "guild_id": str(guild_id), "role_count": len(payload)}


@router.get("/{guild_id}/roles/backups", summary="List role backups for this guild")
async def list_role_backups(guild_id: int):
    db = await _role_backups_db()
    try:
        async with db.execute(
            "SELECT id, created_by, created_at, payload FROM role_backups WHERE guild_id = ? ORDER BY id DESC",
            (str(guild_id),),
        ) as cursor:
            rows = await cursor.fetchall()
    finally:
        await db.close()
    return {
        "guild_id": str(guild_id),
        "backups": [
            {"id": r[0], "created_by": r[1], "created_at": r[2], "role_count": len(json.loads(r[3] or "[]"))}
            for r in rows
        ],
    }


@router.post("/{guild_id}/roles/backups/{backup_id}/restore", summary="Restore missing roles from a backup (existing roles are skipped, never overwritten)")
async def restore_role_backup(guild_id: int, backup_id: int, data: RoleRestoreBody, request: Request, bot: "nylia" = Depends(get_bot)):
    guild = _role_guild_or_404(bot, guild_id)
    db = await _role_backups_db()
    try:
        async with db.execute(
            "SELECT payload FROM role_backups WHERE id = ? AND guild_id = ?", (backup_id, str(guild_id))
        ) as cursor:
            row = await cursor.fetchone()
    finally:
        await db.close()
    if not row:
        raise HTTPException(status_code=404, detail="Backup not found for this guild")
    wanted = set(data.role_names or [])
    existing = {r.name.lower() for r in guild.roles}
    created: list[dict] = []
    skipped: list[str] = []
    failed: list[dict] = []
    for snap in json.loads(row[0] or "[]"):
        name = snap.get("name") or ""
        if wanted and name not in wanted:
            continue
        if name.lower() in existing:
            skipped.append(name)
            continue
        try:
            role = await guild.create_role(
                name=name[:100],
                permissions=discord.Permissions(int(snap.get("permissions") or 0)),
                colour=discord.Colour(int(snap.get("color") or 0)),
                hoist=bool(snap.get("hoist")),
                mentionable=bool(snap.get("mentionable")),
                reason=f"Nylia dashboard role restore (backup {backup_id}) by {_actor_id(request)}",
            )
            created.append({"name": role.name, "id": str(role.id)})
        except discord.HTTPException as e:
            failed.append({"name": name, "error": str(e)})
    return {"created": created, "skipped_existing": skipped, "failed": failed}




# ========== AUTOMATION PLUS (events/honeypot/role-guard/bump/partnership/pin/nickname) ==========

AUTOMATION_DB = "db/automation_plus.db"


async def _automation_db():
    db = await aiosqlite.connect(AUTOMATION_DB)
    await db.execute("CREATE TABLE IF NOT EXISTS automation_config (guild_id INTEGER PRIMARY KEY, config TEXT NOT NULL DEFAULT '{}')")
    await db.execute("CREATE TABLE IF NOT EXISTS automation_incidents (id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL, kind TEXT, actor_id INTEGER, target_id INTEGER, detail TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    await db.execute("CREATE TABLE IF NOT EXISTS bump_state (guild_id INTEGER PRIMARY KEY, last_ts REAL, reminded_for REAL)")
    await db.execute("CREATE TABLE IF NOT EXISTS partnerships (id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL, name TEXT, invite_url TEXT, notes TEXT, verified INTEGER DEFAULT 0, created_by INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    await db.commit()
    return db


class AutomationConfigBody(BaseModel):
    config: dict


class AutomationTestBody(BaseModel):
    kind: str
    channel_id: Optional[str] = None


@router.get("/{guild_id}/automation", summary="Get extended automation configuration")
async def get_automation_config(guild_id: int):
    db = await _automation_db()
    try:
        async with db.execute("SELECT config FROM automation_config WHERE guild_id=?", (guild_id,)) as cur:
            row = await cur.fetchone()
        async with db.execute("SELECT last_ts FROM bump_state WHERE guild_id=?", (guild_id,)) as cur:
            bump_row = await cur.fetchone()
    finally:
        await db.close()
    cfg = {}
    if row:
        try:
            cfg = json.loads(row[0] or "{}")
        except Exception:
            cfg = {}
    return {"guild_id": str(guild_id), "config": cfg, "bump_last_ts": bump_row[0] if bump_row else None}


@router.patch("/{guild_id}/automation", summary="Save extended automation configuration")
async def patch_automation_config(guild_id: int, data: AutomationConfigBody, bot: "nylia" = Depends(get_bot)):
    if not isinstance(data.config, dict):
        raise HTTPException(status_code=422, detail="config must be an object")
    db = await _automation_db()
    try:
        await db.execute(
            "INSERT OR REPLACE INTO automation_config (guild_id, config) VALUES (?, ?)",
            (guild_id, json.dumps(data.config)),
        )
        await db.commit()
    finally:
        await db.close()
    cog = bot.get_cog("AutomationPlus")
    if cog is not None and hasattr(cog, "invalidate"):
        cog.invalidate(guild_id)
    return {"status": "success", "guild_id": str(guild_id)}


@router.post("/{guild_id}/automation/test", summary="Send a real test embed to the configured channel")
async def post_automation_test(guild_id: int, data: AutomationTestBody, bot: "nylia" = Depends(get_bot)):
    guild = bot.get_guild(guild_id)
    if guild is None:
        raise HTTPException(status_code=404, detail="Guild not found")
    if data.kind not in ("leave", "ban", "unban", "member_update", "boost", "bump"):
        raise HTTPException(status_code=422, detail="kind must be leave/ban/unban/member_update/boost/bump")
    db = await _automation_db()
    try:
        async with db.execute("SELECT config FROM automation_config WHERE guild_id=?", (guild_id,)) as cur:
            row = await cur.fetchone()
    finally:
        await db.close()
    cfg = {}
    if row:
        try:
            cfg = json.loads(row[0] or "{}")
        except Exception:
            cfg = {}
    section = dict(cfg.get(data.kind, {}) or {})
    channel_id = data.channel_id or section.get("channel_id")
    if not channel_id:
        raise HTTPException(status_code=422, detail="No channel configured for this test (and none supplied)")
    channel = guild.get_channel(int(channel_id))
    if not isinstance(channel, discord.TextChannel):
        raise HTTPException(status_code=404, detail="Channel not found in this guild")
    me = guild.me
    if me is None or not channel.permissions_for(me).send_messages:
        raise HTTPException(status_code=403, detail="Bot cannot send messages in that channel")
    title = section.get("title") or f"Test: {data.kind}"
    desc = section.get("description") or "This is a test message from the Nylia dashboard Automation page."
    embed = discord.Embed(title=f"[TEST] {title}"[:256], description=str(desc)[:4000], color=0x5865F2)
    embed.set_footer(text="Nylia Automation test")
    msg = await channel.send(embed=embed)
    return {"status": "success", "message_id": str(msg.id), "channel_id": str(channel.id)}


@router.get("/{guild_id}/automation/incidents", summary="List automation delivery/incident history for this guild")
async def get_automation_incidents(guild_id: int, limit: int = 100):
    limit = max(1, min(limit, 500))
    db = await _automation_db()
    try:
        async with db.execute(
            "SELECT id, kind, actor_id, target_id, detail, created_at FROM automation_incidents WHERE guild_id=? ORDER BY id DESC LIMIT ?",
            (guild_id, limit),
        ) as cur:
            rows = await cur.fetchall()
    finally:
        await db.close()
    return [
        {"id": r[0], "kind": r[1], "actor_id": str(r[2]) if r[2] else None, "target_id": str(r[3]) if r[3] else None, "detail": r[4], "created_at": r[5]}
        for r in rows
    ]


class PartnershipBody(BaseModel):
    name: str
    invite_url: str
    notes: Optional[str] = None
    verified: Optional[bool] = False


@router.get("/{guild_id}/partnerships", summary="List partnership records for this guild")
async def list_partnerships(guild_id: int):
    db = await _automation_db()
    try:
        async with db.execute(
            "SELECT id, name, invite_url, notes, verified, created_by, created_at FROM partnerships WHERE guild_id=? ORDER BY id DESC",
            (guild_id,),
        ) as cur:
            rows = await cur.fetchall()
    finally:
        await db.close()
    return [
        {"id": r[0], "name": r[1], "invite_url": r[2], "notes": r[3], "verified": bool(r[4]), "created_by": str(r[5]) if r[5] else None, "created_at": r[6]}
        for r in rows
    ]


@router.post("/{guild_id}/partnerships", summary="Create a partnership record (staff-entered; never auto-trusted)")
async def create_partnership(guild_id: int, data: PartnershipBody, request: Request, bot: "nylia" = Depends(get_bot)):
    guild = bot.get_guild(guild_id)
    if guild is None:
        raise HTTPException(status_code=404, detail="Guild not found")
    name = (data.name or "").strip()
    invite = (data.invite_url or "").strip()
    if not name or not invite:
        raise HTTPException(status_code=422, detail="name and invite_url are required")
    db = await _automation_db()
    try:
        cur = await db.execute(
            "INSERT INTO partnerships (guild_id, name, invite_url, notes, verified, created_by) VALUES (?,?,?,?,?,?)",
            (guild_id, name[:200], invite[:500], (data.notes or "")[:2000], 1 if data.verified else 0, _actor_id(request)),
        )
        pid = cur.lastrowid
        async with db.execute("SELECT config FROM automation_config WHERE guild_id=?", (guild_id,)) as cur2:
            row = await cur2.fetchone()
        cfg = json.loads(row[0] or "{}") if row else {}
        await db.commit()
    finally:
        await db.close()
    announce = (cfg.get("partnership") or {}).get("announce_channel_id")
    if announce:
        ch = guild.get_channel(int(announce))
        if isinstance(ch, discord.TextChannel):
            embed = discord.Embed(title="🤝 New Partnership", description=f"**{name}**\n{invite}\n\n{(data.notes or '')[:1000]}", color=0x2ECC71)
            try:
                await ch.send(embed=embed)
            except Exception:
                pass
    return {"id": pid, "status": "success"}


@router.patch("/{guild_id}/partnerships/{partnership_id}", summary="Update verification status of a partnership")
async def patch_partnership(guild_id: int, partnership_id: int, data: PartnershipBody):
    db = await _automation_db()
    try:
        cur = await db.execute(
            "UPDATE partnerships SET name=?, invite_url=?, notes=?, verified=? WHERE id=? AND guild_id=?",
            (data.name[:200], data.invite_url[:500], (data.notes or "")[:2000], 1 if data.verified else 0, partnership_id, guild_id),
        )
        await db.commit()
        changed = cur.rowcount
    finally:
        await db.close()
    if not changed:
        raise HTTPException(status_code=404, detail="Partnership not found")
    return {"status": "success"}


@router.delete("/{guild_id}/partnerships/{partnership_id}", summary="Delete a partnership record")
async def delete_partnership(guild_id: int, partnership_id: int):
    db = await _automation_db()
    try:
        cur = await db.execute("DELETE FROM partnerships WHERE id=? AND guild_id=?", (partnership_id, guild_id))
        await db.commit()
        changed = cur.rowcount
    finally:
        await db.close()
    if not changed:
        raise HTTPException(status_code=404, detail="Partnership not found")
    return {"status": "success"}


# ========== STARBOARD (existing cog storage) ==========

class StarboardBody(BaseModel):
    channel_id: Optional[str] = None
    threshold: Optional[int] = None
    enabled: Optional[bool] = None


@router.get("/{guild_id}/starboard", summary="Get starboard configuration")
async def get_starboard(guild_id: int):
    db = await aiosqlite.connect("db/starboard.db")
    try:
        await db.execute("CREATE TABLE IF NOT EXISTS starboard_config (guild_id INTEGER PRIMARY KEY, channel_id INTEGER, threshold INTEGER DEFAULT 3)")
        await db.commit()
        async with db.execute("SELECT channel_id, threshold FROM starboard_config WHERE guild_id=?", (guild_id,)) as cur:
            row = await cur.fetchone()
    finally:
        await db.close()
    if not row:
        return {"guild_id": str(guild_id), "enabled": False, "channel_id": None, "threshold": 3}
    return {"guild_id": str(guild_id), "enabled": row[0] is not None, "channel_id": str(row[0]) if row[0] else None, "threshold": row[1] or 3}


@router.patch("/{guild_id}/starboard", summary="Save starboard configuration")
async def patch_starboard(guild_id: int, data: StarboardBody):
    db = await aiosqlite.connect("db/starboard.db")
    try:
        await db.execute("CREATE TABLE IF NOT EXISTS starboard_config (guild_id INTEGER PRIMARY KEY, channel_id INTEGER, threshold INTEGER DEFAULT 3)")
        async with db.execute("SELECT channel_id, threshold FROM starboard_config WHERE guild_id=?", (guild_id,)) as cur:
            existing = await cur.fetchone()
        channel_id = data.channel_id if data.channel_id is not None else (str(existing[0]) if existing and existing[0] else None)
        threshold = data.threshold if data.threshold is not None else (existing[1] if existing else 3)
        threshold = max(1, min(int(threshold or 3), 50))
        if data.enabled is False:
            await db.execute("DELETE FROM starboard_config WHERE guild_id=?", (guild_id,))
        else:
            if not channel_id:
                raise HTTPException(status_code=422, detail="channel_id is required to enable starboard")
            await db.execute(
                "INSERT OR REPLACE INTO starboard_config (guild_id, channel_id, threshold) VALUES (?,?,?)",
                (guild_id, int(channel_id), threshold),
            )
        await db.commit()
    finally:
        await db.close()
    return {"status": "success", "channel_id": channel_id, "threshold": threshold}


# ========== GIVEAWAYS (existing Giveaway cog storage) ==========

GIVEAWAYS_DB = "db/giveaways.db"


async def _giveaway_row(guild_id: int, message_id: int):
    db = await aiosqlite.connect(GIVEAWAYS_DB)
    try:
        async with db.execute(
            "SELECT guild_id, host_id, start_time, ends_at, prize, winners, message_id, channel_id FROM Giveaway WHERE guild_id=? AND message_id=?",
            (guild_id, message_id),
        ) as cur:
            return await cur.fetchone()
    finally:
        await db.close()


@router.get("/{guild_id}/giveaways", summary="List giveaways for this guild")
async def list_giveaways(guild_id: int):
    db = await aiosqlite.connect(GIVEAWAYS_DB)
    try:
        await db.execute("CREATE TABLE IF NOT EXISTS Giveaway (guild_id INTEGER, host_id INTEGER, start_time TIMESTAMP, ends_at TIMESTAMP, prize TEXT, winners INTEGER, message_id INTEGER, channel_id INTEGER, PRIMARY KEY (guild_id, message_id))")
        await db.commit()
        async with db.execute(
            "SELECT host_id, start_time, ends_at, prize, winners, message_id, channel_id FROM Giveaway WHERE guild_id=? ORDER BY ends_at ASC",
            (guild_id,),
        ) as cur:
            rows = await cur.fetchall()
    finally:
        await db.close()
    return [
        {"host_id": str(r[0]), "start_time": str(r[1]), "ends_at": float(r[2]) if r[2] else None, "prize": r[3], "winners": r[4], "message_id": str(r[5]), "channel_id": str(r[6])}
        for r in rows
    ]


class GiveawayCreateBody(BaseModel):
    channel_id: str
    prize: str
    winners: int = 1
    duration_seconds: int = 3600
    required_role_id: Optional[str] = None
    excluded_role_ids: Optional[List[str]] = None


async def _giveaway_entrants(channel, message_id: int, bot, required_role_id=None, excluded_role_ids=None):
    msg = await channel.fetch_message(message_id)
    tadaa = "<a:tadaa:1586636554531639497>"
    reaction = discord.utils.get(msg.reactions, emoji=tadaa) or (msg.reactions[0] if msg.reactions else None)
    if reaction is None:
        return msg, []
    ids = [u.id async for u in reaction.users() if u.id != bot.user.id and not getattr(u, "bot", False)]
    guild = msg.guild
    excluded = {int(x) for x in (excluded_role_ids or [])}
    out = []
    for uid in ids:
        member = guild.get_member(uid) if guild else None
        if excluded and member and (excluded & {r.id for r in member.roles}):
            continue
        if required_role_id and member and int(required_role_id) not in {r.id for r in member.roles}:
            continue
        out.append(uid)
    return msg, out


@router.post("/{guild_id}/giveaways", summary="Create a giveaway (posts the real giveaway message)")
async def create_giveaway(guild_id: int, data: GiveawayCreateBody, request: Request, bot: "nylia" = Depends(get_bot)):
    guild = bot.get_guild(guild_id)
    if guild is None:
        raise HTTPException(status_code=404, detail="Guild not found")
    channel = guild.get_channel(int(data.channel_id))
    if not isinstance(channel, discord.TextChannel):
        raise HTTPException(status_code=404, detail="Channel not found")
    if not (data.prize or "").strip():
        raise HTTPException(status_code=422, detail="prize is required")
    winners = max(1, min(int(data.winners or 1), 20))
    duration = max(10, min(int(data.duration_seconds or 3600), 30 * 86400))
    import time as _time
    ends = _time.time() + duration
    desc = f"Winner(s): **{winners}**\nEnds <t:{round(ends)}:R> (<t:{round(ends)}:f>)\n\nReact with 🎉 to participate!"
    if data.required_role_id:
        desc += f"\nRequired role: <@&{data.required_role_id}>"
    embed = discord.Embed(title=f"🎉 {data.prize}"[:256], description=desc, color=0xF1C40F)
    msg = await channel.send("🎉 **GIVEAWAY** 🎉", embed=embed)
    await msg.add_reaction("<a:tadaa:1586636554531639497>")
    db = await aiosqlite.connect(GIVEAWAYS_DB)
    try:
        await db.execute(
            "INSERT INTO Giveaway (guild_id, host_id, start_time, ends_at, prize, winners, message_id, channel_id) VALUES (?,?,?,?,?,?,?,?)",
            (guild_id, int(_actor_id(request)) if str(_actor_id(request)).isdigit() else 0, _time.time(), ends, data.prize.strip()[:200], winners, msg.id, channel.id),
        )
        await db.commit()
    finally:
        await db.close()
    return {"status": "success", "message_id": str(msg.id), "channel_id": str(channel.id), "ends_at": ends}


@router.post("/{guild_id}/giveaways/{message_id}/end", summary="End a giveaway now and announce winners")
async def end_giveaway(guild_id: int, message_id: int, bot: "nylia" = Depends(get_bot)):
    row = await _giveaway_row(guild_id, message_id)
    if not row:
        raise HTTPException(status_code=404, detail="Giveaway not found")
    guild = bot.get_guild(guild_id)
    channel = guild.get_channel(int(row[7])) if guild else None
    import random as _random
    winners_ids: list[int] = []
    if channel is not None:
        try:
            _msg, entrants = await _giveaway_entrants(channel, message_id, bot)
            picks = min(len(entrants), int(row[5] or 1))
            winners_ids = _random.sample(entrants, k=picks) if picks else []
            mention = ", ".join(f"<@{i}>" for i in winners_ids) or "No valid entrants"
            embed = discord.Embed(title=f"🎉 Giveaway ended: {row[4]}", description=f"Winner(s): {mention}", color=0x2ECC71)
            await channel.send(embed=embed)
        except discord.HTTPException as e:
            raise HTTPException(status_code=502, detail=f"Discord error ending giveaway: {e}")
    db = await aiosqlite.connect(GIVEAWAYS_DB)
    try:
        await db.execute("DELETE FROM Giveaway WHERE guild_id=? AND message_id=?", (guild_id, message_id))
        await db.commit()
    finally:
        await db.close()
    return {"status": "success", "winners": [str(i) for i in winners_ids], "entrants": len(winners_ids)}


@router.post("/{guild_id}/giveaways/{message_id}/reroll", summary="Reroll winners for an ended message's entrants (announces new picks)")
async def reroll_giveaway(guild_id: int, message_id: int, bot: "nylia" = Depends(get_bot)):
    guild = bot.get_guild(guild_id)
    if guild is None:
        raise HTTPException(status_code=404, detail="Guild not found")
    row = await _giveaway_row(guild_id, message_id)
    prize = row[4] if row else "Giveaway"
    channel_id = int(row[7]) if row else None
    if channel_id is None:
        raise HTTPException(status_code=404, detail="Giveaway not found (reroll before ending, or supply an active giveaway)")
    channel = guild.get_channel(channel_id)
    import random as _random
    _msg, entrants = await _giveaway_entrants(channel, message_id, bot)
    if not entrants:
        raise HTTPException(status_code=422, detail="No eligible entrants to reroll from")
    picks = min(len(entrants), int((row[5] if row else 1) or 1))
    winners_ids = _random.sample(entrants, k=picks)
    mention = ", ".join(f"<@{i}>" for i in winners_ids)
    embed = discord.Embed(title=f"🎉 Reroll: {prize}", description=f"New winner(s): {mention}", color=0xF1C40F)
    await channel.send(embed=embed)
    return {"status": "success", "winners": [str(i) for i in winners_ids], "entrants": len(entrants)}


@router.delete("/{guild_id}/giveaways/{message_id}", summary="Cancel a giveaway (removes its record; message is edited if reachable)")
async def cancel_giveaway(guild_id: int, message_id: int, bot: "nylia" = Depends(get_bot)):
    row = await _giveaway_row(guild_id, message_id)
    if not row:
        raise HTTPException(status_code=404, detail="Giveaway not found")
    guild = bot.get_guild(guild_id)
    if guild:
        channel = guild.get_channel(int(row[7]))
        if channel:
            try:
                msg = await channel.fetch_message(message_id)
                await msg.edit(content="~~Giveaway cancelled~~", embed=discord.Embed(title="Giveaway cancelled", description=f"~~{row[4]}~~", color=0xE74C3C))
            except Exception:
                pass
    db = await aiosqlite.connect(GIVEAWAYS_DB)
    try:
        await db.execute("DELETE FROM Giveaway WHERE guild_id=? AND message_id=?", (guild_id, message_id))
        await db.commit()
    finally:
        await db.close()
    return {"status": "success"}


# ========== LEVELING reset/export (existing user_xp storage) ==========

class LevelingResetBody(BaseModel):
    user_id: Optional[str] = None
    confirm: bool = False


@router.get("/{guild_id}/leveling/export", summary="Export leveling XP rows for this guild (JSON)")
async def export_leveling(guild_id: int):
    db = await aiosqlite.connect("db/leveling.db")
    try:
        async with db.execute("SELECT user_id, xp, messages FROM user_xp WHERE guild_id=? ORDER BY xp DESC", (guild_id,)) as cur:
            rows = await cur.fetchall()
    finally:
        await db.close()
    return {"guild_id": str(guild_id), "count": len(rows), "rows": [{"user_id": str(r[0]), "xp": r[1], "messages": r[2]} for r in rows]}


@router.post("/{guild_id}/leveling/reset", summary="Reset leveling XP (one user or whole guild; requires confirm=true)")
async def reset_leveling(guild_id: int, data: LevelingResetBody):
    if not data.confirm:
        raise HTTPException(status_code=422, detail="confirm must be true to reset XP")
    db = await aiosqlite.connect("db/leveling.db")
    try:
        if data.user_id:
            cur = await db.execute("DELETE FROM user_xp WHERE guild_id=? AND user_id=?", (guild_id, int(data.user_id)))
            scope = f"user {data.user_id}"
        else:
            cur = await db.execute("DELETE FROM user_xp WHERE guild_id=?", (guild_id,))
            scope = "whole guild"
        deleted = cur.rowcount
        await db.commit()
    finally:
        await db.close()
    return {"status": "success", "scope": scope, "deleted_rows": deleted}


# ========== ROLE POSITION ==========

class RolePositionBody(BaseModel):
    position: int


@router.post("/{guild_id}/roles/{role_id}/position", summary="Move a role in hierarchy (bot top role is the ceiling)")
async def move_role_position(guild_id: int, role_id: int, data: RolePositionBody, request: Request, bot: "nylia" = Depends(get_bot)):
    guild = _role_guild_or_404(bot, guild_id)
    role = guild.get_role(role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    if role.id == guild.id:
        raise HTTPException(status_code=422, detail="The @everyone role cannot be moved")
    if getattr(role, "managed", False):
        raise HTTPException(status_code=422, detail="Managed roles cannot be moved")
    top = guild.me.top_role.position
    if not (1 <= data.position < top):
        raise HTTPException(status_code=422, detail=f"position must be between 1 and {top - 1} (below the bot's highest role at {top})")
    try:
        await role.edit(position=data.position, reason=f"Nylia dashboard role move by {_actor_id(request)}")
    except discord.Forbidden:
        raise HTTPException(status_code=403, detail="Discord denied the move (hierarchy/permission)")
    except discord.HTTPException as e:
        raise HTTPException(status_code=502, detail=f"Discord role move failed: {e}")
    return {"id": str(role.id), "name": role.name, "position": role.position}


# ========== PANEL PUBLISHING (tickets + button reaction roles) ==========

@router.post("/{guild_id}/tickets/publish", summary="Publish/update the ticket panel from saved dashboard configuration")
async def publish_ticket_panel(guild_id: int, request: Request, bot: "nylia" = Depends(get_bot)):
    guild = bot.get_guild(guild_id)
    if guild is None:
        raise HTTPException(status_code=404, detail="Guild not found")
    cog = bot.get_cog("Ticket System") or bot.get_cog("TicketCog")
    if cog is None:
        for c in bot.cogs.values():
            if c.__class__.__name__ in ("TicketCog",):
                cog = c
                break
    if cog is None or not hasattr(cog, "db"):
        raise HTTPException(status_code=503, detail="Ticket system cog is not loaded")
    cfg = cog.db.fetchone("SELECT panel_channel_id, embed_title, embed_description, embed_color, embed_image_url FROM guild_configs WHERE guild_id=?", (guild_id,))
    if not cfg or not cfg["panel_channel_id"]:
        raise HTTPException(status_code=422, detail="Ticket panel channel is not configured yet (save ticket settings first)")
    cats = cog.db.fetchall("SELECT category_id FROM ticket_categories WHERE guild_id=?", (guild_id,))
    if not cats:
        raise HTTPException(status_code=422, detail="No ticket categories configured yet")
    channel = guild.get_channel(int(cfg["panel_channel_id"]))
    if not isinstance(channel, discord.TextChannel):
        raise HTTPException(status_code=404, detail="Configured panel channel not found")
    from cogs.commands.ticket import TicketPanelView
    color = int(cfg["embed_color"]) if cfg["embed_color"] else 0x2B2D31
    embed = discord.Embed(title=cfg["embed_title"] or "Support Tickets", description=cfg["embed_description"] or "Open a support ticket below.", color=color)
    if cfg["embed_image_url"]:
        embed.set_image(url=cfg["embed_image_url"])
    if guild.icon:
        embed.set_author(name=f"{guild.name.upper()} SUPPORT", icon_url=guild.icon.url)
    view = TicketPanelView(cog, guild_id)
    msg = await channel.send(embed=embed, view=view)
    try:
        bot.add_view(TicketPanelView(cog, guild_id), message_id=msg.id)
    except Exception:
        pass
    try:
        _pdb = await db_manager.get_connection("db/ticket.db")
        await _pdb.execute("UPDATE guild_configs SET panel_message_id=? WHERE guild_id=?", (msg.id, guild_id))
        await _pdb.commit()
    except Exception as _persist_err:
        # Never leave an orphan panel message behind on persistence failure.
        try:
            await msg.delete()
        except Exception:
            pass
        raise HTTPException(status_code=502, detail=f"Panel sent but message ID could not be saved: {_persist_err}")
    return {"status": "success", "message_id": str(msg.id), "channel_id": str(channel.id)}


class RRPublishEntry(BaseModel):
    role_id: str
    emoji: Optional[str] = None


class RRPublishBody(BaseModel):
    channel_id: str
    title: str = "Self Roles"
    description: str = "Click a button below to add or remove a role:"
    color: Optional[int] = None
    entries: List[RRPublishEntry]


@router.post("/{guild_id}/reactionroles/publish", summary="Publish a button self-role panel with the given roles")
async def publish_rr_panel(guild_id: int, data: RRPublishBody, bot: "nylia" = Depends(get_bot)):
    guild = bot.get_guild(guild_id)
    if guild is None:
        raise HTTPException(status_code=404, detail="Guild not found")
    channel = guild.get_channel(int(data.channel_id))
    if not isinstance(channel, discord.TextChannel):
        raise HTTPException(status_code=404, detail="Channel not found")
    if not data.entries:
        raise HTTPException(status_code=422, detail="At least one role entry is required")
    resolved = []
    for e in data.entries[:25]:
        role = guild.get_role(int(e.role_id))
        if role is None:
            raise HTTPException(status_code=422, detail=f"Role not found: {e.role_id}")
        if guild.me and role >= guild.me.top_role:
            raise HTTPException(status_code=422, detail=f"Role {role.name} is at or above the bot's highest role")
        emoji_obj = None
        if e.emoji:
            try:
                emoji_obj = discord.PartialEmoji.from_str(str(e.emoji))
            except Exception:
                emoji_obj = str(e.emoji)
        resolved.append((role, emoji_obj))
    from cogs.commands.reactionroles import SelfRolePanelView
    embed = discord.Embed(title=data.title[:256], description=str(data.description)[:4000], color=int(data.color or 0x5865F2))
    embed.add_field(name="Roles", value="\n".join(f"• {r.mention}" for r, _ in resolved)[:1000], inline=False)
    msg = await channel.send(embed=embed, view=SelfRolePanelView(resolved))
    return {"status": "success", "message_id": str(msg.id), "channel_id": str(channel.id), "roles": len(resolved)}


# ========== RR PANELS + EMBED BUILDER + LAVALINK DIAGNOSTICS ==========

def _rr_role_meta(guild) -> dict:
    meta = {}
    for role in guild.roles:
        meta[str(role.id)] = {
            "name": role.name,
            "managed": bool(getattr(role, "managed", False)),
            "everyone": role.id == guild.id,
            "position": role.position,
            "permissions": int(getattr(getattr(role, "permissions", 0), "value", getattr(role, "permissions", 0)) or 0),
        }
    return meta


def _panel_out(panel: dict) -> dict:
    return {
        "id": panel["id"], "guild_id": panel["guild_id"], "channel_id": panel.get("channel_id"),
        "message_id": panel.get("message_id"), "mode": panel["mode"], "enabled": panel["enabled"],
        "title": panel["title"], "description": panel["description"], "color": panel["color"],
        "image_url": panel.get("image_url"), "thumbnail_url": panel.get("thumbnail_url"),
        "footer_text": panel.get("footer_text"), "options": panel["options"], "settings": panel["settings"],
        "created_by": panel.get("created_by"), "created_at": panel["created_at"], "updated_at": panel["updated_at"],
    }


def _validate_panel_payload(guild, data) -> dict:
    from utils import rr_panels as rrstore

    raw = data.model_dump() if hasattr(data, "model_dump") else data.dict()  # type: ignore[attr-defined]
    # settings may carry log_channel_id as string; normalize keeps it verbatim.
    try:
        panel = rrstore.normalize_panel(raw)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    bot_top = guild.me.top_role.position if guild.me else None
    errors = rrstore.validate_panel_against_guild(panel, _rr_role_meta(guild), bot_top)
    if errors:
        raise HTTPException(status_code=422, detail="; ".join(errors))
    return panel


def _get_guild_or_404(bot, guild_id: int):
    guild = bot.get_guild(guild_id)
    if guild is None:
        raise HTTPException(status_code=404, detail="Bot is not in this Discord server.")
    return guild


def _get_text_channel_or_400(guild, channel_id: str):
    try:
        cid = int(channel_id)
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="channel_id must be numeric")
    channel = guild.get_channel(cid)
    if not isinstance(channel, discord.TextChannel):
        raise HTTPException(status_code=404, detail="Channel not found in this server.")
    me = guild.me
    if me is None:
        raise HTTPException(status_code=503, detail="Bot member unavailable in guild cache.")
    perms = channel.permissions_for(me)
    if not perms.send_messages:
        raise HTTPException(status_code=403, detail="The bot lacks Send Messages permission in that channel.")
    return channel


@router.get("/{guild_id}/rr/panels", summary="List reaction-role panels (plus legacy bindings)")
async def list_rr_panels(guild_id: int, bot: "nylia" = Depends(get_bot)):
    from utils import rr_panels as rrstore

    _get_guild_or_404(bot, guild_id)
    cfg = await get_guild_rr(guild_id)
    panels = rrstore.list_panels(guild_id)
    return {
        "guild_id": str(guild_id),
        "dm_enabled": cfg.dm_enabled,
        "legacy_roles": [r.model_dump() for r in cfg.roles],
        "panels": [_panel_out(p) for p in panels],
    }


@router.post("/{guild_id}/rr/panels", summary="Create a reaction-role panel")
async def create_rr_panel(guild_id: int, request: Request, data: RRPanelIn, bot: "nylia" = Depends(get_bot)):
    from utils import rr_panels as rrstore

    guild = _get_guild_or_404(bot, guild_id)
    panel = _validate_panel_payload(guild, data)
    actor = _actor_id(request)
    created = rrstore.create_panel(guild_id, panel, created_by=int(actor) if str(actor).isdigit() else None)
    return _panel_out(created)


@router.patch("/{guild_id}/rr/panels/{panel_id}", summary="Update a reaction-role panel")
async def update_rr_panel(guild_id: int, panel_id: int, data: RRPanelIn, bot: "nylia" = Depends(get_bot)):
    from utils import rr_panels as rrstore

    guild = _get_guild_or_404(bot, guild_id)
    panel = _validate_panel_payload(guild, data)
    updated = rrstore.update_panel(panel_id, guild_id, panel)
    if updated is None:
        raise HTTPException(status_code=404, detail="Panel not found in this server.")
    return _panel_out(updated)


@router.delete("/{guild_id}/rr/panels/{panel_id}", summary="Delete a reaction-role panel")
async def delete_rr_panel(guild_id: int, panel_id: int, delete_message: bool = False, bot: "nylia" = Depends(get_bot)):
    from utils import rr_panels as rrstore

    guild = _get_guild_or_404(bot, guild_id)
    panel = rrstore.get_panel(panel_id, guild_id)
    if panel is None:
        raise HTTPException(status_code=404, detail="Panel not found in this server.")
    if delete_message and panel.get("message_id") and panel.get("channel_id"):
        channel = guild.get_channel(int(panel["channel_id"]))
        if isinstance(channel, discord.TextChannel):
            try:
                message = await channel.fetch_message(int(panel["message_id"]))
                if message.author.id == bot.user.id:
                    await message.delete()
            except discord.HTTPException:
                pass
    rrstore.delete_panel(panel_id, guild_id)
    return {"status": "success", "panel_id": panel_id}


@router.post("/{guild_id}/rr/panels/{panel_id}/duplicate", summary="Duplicate a reaction-role panel")
async def duplicate_rr_panel(guild_id: int, panel_id: int, request: Request, bot: "nylia" = Depends(get_bot)):
    from utils import rr_panels as rrstore

    _get_guild_or_404(bot, guild_id)
    actor = _actor_id(request)
    clone = rrstore.duplicate_panel(panel_id, guild_id, created_by=int(actor) if str(actor).isdigit() else None)
    if clone is None:
        raise HTTPException(status_code=404, detail="Panel not found in this server.")
    return _panel_out(clone)


@router.post("/{guild_id}/rr/panels/{panel_id}/publish", summary="Publish or update a reaction-role panel in Discord")
async def publish_saved_rr_panel(guild_id: int, panel_id: int, data: RRPanelPublishIn, bot: "nylia" = Depends(get_bot)):
    from utils import rr_panels as rrstore
    from cogs.commands.reactionroles import build_panel_embed, build_panel_view

    guild = _get_guild_or_404(bot, guild_id)
    panel = rrstore.get_panel(panel_id, guild_id)
    if panel is None:
        raise HTTPException(status_code=404, detail="Panel not found in this server.")
    errors = rrstore.validate_panel_against_guild(panel, _rr_role_meta(guild), guild.me.top_role.position if guild.me else None)
    if errors:
        raise HTTPException(status_code=422, detail="; ".join(errors))
    channel_id = data.channel_id or panel.get("channel_id")
    if not channel_id:
        raise HTTPException(status_code=422, detail="A channel is required to publish this panel.")
    channel = _get_text_channel_or_400(guild, str(channel_id))
    embed = build_panel_embed(panel)
    view = build_panel_view(panel, guild)
    message = None
    if panel.get("message_id") and panel.get("channel_id") and str(channel.id) == str(panel["channel_id"]):
        try:
            existing = await channel.fetch_message(int(panel["message_id"]))
            if existing.author.id == bot.user.id:
                await existing.edit(embed=embed, view=view if panel["mode"] != "reaction" else None)
                message = existing
        except discord.HTTPException:
            message = None
    if message is None:
        try:
            message = await channel.send(embed=embed, view=view if panel["mode"] != "reaction" else None)
        except discord.Forbidden:
            raise HTTPException(status_code=403, detail="The bot lacks permission to post in that channel.")
        except discord.HTTPException as exc:
            raise HTTPException(status_code=502, detail=f"Discord publish failed: {exc}")
    rrstore.set_panel_message(panel_id, guild_id, channel.id, message.id)
    if panel["mode"] == "reaction":
        from cogs.commands.reactionroles import _resolve_emoji

        for opt in panel["options"]:
            if opt.get("emoji"):
                try:
                    emoji_obj, _, _ = _resolve_emoji(bot, guild, str(opt["emoji"]))
                    await message.add_reaction(emoji_obj)
                except discord.HTTPException:
                    pass
        fresh = rrstore.get_panel(panel_id, guild_id)
        if fresh:
            rrstore.mirror_legacy_reactions(fresh)
    cog = bot.get_cog("ReactionRoles")
    if cog is not None and panel["mode"] in ("button", "select"):
        fresh = rrstore.get_panel(panel_id, guild_id)
        if fresh:
            await cog.register_panel_view(fresh)
    return {"status": "success", "panel_id": panel_id, "message_id": str(message.id), "channel_id": str(channel.id)}


@router.post("/{guild_id}/rr/panels/{panel_id}/unpublish", summary="Unpublish a reaction-role panel")
async def unpublish_rr_panel(guild_id: int, panel_id: int, delete_message: bool = True, bot: "nylia" = Depends(get_bot)):
    from utils import rr_panels as rrstore

    guild = _get_guild_or_404(bot, guild_id)
    panel = rrstore.get_panel(panel_id, guild_id)
    if panel is None:
        raise HTTPException(status_code=404, detail="Panel not found in this server.")
    if delete_message and panel.get("message_id") and panel.get("channel_id"):
        channel = guild.get_channel(int(panel["channel_id"]))
        if isinstance(channel, discord.TextChannel):
            try:
                message = await channel.fetch_message(int(panel["message_id"]))
                if message.author.id == bot.user.id:
                    await message.delete()
            except discord.HTTPException:
                pass
    rrstore.clear_panel_message(panel_id, guild_id)
    return {"status": "success", "panel_id": panel_id}


@router.get("/{guild_id}/rr/panels/{panel_id}/logs", summary="List panel role-assignment log entries")
async def list_rr_panel_logs(guild_id: int, panel_id: int, limit: int = 100, bot: "nylia" = Depends(get_bot)):
    from utils import rr_panels as rrstore

    _get_guild_or_404(bot, guild_id)
    if rrstore.get_panel(panel_id, guild_id) is None:
        raise HTTPException(status_code=404, detail="Panel not found in this server.")
    logs = [row for row in rrstore.list_assignment_log(guild_id, limit) if row.get("panel_id") == panel_id]
    return {"guild_id": str(guild_id), "panel_id": panel_id, "logs": logs}


@router.get("/{guild_id}/rr/logs", summary="List recent reaction-role assignment log entries")
async def list_rr_logs(guild_id: int, limit: int = 100, bot: "nylia" = Depends(get_bot)):
    from utils import rr_panels as rrstore

    _get_guild_or_404(bot, guild_id)
    return {"guild_id": str(guild_id), "logs": rrstore.list_assignment_log(guild_id, limit)}


# ── Embed builder ────────────────────────────────────────────────────────────

def _embed_payload(data: EmbedDataIn) -> dict:
    raw = data.model_dump() if hasattr(data, "model_dump") else data.dict()  # type: ignore[attr-defined]
    return {k: v for k, v in raw.items() if v is not None or k in ("fields", "timestamp")}


@router.get("/{guild_id}/embeds/templates", summary="List built-in and custom embed templates")
async def list_embed_templates(guild_id: int, bot: "nylia" = Depends(get_bot)):
    from utils import embed_builder

    _get_guild_or_404(bot, guild_id)
    builtin = [{"id": None, "name": name, "builtin": True, "embed": data} for name, data in embed_builder.BUILTIN_TEMPLATES.items()]
    custom = [{**t, "builtin": False} for t in embed_builder.list_templates(guild_id)]
    return {"guild_id": str(guild_id), "builtin": builtin, "custom": custom}


@router.get("/{guild_id}/embeds/variables", summary="List the embed variable catalog and guild custom variables")
async def list_embed_variables(guild_id: int, bot: "nylia" = Depends(get_bot)):
    from utils import embed_builder

    _get_guild_or_404(bot, guild_id)
    custom = embed_builder.list_custom_variables(guild_id)
    return {
        "guild_id": str(guild_id),
        "catalog": embed_builder.VARIABLE_CATALOG,
        "custom": [{"name": k, "value": v} for k, v in sorted(custom.items())],
        "filters": ["upper", "lower", "capitalize", "title", "number", "truncate:N", "date:FORMAT (e.g. date:DD/MM/YYYY)"],
        "conditionals": "{#if var}...{#else}...{/if}",
    }


@router.post("/{guild_id}/embeds/variables/custom", summary="Create/update a guild custom embed variable")
async def upsert_custom_variable(guild_id: int, data: EmbedCustomVarIn, bot: "nylia" = Depends(get_bot)):
    from utils import embed_builder

    _get_guild_or_404(bot, guild_id)
    try:
        saved = embed_builder.save_custom_variable(guild_id, data.name, data.value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return {"status": "success", **saved}


@router.delete("/{guild_id}/embeds/variables/custom/{name}", summary="Delete a guild custom embed variable")
async def remove_custom_variable(guild_id: int, name: str, bot: "nylia" = Depends(get_bot)):
    from utils import embed_builder

    _get_guild_or_404(bot, guild_id)
    if not embed_builder.delete_custom_variable(guild_id, name):
        raise HTTPException(status_code=404, detail="Custom variable not found in this server.")
    return {"status": "success", "name": name.strip().lower()}


@router.post("/{guild_id}/embeds/templates", summary="Create a custom embed template")
async def create_embed_template(guild_id: int, request: Request, data: EmbedTemplateIn, bot: "nylia" = Depends(get_bot)):
    from utils import embed_builder

    _get_guild_or_404(bot, guild_id)
    try:
        saved = embed_builder.save_template(guild_id, data.name.strip() or "Untitled", _embed_payload(data.embed),
                                            created_by=int(_actor_id(request)) if str(_actor_id(request)).isdigit() else None)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return {**saved, "builtin": False}


@router.patch("/{guild_id}/embeds/templates/{template_id}", summary="Update a custom embed template")
async def update_embed_template(guild_id: int, template_id: int, data: EmbedTemplateIn, bot: "nylia" = Depends(get_bot)):
    from utils import embed_builder

    _get_guild_or_404(bot, guild_id)
    if embed_builder.get_template(template_id, guild_id) is None:
        raise HTTPException(status_code=404, detail="Template not found in this server.")
    try:
        saved = embed_builder.save_template(guild_id, data.name.strip() or "Untitled", _embed_payload(data.embed), template_id=template_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return {**saved, "builtin": False}


@router.delete("/{guild_id}/embeds/templates/{template_id}", summary="Delete a custom embed template")
async def delete_embed_template(guild_id: int, template_id: int, bot: "nylia" = Depends(get_bot)):
    from utils import embed_builder

    _get_guild_or_404(bot, guild_id)
    if not embed_builder.delete_template(template_id, guild_id):
        raise HTTPException(status_code=404, detail="Template not found in this server.")
    return {"status": "success", "template_id": template_id}


@router.post("/{guild_id}/embeds/templates/{template_id}/duplicate", summary="Duplicate a custom embed template")
async def duplicate_embed_template(guild_id: int, template_id: int, request: Request, bot: "nylia" = Depends(get_bot)):
    from utils import embed_builder

    _get_guild_or_404(bot, guild_id)
    source = embed_builder.get_template(template_id, guild_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Template not found in this server.")
    saved = embed_builder.save_template(guild_id, f"{source['name']} (copy)"[:100], source["embed"],
                                        created_by=int(_actor_id(request)) if str(_actor_id(request)).isdigit() else None)
    return {**saved, "builtin": False}


@router.post("/{guild_id}/embeds/publish", summary="Publish an embed (or template) to a channel")
async def publish_embed_message(guild_id: int, request: Request, data: EmbedPublishIn, bot: "nylia" = Depends(get_bot)):
    from utils import embed_builder

    guild = _get_guild_or_404(bot, guild_id)
    channel = _get_text_channel_or_400(guild, data.channel_id)
    perms = channel.permissions_for(guild.me)
    if not perms.embed_links:
        raise HTTPException(status_code=403, detail="The bot lacks Embed Links permission in that channel.")
    template_id = data.template_id
    if data.embed is not None:
        raw_embed = _embed_payload(data.embed)
    elif template_id is not None:
        template = embed_builder.get_template(int(template_id), guild_id)
        if template is None:
            raise HTTPException(status_code=404, detail="Template not found in this server.")
        raw_embed = template["embed"]
    elif data.template_name:
        if data.template_name not in embed_builder.BUILTIN_TEMPLATES:
            raise HTTPException(status_code=404, detail="Built-in template not found.")
        raw_embed = embed_builder.BUILTIN_TEMPLATES[data.template_name]
        template_id = None
    else:
        raise HTTPException(status_code=422, detail="Provide either embed data or a template.")
    actor_id = _actor_id(request)
    actor = guild.get_member(int(actor_id)) if str(actor_id).isdigit() else None
    context = embed_builder.guild_context(guild, user=actor or bot.user, channel=channel)
    context["_custom"] = embed_builder.list_custom_variables(guild_id)
    try:
        embed = embed_builder.build_embed(raw_embed, context)
        normalized = embed_builder.validate_embed(raw_embed, context)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    try:
        message = await channel.send(embed=embed)
    except discord.Forbidden:
        raise HTTPException(status_code=403, detail="The bot lacks permission to post embeds in that channel.")
    except discord.HTTPException as exc:
        raise HTTPException(status_code=502, detail=f"Discord publish failed: {exc}")
    publication_id = embed_builder.record_publication(
        guild_id, channel.id, message.id, normalized,
        created_by=int(actor_id) if str(actor_id).isdigit() else None,
        template_id=int(template_id) if template_id else None,
    )
    return {"status": "success", "message_id": str(message.id), "channel_id": str(channel.id), "publication_id": publication_id}


def _resolve_embed_raw(guild_id: int, embed, template_id, template_name) -> tuple[dict, Optional[int]]:
    from utils import embed_builder

    if embed is not None:
        return _embed_payload(embed), None
    if template_id is not None:
        template = embed_builder.get_template(int(template_id), guild_id)
        if template is None:
            raise HTTPException(status_code=404, detail="Template not found in this server.")
        return template["embed"], int(template_id)
    if template_name:
        if template_name not in embed_builder.BUILTIN_TEMPLATES:
            raise HTTPException(status_code=404, detail="Built-in template not found.")
        return embed_builder.BUILTIN_TEMPLATES[template_name], None
    raise HTTPException(status_code=422, detail="Provide either embed data or a template.")


@router.post("/{guild_id}/embeds/schedules", response_model=EmbedScheduleOut, summary="Schedule an embed publication")
async def create_embed_schedule(guild_id: int, request: Request, data: EmbedScheduleIn, bot: "nylia" = Depends(get_bot)):
    import time as _time

    from utils import embed_builder

    guild = _get_guild_or_404(bot, guild_id)
    channel = _get_text_channel_or_400(guild, data.channel_id)
    perms = channel.permissions_for(guild.me)
    if not perms.send_messages or not perms.embed_links:
        raise HTTPException(status_code=403, detail="The bot lacks Send Messages/Embed Links permission in that channel.")
    if int(data.run_at) < int(_time.time()) - 60:
        raise HTTPException(status_code=422, detail="run_at must be in the future.")
    raw_embed, template_id = _resolve_embed_raw(guild_id, data.embed, data.template_id, data.template_name)
    try:
        # Validate now (variables preserved for send-time substitution).
        embed_builder.validate_embed(raw_embed, custom_names=set(embed_builder.list_custom_variables(guild_id)))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    actor_id = _actor_id(request)
    saved = embed_builder.save_schedule(
        guild_id, channel.id, int(data.run_at), raw_embed,
        created_by=int(actor_id) if str(actor_id).isdigit() else None,
        template_id=template_id,
    )
    return saved


@router.get("/{guild_id}/embeds/schedules", summary="List scheduled embed publications")
async def list_embed_schedules(guild_id: int, bot: "nylia" = Depends(get_bot)):
    from utils import embed_builder

    _get_guild_or_404(bot, guild_id)
    return {"guild_id": str(guild_id), "schedules": embed_builder.list_schedules(guild_id)}


@router.delete("/{guild_id}/embeds/schedules/{schedule_id}", summary="Cancel a pending scheduled embed")
async def cancel_embed_schedule(guild_id: int, schedule_id: int, bot: "nylia" = Depends(get_bot)):
    from utils import embed_builder

    _get_guild_or_404(bot, guild_id)
    if not embed_builder.cancel_schedule(schedule_id, guild_id):
        raise HTTPException(status_code=404, detail="Pending schedule not found in this server.")
    return {"status": "success", "schedule_id": schedule_id}


@router.get("/{guild_id}/embeds/publications", summary="List embed publication history")
async def list_embed_publications(guild_id: int, limit: int = 50, bot: "nylia" = Depends(get_bot)):
    from utils import embed_builder

    _get_guild_or_404(bot, guild_id)
    return {"guild_id": str(guild_id), "publications": embed_builder.list_publications(guild_id, limit)}


@router.patch("/{guild_id}/embeds/messages/{message_id}", summary="Edit a bot-owned embed message")
async def edit_embed_message(guild_id: int, message_id: int, data: EmbedMessageIn, bot: "nylia" = Depends(get_bot)):
    from utils import embed_builder

    guild = _get_guild_or_404(bot, guild_id)
    channel = _get_text_channel_or_400(guild, data.channel_id)
    try:
        message = await channel.fetch_message(int(message_id))
    except discord.NotFound:
        raise HTTPException(status_code=404, detail="Message not found.")
    except discord.HTTPException as exc:
        raise HTTPException(status_code=502, detail=f"Discord fetch failed: {exc}")
    if message.author.id != bot.user.id:
        raise HTTPException(status_code=403, detail="Only bot-owned messages can be edited.")
    context = embed_builder.guild_context(guild, user=bot.user, channel=channel)
    context["_custom"] = embed_builder.list_custom_variables(guild_id)
    try:
        embed = embed_builder.build_embed(_embed_payload(data.embed), context)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    try:
        await message.edit(embed=embed)
    except discord.HTTPException as exc:
        raise HTTPException(status_code=502, detail=f"Discord edit failed: {exc}")
    return {"status": "success", "message_id": str(message.id), "channel_id": str(channel.id)}


@router.delete("/{guild_id}/embeds/messages/{message_id}", summary="Delete a bot-owned embed message")
async def delete_embed_message(guild_id: int, message_id: int, request: Request, bot: "nylia" = Depends(get_bot)):
    guild = _get_guild_or_404(bot, guild_id)
    channel_id = (await request.json()).get("channel_id") if request.headers.get("content-type", "").startswith("application/json") else None
    if not channel_id:
        raise HTTPException(status_code=422, detail="channel_id is required.")
    channel = _get_text_channel_or_400(guild, str(channel_id))
    try:
        message = await channel.fetch_message(int(message_id))
    except discord.NotFound:
        raise HTTPException(status_code=404, detail="Message not found.")
    if message.author.id != bot.user.id:
        raise HTTPException(status_code=403, detail="Only bot-owned messages can be deleted here.")
    await message.delete()
    return {"status": "success", "message_id": str(message.id)}


@router.get("/{guild_id}/lavalink/diagnostics", response_model=LavalinkDiagnostics, summary="Lavalink node diagnostics")
async def get_lavalink_diagnostics(guild_id: int, bot: "nylia" = Depends(get_bot)):
    from utils import lavalink_diag

    _get_guild_or_404(bot, guild_id)
    result = await lavalink_diag.diagnose()
    result["stages"] = [LavalinkDiagStage(**s) for s in result["stages"]]
    return LavalinkDiagnostics(**result)
