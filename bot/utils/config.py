# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█░░░█░█░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
# ║   ░▀▀▀░▀▀▀░▀▀░░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
# ║                                                                  ║
# ║            © 2026 NYLIA Devs — All Rights Reserved              ║
# ║                                                                  ║
# ║   discord  ──  https://discord.gg/TWtY6JDnVr                         ║
# ║   youtube  ──  https://youtube.com/@NyliaDevs                   ║
# ║   github   ──  https://github.com/NyliaDevs                     ║
# ║                                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

import os
from pathlib import Path
from dotenv import load_dotenv

BOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BOT_DIR / ".env", override=False)

TOKEN      = os.environ.get("TOKEN")
BRAND_NAME = os.environ.get("brand_name", "Nylia")
NAME       = BRAND_NAME
BotName    = BRAND_NAME

server         = os.environ.get("SUPPORT_SERVER", "https://discord.gg/TWtY6JDnVr").strip() or "https://discord.gg/TWtY6JDnVr"
if "discord.gg/" in server:
    server = "https://discord.gg/TWtY6JDnVr"
SUPPORT_SERVER = server
serverLink     = server
ch             = server

BOT_INVITE_URL = os.environ.get("BOT_INVITE_URL", "").strip()

def get_invite_url(bot_id: int | str) -> str:
    """Return custom BOT_INVITE_URL from .env if set, otherwise build it dynamically from bot_id."""
    if BOT_INVITE_URL:
        return BOT_INVITE_URL
    return f"https://discord.com/oauth2/authorize?client_id={bot_id}&permissions=8&integration_type=0&scope=bot+applications.commands"

CMD_WEBHOOK_URL = os.getenv("CMD_WEBHOOK_URL")

# ── Owner / Staff IDs ─────────────────────────────────────────────────────────
# Edit OWNER_IDS in .env — comma-separated, no spaces needed.
# Example:  OWNER_IDS = 123456789012345678,234567890123456789

def _parse_ids(env_key: str, defaults: list[int] | None = None) -> list[int]:
    raw = os.getenv(env_key, "").strip()
    if not raw:
        return list(defaults or [])
    # Invalid placeholders resolve to no owners rather than silently falling
    # back to a hard-coded third-party account.
    return [int(part.strip()) for part in raw.split(",") if part.strip().isdigit()]

OWNER_IDS:     list[int] = _parse_ids("OWNER_IDS", [])
OWNER_IDS_STR: list[str] = [str(i) for i in OWNER_IDS]

# Aliases kept for backwards compatibility with files that import these names
BOT_OWNER_IDS     = OWNER_IDS
BOT_OWNER_IDS_STR = OWNER_IDS_STR
STAFF_IDS         = OWNER_IDS
STAFF_IDS_STR     = OWNER_IDS_STR

def get_owners_display(client=None) -> str:
    # No hard-coded fallback: if OWNER_IDS is not configured, there are no
    # owners to display. This prevents third-party accounts from silently
    # gaining owner/staff privileges on deployments without .env setup.
    ids = OWNER_IDS
    if not ids:
        return "No owners configured. Set `OWNER_IDS` in `.env`."
    lines = []
    for idx, oid in enumerate(ids, start=1):
        name = f"Developer {idx}"
        if client:
            user = client.get_user(oid)
            if user:
                name = user.name
        lines.append(f"[{idx:02d}]. [{name}](https://discord.com/users/{oid})")
    return "\n".join(lines)