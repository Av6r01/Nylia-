# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█░░░█░█░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
# ║   ░▀▀▀░▀▀▀░▀▀░░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
# ║                                                                  ║
# ║            © 2026 NYLIA Devs — All Rights Reserved              ║
# ║                                                                  ║
# ║   discord  ──  https://discord.gg/TWtY6JDnVr                          ║
# ║   youtube  ──  https://youtube.com/@NYLIADevs                   ║
# ║   github   ──  https://github.com/RayExo                        ║
# ║                                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

"""
Global Main Server Logging System for NYLIA Bot.

Allows the bot owner to register exactly ONE designated main server
that receives all logs (A to Z) from every server where the bot is present.
Non-main servers only log their own local events.
"""

from __future__ import annotations
import os
import json
import logging
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
import discord
from utils.config import BRAND_NAME

logger = logging.getLogger("nylia.main_logger")

CONFIG_DIR = Path(__file__).resolve().parents[1] / "jsondb"
CONFIG_FILE = CONFIG_DIR / "main_server_logs.json"

CONFIG_DIR.mkdir(parents=True, exist_ok=True)

# The 7 canonical log channels
CANONICAL_LOG_CHANNELS = [
    ("member-logs", "Member joins, leaves, kicks, bans, profile and nickname updates"),
    ("message-logs", "Message edits, message deletes, and bulk purge events"),
    ("voice-logs", "Voice channel joins, leaves, moves, deafen/mute, and VC Guard alerts"),
    ("channel-logs", "Channel creation, deletion, and permission updates"),
    ("role-logs", "Role creation, deletion, and member role assignment updates"),
    ("server-logs", "Server settings updates, emoji/sticker changes, and invites"),
    ("mod-logs", "Moderation actions (bans, unbans, kicks, timeouts, warns)"),
]

# Mapping of internal category to canonical channel name
CATEGORY_TO_CHANNEL = {
    "join_leave_events": "member-logs",
    "member_moderation": "mod-logs",
    "message_events": "message-logs",
    "reaction_events": "message-logs",
    "voice_events": "voice-logs",
    "channel_events": "channel-logs",
    "role_events": "role-logs",
    "system_events": "server-logs",
    "emoji_events": "server-logs",
}


def get_main_server_config() -> Optional[Dict[str, Any]]:
    """Load current main server log configuration."""
    if not CONFIG_FILE.exists():
        return None
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if data and data.get("guild_id"):
                return data
    except Exception as e:
        logger.error(f"Error loading main_server_logs.json: {e}")
    return None


def set_main_server_config(guild_id: int, category_id: int, channels: Dict[str, int]) -> None:
    """Save main server log configuration."""
    data = {
        "guild_id": guild_id,
        "category_id": category_id,
        "channels": channels,
    }
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def remove_main_server_config() -> bool:
    """Remove main server log configuration."""
    if CONFIG_FILE.exists():
        try:
            CONFIG_FILE.unlink()
            return True
        except Exception as e:
            logger.error(f"Error deleting main_server_logs.json: {e}")
    return False


async def setup_log_channels_in_guild(
    guild: discord.Guild,
    category_title: Optional[str] = None
) -> Tuple[discord.CategoryChannel, Dict[str, discord.TextChannel]]:
    """
    Creates the locked category and the 7 canonical log channels in a guild.
    Returns (category, {channel_name: text_channel}).
    """
    cat_name = category_title or f"{BRAND_NAME} Logs"
    
    # Check if category already exists
    category = discord.utils.get(guild.categories, name=cat_name)
    if not category:
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            guild.me: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                embed_links=True,
                attach_files=True,
                manage_channels=True,
            ),
        }
        category = await guild.create_category(name=cat_name, overwrites=overwrites)

    created_channels: Dict[str, discord.TextChannel] = {}

    desired_overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        guild.me: discord.PermissionOverwrite(
            view_channel=True,
            send_messages=True,
            embed_links=True,
            attach_files=True,
        ),
    }

    for ch_name, topic in CANONICAL_LOG_CHANNELS:
        # Reuse by name anywhere in the guild (not only inside the
        # category) so a moved/renamed-category channel is repaired
        # instead of duplicated on every "create/repair" run.
        ch = discord.utils.get(guild.text_channels, name=ch_name)
        if not ch:
            ch = await category.create_text_channel(
                name=ch_name,
                topic=topic,
                overwrites=desired_overwrites,
            )
        else:
            # Repair: move into the log category and restore bot access
            # overwrites if permissions were changed since creation.
            try:
                if ch.category_id != category.id:
                    await ch.edit(category=category)
            except Exception as e:
                logger.warning(f"Could not move log channel {ch_name} into category: {e}")
            try:
                perms = ch.permissions_for(guild.me)
                if not (perms.view_channel and perms.send_messages and perms.embed_links):
                    overwrites = dict(ch.overwrites)
                    overwrites[guild.me] = desired_overwrites[guild.me]
                    overwrites[guild.default_role] = desired_overwrites[guild.default_role]
                    await ch.edit(overwrites=overwrites)
            except Exception as e:
                logger.warning(f"Could not repair overwrites on log channel {ch_name}: {e}")
        created_channels[ch_name] = ch

    return category, created_channels


async def forward_to_main_server(
    bot: discord.Client,
    source_guild: discord.Guild,
    category: str,
    embed: discord.Embed
) -> None:
    """
    Forwards any bot event to the designated main server's corresponding log channel.
    Only active if a main server has been configured by the bot owner.
    """
    cfg = get_main_server_config()
    if not cfg:
        return

    main_guild_id = cfg.get("guild_id")
    if not main_guild_id:
        return

    main_guild = bot.get_guild(main_guild_id)
    if not main_guild:
        return

    channel_name = CATEGORY_TO_CHANNEL.get(category, "server-logs")
    target_channel_id = cfg.get("channels", {}).get(channel_name)
    if not target_channel_id:
        return

    target_channel = main_guild.get_channel(target_channel_id)
    if not target_channel:
        return

    try:
        # Build a forwarded embed with source server watermark
        fwd_embed = embed.copy() if hasattr(embed, "copy") else embed
        
        # Add server tag if not already present
        footer_text = f"🌐 Server: {source_guild.name} ({source_guild.id})"
        if hasattr(fwd_embed, "footer") and fwd_embed.footer and fwd_embed.footer.text:
            fwd_embed.set_footer(
                text=f"{fwd_embed.footer.text} • {footer_text}",
                icon_url=source_guild.icon.url if source_guild.icon else bot.user.display_avatar.url
            )
        else:
            fwd_embed.set_footer(
                text=footer_text,
                icon_url=source_guild.icon.url if source_guild.icon else bot.user.display_avatar.url
            )

        if hasattr(target_channel, "send"):
            await target_channel.send(embed=fwd_embed)
    except Exception as e:
        logger.warning(f"Failed to forward log to main server: {e}")

