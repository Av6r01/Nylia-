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
Application Emoji & PNG Icon Sync Utility for NYLIA Bot.

Reads local PNG icons from `bot/assets/icons/`, checks them against
the bot's Discord application emojis, uploads missing icons directly
from local disk, and patches `utils/emoji.py` in-place with the live IDs.

Controlled by EMOJI_SYNC in .env:
  EMOJI_SYNC="true"   → runs on startup
  EMOJI_SYNC="false"  → skipped
"""

from __future__ import annotations
import os
import re
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import base64
import asyncio
import aiohttp
from pathlib import Path
from colorama import Fore, Style, init

init(autoreset=True)

BOT_DIR = Path(__file__).resolve().parents[1]
EMOJI_PY_PATH = BOT_DIR / "utils" / "emoji.py"
ICONS_DIR = BOT_DIR / "assets" / "icons"


def _log(level: str, color: str, symbol: str, msg: str) -> None:
    print(f"{color}{symbol} {level}:{Style.RESET_ALL} {msg}")

def info(msg):    _log("IconSync", Fore.CYAN,    "◈", msg)
def success(msg): _log("IconSync", Fore.GREEN,   "✔", msg)
def warning(msg): _log("IconSync", Fore.YELLOW,  "↻", msg)
def error(msg):   _log("IconSync", Fore.RED,     "✖", msg)
def system(msg):  _log("IconSync", Fore.MAGENTA, "★", msg)


def _restart() -> None:
    """Replace the current process with a fresh copy of itself."""
    system("Restarting bot to load updated icon emoji IDs...")
    sys.stdout.flush()
    import subprocess
    subprocess.Popen([sys.executable] + sys.argv)
    os._exit(0)

def _get_local_icon_bytes(icon_name: str) -> tuple[bytes, str] | None:
    """Read local icon image bytes and determine mime type."""
    cleaned = icon_name.lower().strip()
    candidates = [
        f"{cleaned}.png",
        f"{cleaned}.jpg",
        f"{cleaned}.jpeg",
        f"{cleaned}.gif",
        cleaned
    ]
    for cand in candidates:
        p = ICONS_DIR / cand
        if p.is_file():
            try:
                data = p.read_bytes()
                mime = "image/gif" if p.suffix.lower() == ".gif" else "image/png"
                return data, mime
            except Exception:
                pass
    return None


async def run_sync(token: str) -> None:
    """
    Sync all local PNG icons from bot/assets/icons/ to the Discord application.
    Updates utils/emoji.py in-place so all 103 files using emoji constants get
    the real, live Discord emojis.
    """
    enabled = os.getenv("EMOJI_SYNC", "true").strip().lower()
    if enabled != "true":
        info(f"Disabled via EMOJI_SYNC={enabled!r} — skipping.")
        return

    if not token or token == "TOKEN_HERE":
        warning("No valid bot token provided — skipping IconSync.")
        return

    # Check local icons
    if not ICONS_DIR.exists():
        warning(f"Icons directory {ICONS_DIR} does not exist — skipping.")
        return

    local_pngs = [f for f in ICONS_DIR.iterdir() if f.is_file() and f.suffix.lower() in (".png", ".jpg", ".gif")]
    if not local_pngs:
        warning(f"No PNG files found in {ICONS_DIR} to sync.")
        return

    system(f"Starting Icon & Emoji Sync — Found {len(local_pngs)} local icon files in assets/icons/")

    headers = {
        "Authorization": f"Bot {token}",
        "Content-Type": "application/json",
    }

    async with aiohttp.ClientSession(headers=headers) as session:
        # Fetch bot application ID
        async with session.get("https://discord.com/api/v10/users/@me") as r:
            if r.status != 200:
                error(f"Failed to fetch bot info [HTTP {r.status}]")
                return
            app_id = (await r.json()).get("id")

        # Fetch existing application emojis
        async with session.get(f"https://discord.com/api/v10/applications/{app_id}/emojis") as r:
            if r.status != 200:
                error(f"Failed to fetch application emojis [HTTP {r.status}]")
                return
            data = await r.json()
            app_emojis: list = data.get("items", []) if isinstance(data, dict) else data

        info(f"Discord Application currently hosts {len(app_emojis)} emojis.")

        updated = False
        uploaded = 0
        existing_count = 0

        # Build lookup table of active Discord application emojis: (name_lower, is_animated) -> list of IDs
        app_by_name_anim: dict[tuple[str, bool], list[str]] = {}
        for e in app_emojis:
            e_name = e.get("name", "").lower()
            e_id = str(e.get("id", ""))
            e_anim = bool(e.get("animated", False))
            if e_name and e_id:
                app_by_name_anim.setdefault((e_name, e_anim), []).append(e_id)

        # Upload local PNG/GIF icons that are missing from the Discord Application
        for icon_file in local_pngs:
            icon_name = icon_file.stem.replace(" ", "_").replace("-", "_").lower()
            # Clean Discord emoji name (only alphanumeric and underscores, max 32 chars)
            clean_name = re.sub(r"[^a-zA-Z0-9_]", "", icon_name)[:32]
            if not clean_name:
                continue

            # Check if emoji name already exists on application
            existing = next((e for e in app_emojis if e.get("name", "").lower() == clean_name), None)
            if existing:
                existing_count += 1
                continue

            # Upload missing local PNG/GIF to application
            data_mime = _get_local_icon_bytes(icon_file.name)
            if not data_mime:
                continue
            img_data, mime = data_mime

            b64 = base64.b64encode(img_data).decode("utf-8")
            image_uri = f"data:{mime};base64,{b64}"

            async with session.post(
                f"https://discord.com/api/v10/applications/{app_id}/emojis",
                json={"name": clean_name, "image": image_uri},
            ) as r2:
                if r2.status in (200, 201):
                    new_emoji = await r2.json()
                    new_id = str(new_emoji["id"])
                    is_anim = bool(new_emoji.get("animated", False))
                    app_emojis.append(new_emoji)
                    app_by_name_anim.setdefault((clean_name, is_anim), []).append(new_id)
                    uploaded += 1
                    success(f"Uploaded icon '{clean_name}' [ID: {new_id}]")
                else:
                    resp_text = await r2.text()
                    error(f"Discord rejected icon '{clean_name}': {resp_text}")

            await asyncio.sleep(0.5)

        # Patch utils/emoji.py and any hardcoded <:name:id> in bot/**/*.py
        def _replace_invalid_emoji(match: re.Match, file_changed: list[bool]) -> str:
            anim_flag = match.group(1) or ""
            name = match.group(2)
            cur_id = match.group(3)
            is_anim = (anim_flag == "a")
            clean = re.sub(r"[^a-zA-Z0-9_]", "", name.lower())[:32]

            valid_ids = app_by_name_anim.get((clean, is_anim))
            target_anim = anim_flag
            if not valid_ids:
                valid_ids = app_by_name_anim.get((clean, not is_anim))
                if valid_ids:
                    target_anim = "" if is_anim else "a"

            if valid_ids:
                if cur_id in valid_ids and target_anim == anim_flag:
                    return match.group(0)
                target_id = valid_ids[0]
                file_changed[0] = True
                return f"<{target_anim}:{name}:{target_id}>"
            return match.group(0)

        patched_files = 0
        for py_file in BOT_DIR.rglob("*.py"):
            if any(part in ("__pycache__", ".venv", "venv") for part in py_file.parts):
                continue
            if py_file == Path(__file__).resolve():
                continue
            try:
                file_text = py_file.read_text(encoding="utf-8")
            except Exception:
                continue
            file_changed = [False]
            new_text = re.sub(
                r"<(a)?:([a-zA-Z0-9_]+):(\d+)>",
                lambda m: _replace_invalid_emoji(m, file_changed),
                file_text,
            )
            if file_changed[0]:
                py_file.write_text(new_text, encoding="utf-8")
                updated = True
                patched_files += 1

        if updated:
            success(f"Patched {patched_files} file(s) with active Application Emoji IDs!")

        system(f"Icon sync finished: {uploaded} uploaded | {existing_count} already active.")
        # Only restart if NEW icons were actually uploaded (not just ID refreshes)
        if uploaded > 0:
            _restart()
