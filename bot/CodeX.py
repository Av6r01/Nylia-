# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀█░█░█░█▀▄░█▀█░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█▀█░▀▄▀░█▀▄░█░█░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
# ║   ░▀░▀░░▀░░▀░▀░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
# ║                                                                  ║
# ║            © 2026 NYLIA Devs — All Rights Reserved              ║
# ║                                                                  ║
# ║   discord  ──  https://discord.gg/TWtY6JDnVr                         ║
# ║   youtube  ──  https://youtube.com/@NyliaDevs                   ║
# ║   github   ──  https://github.com/NyliaDevs                     ║
# ║                                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import os
from pathlib import Path

# Pterodactyl normally starts processes from /home/container, while this bot's
# databases, config.yml, assets and JSON files live beside NYLIA.py.  Anchor all
# relative file access to this project directory before importing any modules.
BOT_DIR = Path(__file__).resolve().parent
os.chdir(BOT_DIR)
(BOT_DIR / "db").mkdir(parents=True, exist_ok=True)

from dotenv import load_dotenv
load_dotenv(BOT_DIR / ".env", override=False)

import asyncio
import logging
import math
import statistics
import random
import time
from typing import Optional

import aiohttp
import discord
from discord import Spotify
from discord.ext import commands

from core import Context
from core.nylia import nylia
from utils.config import BRAND_NAME, CMD_WEBHOOK_URL, OWNER_IDS
from utils.emoji import SUCCESS, ERROR
from utils.sync_emojis import run_sync


os.environ["JISHAKU_NO_DM_TRACEBACK"] = "False"
os.environ["JISHAKU_HIDE"] = "True"
os.environ["JISHAKU_NO_UNDERSCORE"] = "True"
os.environ["JISHAKU_FORCE_PAGINATOR"] = "True"

TOKEN = os.getenv("TOKEN", "").strip()


def _diagnostic_setting(name: str, default: float, minimum: float, maximum: float) -> float:
    try:
        value = float(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        value = default
    return min(max(value, minimum), maximum)


async def _run_latency_diagnostics(bot) -> None:
    """Collect one bounded window of Gateway RTT and event-loop lag samples."""
    await bot.wait_until_ready()

    window_seconds = _diagnostic_setting("LATENCY_DIAGNOSTICS_WINDOW_SECONDS", 60.0, 5.0, 600.0)
    interval_seconds = _diagnostic_setting("LATENCY_DIAGNOSTICS_INTERVAL_SECONDS", 1.0, 0.1, 5.0)
    loop = asyncio.get_running_loop()
    end_at = loop.time() + window_seconds
    next_sample = loop.time()
    gateway_samples = []
    loop_lag_samples = []

    while next_sample < end_at:
        await asyncio.sleep(max(0.0, next_sample - loop.time()))
        observed_at = loop.time()
        loop_lag_samples.append(max(0.0, (observed_at - next_sample) * 1000))

        gateway_rtt_ms = bot.latency * 1000
        if math.isfinite(gateway_rtt_ms) and gateway_rtt_ms >= 0:
            gateway_samples.append(gateway_rtt_ms)

        next_sample += interval_seconds

    def describe(samples):
        ordered = sorted(samples)
        if not ordered:
            return "no samples"
        p95_index = max(0, math.ceil(0.95 * len(ordered)) - 1)
        return (
            f"min={ordered[0]:.2f} avg={statistics.fmean(ordered):.2f} "
            f"median={statistics.median(ordered):.2f} p95={ordered[p95_index]:.2f} "
            f"max={ordered[-1]:.2f} ms n={len(ordered)}"
        )

    logging.getLogger("latency_diagnostics").warning(
        "Latency diagnostic window %.1fs: Discord Gateway heartbeat RTT (%s); "
        "event-loop scheduling lag (%s)",
        window_seconds,
        describe(gateway_samples),
        describe(loop_lag_samples),
    )

# --- Configuration ---
def _get_id_env(key: str, default: int) -> int:
    val = os.getenv(key, str(default)).strip()
    return int(val) if val.isdigit() else default

SERVER_COUNT_CHANNEL_ID = _get_id_env("SERVER_COUNT_CHANNEL_ID", 1419729255977189467)
USER_COUNT_CHANNEL_ID = _get_id_env("USER_COUNT_CHANNEL_ID", 1419729283861184632)
LOG_CHANNEL_ID = _get_id_env("LOG_CHANNEL_ID", 1396794297386532978)


client = nylia()
tree = client.tree

# --- Background Task for Stats ---
async def update_stats():
    """A background task to update server and user stats in channel names."""
    await client.wait_until_ready()
    while not client.is_closed():
        try:
            servers = len(client.guilds)
            users = sum(guild.member_count for guild in client.guilds if guild.member_count is not None)
            
            server_channel = client.get_channel(SERVER_COUNT_CHANNEL_ID)
            user_channel = client.get_channel(USER_COUNT_CHANNEL_ID)
            
            if server_channel:
                await server_channel.edit(name=f"Servers: {servers}")
            
            if user_channel:
                await user_channel.edit(name=f"Users: {users}")
                
        except Exception as e:
            print(f"Error updating stats: {e}")
        
        await asyncio.sleep(600) # Update every 10 minutes

# --- Event Handlers ---
_ready_background_tasks_started = False

@client.event
async def on_ready():
    global _ready_background_tasks_started
    await client.wait_until_ready()
    
    print("""
        \033[1;36m
███╗   ██╗██╗   ██╗██╗     ██╗ █████╗ 
████╗  ██║╚██╗ ██╔╝██║     ██║██╔══██╗
██╔██╗ ██║ ╚████╔╝ ██║     ██║███████║
██║╚██╗██║  ╚██╔╝  ██║     ██║██╔══██║
██║ ╚████║   ██║   ███████╗██║██║  ██║
╚═╝  ╚═══╝   ╚═╝   ╚══════╝╚═╝╚═╝  ╚═╝
        \033[0m
       """)
    print("Loaded & Online!")
    print(f"Logged in as: {client.user}")
    print(f"Connected to: {len(client.guilds)} guilds")
    print(f"Connected to: {len(client.users)} users")

    # on_ready fires again after Discord reconnects. Start one copy of each
    # background job only once, otherwise reconnects create duplicate loops
    # and repeatedly sync the global slash-command tree.
    if not _ready_background_tasks_started:
        _ready_background_tasks_started = True
        try:
            await run_sync(TOKEN)
        except Exception as exc:
            print(f"Emoji sync failed without stopping the bot: {type(exc).__name__}: {exc}")

        async def sync_commands():
            # Reliable slash registration:
            # 1. Inventory the local CommandTree (top-level + subcommands, duplicates).
            # 2. Fetch remote global/guild commands (GET) and diff against local.
            # 3. Guild-sync each guild the bot is in (separate rate-limit buckets,
            #    visible immediately) only when remote differs.
            # 4. Global sync only when the payload hash changed AND the stored
            #    cooldown (from a previous 429 / daily-limit 30034) has expired.
            # discord.py's internal 429 retry loop must never be relied on as
            # success: we verify every sync by fetching commands back.
            try:
                import hashlib
                import json
                import time
                from datetime import datetime, timezone

                all_commands = list(client.commands)
                tree_cmds = list(client.tree.get_commands())
                walked = list(client.tree.walk_commands())
                top_names = [c.name for c in tree_cmds]
                dupes = sorted({n for n in top_names if top_names.count(n) > 1})
                print(
                    f"Slash inventory: {len(tree_cmds)} top-level app commands, "
                    f"{len(walked)} total incl. subcommands, {len(all_commands)} prefix commands, "
                    f"duplicate top-level names: {dupes or 'none'}"
                )
                if len(tree_cmds) > 100:
                    print(
                        f"WARNING: {len(tree_cmds)} top-level app commands exceeds Discord's "
                        "100 global/guild limit — sync will be rejected until trimmed."
                    )

                payload = sorted(
                    (c.name, json.dumps(c.to_dict(client.tree), sort_keys=True))
                    for c in tree_cmds
                )
                bot_id = client.user.id if client.user else 0
                current_hash = hashlib.sha256(
                    f"{bot_id}:{json.dumps(payload)}".encode("utf-8")
                ).hexdigest()
                hash_file = BOT_DIR / "db" / "slash_sync_hash.txt"
                state_file = BOT_DIR / "db" / "slash_sync_state.json"
                prev_hash = hash_file.read_text(encoding="utf-8").strip() if hash_file.exists() else ""
                state = {}
                if state_file.exists():
                    try:
                        state = json.loads(state_file.read_text(encoding="utf-8"))
                    except Exception:
                        state = {}
                force_sync = os.getenv("FORCE_SLASH_SYNC", "false").strip().lower() == "true"

                def _names(cmds):
                    return sorted(c.name for c in cmds)

                def _save_state():
                    state_file.parent.mkdir(parents=True, exist_ok=True)
                    state_file.write_text(json.dumps(state), encoding="utf-8")

                # --- Fetch remote global commands (GET only, no create quota) ---
                try:
                    remote_global = await client.tree.fetch_commands()
                    print(
                        f"Remote global app commands: {len(remote_global)} "
                        f"(missing locally→remote: {sorted(set(top_names) - set(_names(remote_global)))[:20]}, "
                        f"extra remote: {sorted(set(_names(remote_global)) - set(top_names))[:20]})"
                    )
                except discord.HTTPException as e:
                    print(f"Fetch remote global commands failed: HTTP {e.status} code={e.code} retry_after={e.retry_after} ({e})")

                # --- Guild sync (immediate visibility, separate buckets) ---
                # GUILD_CREATE chunking can lag on_ready; give guilds a moment
                # to appear so every guild the bot is in gets synced once.
                await asyncio.sleep(8)
                for guild in list(client.guilds):
                    try:
                        remote_guild = await client.tree.fetch_commands(guild=guild)
                        if _names(remote_guild) == sorted(top_names) and not force_sync:
                            print(f"Guild {guild.id} ({guild.name}): already in sync ({len(remote_guild)} commands), skipped")
                            continue
                        client.tree.copy_global_to(guild=guild)
                        synced_guild = await client.tree.sync(guild=guild)
                        verified = await client.tree.fetch_commands(guild=guild)
                        print(
                            f"Guild sync {guild.id} ({guild.name}): synced {len(synced_guild)}, "
                            f"verified remote={len(verified)} commands"
                        )
                    except discord.HTTPException as e:
                        print(f"Guild sync {guild.id} failed: HTTP {e.status} code={e.code} retry_after={e.retry_after} ({e})")
                    except Exception as e:
                        print(f"Guild sync {guild.id} failed: {type(e).__name__}: {e}")

                # --- Global sync (hash + cooldown gated) ---
                if current_hash == prev_hash and not force_sync:
                    print(
                        f"Slash commands unchanged ({len(tree_cmds)} cached, {len(all_commands)} Client Commands) — skipped global sync to avoid 429 rate limits."
                    )
                    return
                now = time.time()
                next_attempt = float(state.get("next_global_attempt", 0) or 0)
                if now < next_attempt and not force_sync:
                    when = datetime.fromtimestamp(next_attempt, tz=timezone.utc).isoformat()
                    print(f"Global sync deferred until {when} (previous 429/30034 cooldown, state={state.get('last_error')})")
                    return
                try:
                    synced = await client.tree.sync()
                    verified_global = await client.tree.fetch_commands()
                    hash_file.parent.mkdir(parents=True, exist_ok=True)
                    hash_file.write_text(current_hash, encoding="utf-8")
                    state = {"next_global_attempt": 0, "last_error": None}
                    _save_state()
                    print(
                        f"Global slash sync complete: {len(synced)} synced, verified remote={len(verified_global)}, "
                        f"{len(all_commands)} prefix commands"
                    )
                except discord.HTTPException as e:
                    if getattr(e, "code", None) == 30034:
                        # Daily application-command create limit: retry after UTC midnight.
                        midnight = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
                        from datetime import timedelta
                        retry_after = (midnight + timedelta(days=1) - datetime.now(timezone.utc)).total_seconds() + 60
                    else:
                        retry_after = float(getattr(e, "retry_after", 0) or 3600)
                    state = {
                        "next_global_attempt": now + retry_after,
                        "last_error": f"HTTP {e.status} code={getattr(e, 'code', None)} retry_after={retry_after:.0f}s",
                    }
                    _save_state()
                    when = datetime.fromtimestamp(now + retry_after, tz=timezone.utc).isoformat()
                    print(f"Error syncing global command tree: HTTP {e.status} code={getattr(e, 'code', None)} ({e}); next attempt not before {when}")
            except Exception as e:
                print(f"Error syncing command tree: {type(e).__name__}: {e}")

        asyncio.get_running_loop().create_task(sync_commands())
        asyncio.get_running_loop().create_task(update_stats())


@client.event
async def on_guild_join(guild: discord.Guild):
    # Log when the bot joins a server
    log_channel = client.get_channel(LOG_CHANNEL_ID)
    if log_channel:
        await log_channel.send(f"{BRAND_NAME} has been added to the server: **{guild.name}** (ID: `{guild.id}`)")

@client.event
async def on_command_completion(context: commands.Context) -> None:
    if context.command is None or context.author.id in OWNER_IDS:
        return

    full_command_name = context.command.qualified_name
    split = full_command_name.split("\n")
    executed_command = str(split[0])
    webhook_url = (CMD_WEBHOOK_URL or "").strip()
    # Prevent slow hanging requests if URL is missing id/token
    if not webhook_url.startswith("https://discord.com/api/webhooks/") or len(webhook_url.rstrip("/").split("/")) < 6:
        return

    async with aiohttp.ClientSession() as session:
        try:
            webhook = discord.Webhook.from_url(webhook_url, session=session)
        except (ValueError, discord.DiscordException) as exc:
            print(f"Command log webhook URL is invalid: {exc}")
            return

        embed_color = 0xFF0000
        embed = discord.Embed(color=embed_color)
        avatar_url = context.author.display_avatar.url

        embed.set_author(name=f"Cmd Executed: {executed_command}", icon_url=avatar_url)
        embed.set_thumbnail(url=avatar_url)

        if context.guild is not None:
            embed.add_field(name="User", value=f"{context.author.mention} (`{context.author.id}`)", inline=False)
            embed.add_field(name="Server", value=f"{context.guild.name} (`{context.guild.id}`)", inline=False)
            embed.add_field(name="Channel", value=f"{context.channel.mention} (`{context.channel.id}`)", inline=False)
        else:
            embed.add_field(name="User (DM)", value=f"{context.author.mention} (`{context.author.id}`)", inline=False)
        
        embed.timestamp = discord.utils.utcnow()
        footer_icon = client.user.display_avatar.url if client.user else avatar_url
        embed.set_footer(text=f"{BRAND_NAME} Development™ ❤️", icon_url=footer_icon)
        
        try:
            await webhook.send(embed=embed)
        except Exception as e:
            print(f'Command log webhook failed: {e}')


# --- Utility / Webhook commands live in cogs/commands/core.py (Utility & Webhooks cogs) ---

# ---API Server for Dashboard Backend ---
import uvicorn
from api.server import create_app
from api.dependencies import set_bot

fastapi_app = create_app()
fastapi_app.state.bot = client
set_bot(client)

API_ENABLED = os.getenv("API_ENABLED", "true").strip().lower() == "true"
try:
    API_PORT = int(os.getenv("API_PORT", "8000"))
except ValueError as exc:
    raise SystemExit("API_PORT must be a valid TCP port number (1-65535).") from exc
if not 1 <= API_PORT <= 65535:
    raise SystemExit("API_PORT must be between 1 and 65535.")

class BotUvicornServer(uvicorn.Server):
    """Run Uvicorn without taking over the bot process's signal handlers."""

    def install_signal_handlers(self):
        # Compatibility with Uvicorn versions that call this directly.
        pass

    def capture_signals(self):
        # Newer Uvicorn versions capture signals around Server.serve().
        from contextlib import nullcontext
        return nullcontext()

# --- Main Bot Execution ---
async def main():
    api_server = None
    api_task = None
    diagnostics_task = None
    try:
        if API_ENABLED:
            print(f"\033[32m◈ API Server: Starting on port {API_PORT}\033[0m")
            api_config = uvicorn.Config(
                fastapi_app,
                host="0.0.0.0",
                port=API_PORT,
                log_level="warning",
            )
            api_server = BotUvicornServer(api_config)
            api_task = asyncio.create_task(api_server.serve(), name="fastapi-uvicorn")

            # Do not start the tunnel or Discord bot until Uvicorn has bound
            # its listener and completed the FastAPI lifespan startup.
            while not api_server.started and not api_task.done():
                await asyncio.sleep(0.05)
            if api_task.done():
                await api_task
            if not api_server.started:
                raise RuntimeError("Uvicorn API server stopped before startup completed.")
        else:
            print(f"\033[33m◈ API Server: Disabled via API_ENABLED=false\033[0m")

        # Preserve the existing API-then-tunnel startup order and behavior.
        if API_ENABLED:
            from utils.tunnel import start_tunnel
            await asyncio.to_thread(start_tunnel)
        else:
            print("◈ Tunnel: skipped because API_ENABLED=false")

        async with client:
            os.system("cls" if os.name == "nt" else "clear")
            await client.load_extension("jishaku")

            if os.getenv("LATENCY_DIAGNOSTICS", "false").strip().lower() == "true":
                diagnostics_task = asyncio.create_task(
                    _run_latency_diagnostics(client),
                    name="latency-diagnostics",
                )

            max_retries = 5
            for attempt in range(max_retries):
                try:
                    await client.start(TOKEN)
                    break
                except discord.HTTPException as e:
                    if e.status == 429: # Rate limited
                        wait_time = min((2 ** attempt) + random.random(), 60)
                        print(f"Rate limited. Retrying in {wait_time:.2f} seconds...")
                        await asyncio.sleep(wait_time)
                    else:
                        raise
            else:
                raise Exception("Bot failed to start after multiple retries due to rate limiting.")
    finally:
        if diagnostics_task is not None:
            if not diagnostics_task.done():
                diagnostics_task.cancel()
            try:
                await diagnostics_task
            except asyncio.CancelledError:
                pass
            except Exception:
                logging.getLogger("latency_diagnostics").exception(
                    "Latency diagnostics failed"
                )
        if api_server is not None:
            api_server.should_exit = True
            if api_task is not None:
                await api_task

if __name__ == "__main__":
    if not TOKEN or TOKEN.upper() in {
        "TOKEN_HERE",
        "YOUR_DISCORD_BOT_TOKEN",
        "PASTE_YOUR_DISCORD_BOT_TOKEN_HERE",
    } or TOKEN.upper().startswith("PASTE_"):
        raise SystemExit(
            "TOKEN is missing. Set TOKEN in /home/container/bot/.env "
            "or in the Pterodactyl environment variables."
        )
    # Auxiliary services are started from main() on the bot's event loop.
    asyncio.run(main())
