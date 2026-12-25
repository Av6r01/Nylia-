# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀█░█░█░█▀▄░█▀█░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█▀█░▀▄▀░█▀▄░█░█░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
# ║   ░▀░▀░░▀░░▀░▀░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
# ║                                                                  ║
# ║            © 2026 NYLIA Devs — All Rights Reserved              ║
# ║                                                                  ║
# ║   discord  ──  https://discord.gg/nylia                         ║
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
            try:
                import hashlib
                import json

                all_commands = list(client.commands)
                tree_cmds = client.tree.get_commands()
                payload = sorted(
                    (c.name, json.dumps(c.to_dict(client.tree), sort_keys=True))
                    for c in tree_cmds
                )
                bot_id = client.user.id if client.user else 0
                current_hash = hashlib.sha256(
                    f"{bot_id}:{json.dumps(payload)}".encode("utf-8")
                ).hexdigest()
                hash_file = BOT_DIR / "db" / "slash_sync_hash.txt"
                prev_hash = hash_file.read_text(encoding="utf-8").strip() if hash_file.exists() else ""

                force_sync = os.getenv("FORCE_SLASH_SYNC", "false").strip().lower() == "true"
                if current_hash == prev_hash and not force_sync:
                    print(
                        f"Slash commands unchanged ({len(tree_cmds)} cached, {len(all_commands)} Client Commands) — skipped sync to avoid 429 rate limits."
                    )
                    return

                synced = await client.tree.sync()
                hash_file.parent.mkdir(parents=True, exist_ok=True)
                hash_file.write_text(current_hash, encoding="utf-8")
                print(f"Synced Total {len(all_commands)} Client Commands and {len(synced)} Slash Commands")
            except Exception as e:
                print(f"Error syncing command tree: {e}")

        client.loop.create_task(sync_commands())
        client.loop.create_task(update_stats())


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


# --- Utility Commands ---
@client.command(name='spotify')
async def spotify(ctx: Context, user: Optional[discord.Member] = None):
    """Shows what a user is listening to on Spotify."""
    target = user or ctx.author
    spotify_activity = next((activity for activity in target.activities if isinstance(activity, Spotify)), None)

    if not spotify_activity:
        return await ctx.send(f"{target.name} is not listening to Spotify.")

    embed = discord.Embed(
        title=f"{target.name}'s Spotify",
        description=f"**Listening to:** {spotify_activity.title}",
        color=0x1DB954  # Spotify Green
    )
    embed.set_thumbnail(url=spotify_activity.album_cover_url)
    embed.add_field(name="Artist", value=spotify_activity.artist)
    embed.add_field(name="Album", value=spotify_activity.album)
    if spotify_activity.created_at is not None:
        embed.set_footer(text=f"Song started at {spotify_activity.created_at.strftime('%H:%M')}")
    await ctx.send(embed=embed)


@client.command(name='syncslash', aliases=['sync'])
@commands.is_owner()
async def syncslash(ctx: Context, mode: str = "global"):
    """Force sync slash commands globally, to this guild, or check status (owner only)."""
    mode = mode.strip().lower()
    tree_cmds = client.tree.get_commands()
    if mode == "status":
        return await ctx.send(f"Loaded **{len(tree_cmds)}** slash commands (Discord limit: `100` global).")
    try:
        if mode == "guild" and ctx.guild is not None:
            client.tree.copy_global_to(guild=ctx.guild)
            synced = await client.tree.sync(guild=ctx.guild)
            await ctx.send(f"{SUCCESS} Synced **{len(synced)}** slash commands instantly to **{ctx.guild.name}**.")
        else:
            import hashlib
            import json
            synced = await client.tree.sync()
            payload = sorted(
                (c.name, json.dumps(c.to_dict(client.tree), sort_keys=True))
                for c in tree_cmds
            )
            bot_id = client.user.id if client.user else 0
            current_hash = hashlib.sha256(
                f"{bot_id}:{json.dumps(payload)}".encode("utf-8")
            ).hexdigest()
            hash_file = BOT_DIR / "db" / "slash_sync_hash.txt"
            hash_file.parent.mkdir(parents=True, exist_ok=True)
            hash_file.write_text(current_hash, encoding="utf-8")
            await ctx.send(f"{SUCCESS} Globally synced **{len(synced)}** slash commands.")
    except discord.HTTPException as e:
        if e.status == 429:
            await ctx.send(f"{ERROR} Discord rate-limited slash sync (429). Wait a few minutes or try `{ctx.clean_prefix}syncslash guild`.")
        else:
            await ctx.send(f"{ERROR} Slash sync failed: `{e}`")


@client.command(name='makeinvite', aliases=['createinvite', 'makeinv'])
@commands.is_owner()
async def make_invite(ctx: Context, guild_id: Optional[int] = None):
    """Creates an invite for a specified server (owner only)."""
    if guild_id is None:
        return await ctx.send("Please provide a Guild ID.")
        
    guild = client.get_guild(guild_id)
    if not guild:
        return await ctx.send("Invalid Guild ID. I am not in that server.")

    if guild.system_channel and guild.system_channel.permissions_for(guild.me).create_instant_invite:
        try:
            invite = await guild.system_channel.create_invite(max_age=0, max_uses=0, unique=True, reason="Owner requested invite.")
            return await ctx.send(f"Invite for **{guild.name}**:\n{invite.url}")
        except Exception:
            pass

    for channel in guild.text_channels:
        if channel.permissions_for(guild.me).create_instant_invite:
            try:
                invite = await channel.create_invite(max_age=0, max_uses=0, unique=True, reason="Owner requested invite.")
                return await ctx.send(f"Invite for **{guild.name}** (from #{channel.name}):\n{invite.url}")
            except Exception:
                continue
                
    await ctx.send(f"I don't have 'Create Instant Invite' permission in any channel in **{guild.name}**.")


# --- Webhook Management Commands ---
@client.command(name='create_hook', aliases=['makehook'])
@commands.has_permissions(administrator=True)
async def create_hook(ctx: Context, *, name: Optional[str] = None):
    """Creates a webhook in the current channel."""
    if name is None:
        return await ctx.send("Please provide a name for the webhook.")

    try:
        webhook = await ctx.channel.create_webhook(name=name, reason=f"Created by {ctx.author}")
    except discord.Forbidden:
        return await ctx.send("I don't have permission to create webhooks here.")
    except discord.HTTPException as e:
        return await ctx.send(f"{ERROR} Failed to create webhook: `{e}`")

    embed = discord.Embed(
        title=f"{SUCCESS} Webhook Created",
        description=f"A webhook named **{webhook.name}** was created.",
        color=0xFF0000
    )
    try:
        await ctx.author.send(
            f"Webhook URL for **{webhook.name}** in **{ctx.channel.name}**:\n||{webhook.url}||",
            embed=embed,
        )
        await ctx.send("Webhook created. I've sent the URL to your DMs.")
    except (discord.Forbidden, discord.HTTPException):
        await ctx.send(f"Webhook created: **{webhook.name}**\n||{webhook.url}||\n(I could not DM you the URL.)")


@client.command(name='delete_hook', aliases=['delhook'])
@commands.has_permissions(administrator=True)
async def delete_hook(ctx: Context, webhook_url: Optional[str] = None):
    """Deletes a webhook using its URL."""
    if webhook_url is None:
        return await ctx.send("Please provide the webhook URL to delete.")

    try:
        async with aiohttp.ClientSession() as session:
            webhook = discord.Webhook.from_url(webhook_url, session=session)
            await webhook.delete(reason=f"Deleted by {ctx.author}")
        await ctx.send(f"{SUCCESS} Webhook deleted successfully.")
    except (discord.NotFound, ValueError):
        await ctx.send(f"{ERROR} Webhook not found or URL is invalid.")


@client.command(name='list_hooks', aliases=['hooks'])
@commands.has_permissions(administrator=True)
async def list_hooks(ctx: Context):
    """Lists all webhooks in the current channel."""
    try:
        webhooks = await ctx.channel.webhooks()
        if not webhooks:
            return await ctx.send("No webhooks found in this channel.")

        embed = discord.Embed(title=f"Webhooks in #{ctx.channel.name}", color=0xFF0000)
        description = "\n".join([f"**Name:** {wh.name} | **ID:** `{wh.id}`" for wh in webhooks])
        embed.description = description
        await ctx.send(embed=embed)
    except discord.Forbidden:
        await ctx.send("I don't have permission to view webhooks in this channel.")


# --- Game Command ---
@client.command()
async def reaction(ctx: Context):
    """See how fast you can react to the correct emoji."""
    emojis = ["🍪", "🎉", "🧋", "🍒", "🍑", "💸", "🌙", "💕"]
    correct_emoji = random.choice(emojis)
    random.shuffle(emojis)
    
    embed = discord.Embed(
        title="Reaction Test",
        description="I will show an emoji in a few seconds. Get ready to click it!",
        color=0xFF0000
    )
    message = await ctx.send(embed=embed)
    
    for emoji in emojis:
        await message.add_reaction(emoji)
        
    await asyncio.sleep(random.uniform(2.0, 7.0))
    
    embed.description = f"**GET THE {correct_emoji} EMOJI!**"
    await message.edit(embed=embed)
    start_time = time.time()

    def check(reaction, user):
        return (
            reaction.message.id == message.id
            and str(reaction.emoji) == correct_emoji
            and user == ctx.author
        )

    try:
        reaction, user = await client.wait_for("reaction_add", timeout=15.0, check=check)
        end_time = time.time()
        reaction_time = end_time - start_time
        
        embed.description = f"{user.mention} got the {correct_emoji} in **{reaction_time:.2f} seconds**!"
        await message.edit(embed=embed)
    except asyncio.TimeoutError:
        embed.description = "Timeout! You were too slow."
        await message.edit(embed=embed)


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
