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
PNG Icon & Asset Manager for NYLIA Bot.
Handles local PNG icon assets stored in `bot/assets/icons/`,
mapping them to bot emojis and embeds, and uploading them as Discord
application emojis when enabled.
"""

from __future__ import annotations
import os
import io
import base64
import logging
from pathlib import Path
from typing import Optional, Dict, List
import discord

logger = logging.getLogger("nylia.icons")

BOT_DIR = Path(__file__).resolve().parents[1]
ICONS_DIR = BOT_DIR / "assets" / "icons"

# Ensure the icon assets directory always exists
ICONS_DIR.mkdir(parents=True, exist_ok=True)

# Standard icon-to-filename mapping aliases
ICON_FILENAMES = {
    "tick": ["tick.png", "check.png", "success.png", "ztick.png"],
    "cross": ["cross.png", "error.png", "delete.png", "zcross.png", "deny.png"],
    "warn": ["warning.png", "warn.png", "zwarning.png", "alert.png"],
    "info": ["info.png", "zinfo.png"],
    "loading": ["loading.png", "loadingred.png", "spinner.png"],
    "crown": ["crown.png", "blackcrown.png", "king.png"],
    "mod": ["mod.png", "headmod.png", "manager.png", "shield.png"],
    "voice": ["voice.png", "vc.png", "channel.png"],
    "lock": ["lock.png", "locked.png"],
    "unlock": ["unlock.png", "unlocked.png"],
    "music": ["music.png", "zmusic.png"],
    "play": ["play.png", "zplay.png"],
    "pause": ["pause.png", "zpause.png"],
    "skip": ["skip.png", "forward.png"],
    "stop": ["stop.png", "musicstop.png"],
    "mute": ["mute.png", "zmute.png"],
    "unmute": ["unmute.png", "zunmute.png"],
    "bot": ["bot.png", "zbot.png"],
    "user": ["user.png", "member.png", "human.png"],
    "sparkle": ["sparkle.png", "star.png"],
    "boost": ["boost.png", "nitro.png"],
    "ping": ["ping.png", "wifi.png"],
    "time": ["time.png", "clock.png", "timer.png"],
}


def get_icon_path(name: str) -> Optional[Path]:
    """
    Find local PNG icon by name or alias inside bot/assets/icons/.
    Returns Path if exists, else None.
    """
    normalized = name.lower().strip()
    
    # Direct match: e.g. "tick.png" or "tick"
    direct = ICONS_DIR / f"{normalized}.png"
    if direct.exists():
        return direct
    
    if (ICONS_DIR / normalized).is_file():
        return ICONS_DIR / normalized

    # Check aliases
    for key, candidates in ICON_FILENAMES.items():
        if normalized == key or normalized in key or key in normalized:
            for cand in candidates:
                p = ICONS_DIR / cand
                if p.exists():
                    return p

    return None


def get_icon_file(name: str, filename: Optional[str] = None) -> Optional[discord.File]:
    """
    Get a discord.File object for an icon in bot/assets/icons/ to attach in embeds.
    """
    p = get_icon_path(name)
    if p and p.is_file():
        fname = filename or p.name
        return discord.File(fp=str(p), filename=fname)
    return None


def list_available_icons() -> List[str]:
    """List all PNG icon files currently available in bot/assets/icons/."""
    if not ICONS_DIR.exists():
        return []
    return [f.name for f in ICONS_DIR.iterdir() if f.is_file() and f.suffix.lower() == ".png"]


def get_missing_icons() -> List[str]:
    """
    Returns the list of core icon categories that are still missing from bot/assets/icons/.
    """
    missing = []
    for category in ICON_FILENAMES:
        if get_icon_path(category) is None:
            missing.append(category)
    return missing

