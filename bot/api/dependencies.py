# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   NYLIA Dashboard API authentication and dependencies            ║
# ║                                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

import asyncio
import hashlib
import logging
import hmac
import math
import os
import re
import time
from typing import Any, Optional, TYPE_CHECKING

import aiohttp
from fastapi import HTTPException, Request, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from slowapi import Limiter
from slowapi.util import get_remote_address

from utils.config import OWNER_IDS

logger = logging.getLogger("discord_auth")

if TYPE_CHECKING:
    from core.nylia import nylia

# API traffic can come either from the trusted Next.js server (private API key)
# or from a signed-in dashboard user (their Discord OAuth access token).
limiter = Limiter(key_func=get_remote_address, default_limits=["300 per minute"])
_bot_instance: Optional["nylia"] = None
security = HTTPBearer(auto_error=False)

# Discord profile/guild permissions are cached briefly to avoid a Discord API
# request for every individual dashboard panel request. The TTL is kept short
# so revoked/refreshed Discord tokens stop granting access quickly.
_AUTH_CACHE_TTL = 120  # was 15s: every dashboard burst re-hit Discord twice per cache window
_AUTH_CACHE: dict[str, tuple[float, str, set[str]]] = {}
_AUTH_CACHE_LOCK = asyncio.Lock()
_AUTH_INFLIGHT: dict[str, asyncio.Task[tuple[str, set[str]]]] = {}
_DISCORD_RATE_LIMIT_RETRIES = 2
_DISCORD_RATE_LIMIT_MAX_WAIT = 3.0
_GUILD_PATH_RE = re.compile(r"^/api/v1/guilds/(\d+)(?:/|$)")

# Simple in-process sliding window to throttle mutation requests (non-GET)
# per client IP across the dashboard API. Centralized here because
# verify_api_key is a global application dependency.
_MUTATION_WINDOW_SECONDS = 60.0
_MUTATION_MAX_REQUESTS = 120
_MUTATION_BUCKETS: dict[tuple[str, str], list[float]] = {}
_MUTATION_BUCKET_LOCK = asyncio.Lock()


async def _enforce_mutation_limit(request: Request):
    method = request.method.upper()
    if method in ("GET", "HEAD", "OPTIONS"):
        return
    client_ip = get_remote_address(request)
    route_template = request.scope.get("route").path if request.scope.get("route") else request.url.path
    key = (client_ip, route_template)
    now = time.monotonic()
    async with _MUTATION_BUCKET_LOCK:
        bucket = _MUTATION_BUCKETS.get(key)
        if bucket is None:
            _MUTATION_BUCKETS[key] = [now]
            return
        bucket[:] = [t for t in bucket if now - t <= _MUTATION_WINDOW_SECONDS]
        if len(bucket) >= _MUTATION_MAX_REQUESTS:
            raise HTTPException(
                status_code=429,
                detail="Too many requests. Please slow down and try again shortly.",
            )
        bucket.append(now)
        # Keep the map bounded
        if len(_MUTATION_BUCKETS) > 10000:
            _MUTATION_BUCKETS.clear()


def owner_ids() -> set[str]:
    """Immutable Discord user IDs of the authorized bot owners.

    Source of truth: NYLIA_OWNER_IDS env (comma-separated) union OWNER_IDS
    from bot/.env. Identity is the Discord user ID only — never username.
    """
    ids = {str(value) for value in OWNER_IDS}
    raw = os.getenv("NYLIA_OWNER_IDS", "").strip()
    if raw:
        ids.update(value.strip() for value in raw.split(",") if value.strip().isdigit())
    return ids


def is_owner(user_id: Optional[str]) -> bool:
    return bool(user_id) and str(user_id) in owner_ids()


def _admin_ids() -> set[str]:
    # Bot owners always retain dashboard admin access. ADMIN_IDS can add
    # dashboard administrators without removing the configured owners.
    ids = owner_ids()
    raw = os.getenv("ADMIN_IDS", "").strip()
    if raw:
        ids.update(value.strip() for value in raw.split(",") if value.strip().isdigit())
    return ids


async def _get_discord_identity(access_token: str) -> tuple[str, set[str]]:
    """Validate a Discord OAuth token and return guilds the user can manage."""
    cache_key = hashlib.sha256(access_token.encode("utf-8")).hexdigest()
    async with _AUTH_CACHE_LOCK:
        now = time.monotonic()
        cached = _AUTH_CACHE.get(cache_key)
        if cached and cached[0] > now:
            return cached[1], set(cached[2])
        if cached:
            _AUTH_CACHE.pop(cache_key, None)

        # Store the verification task by token hash so simultaneous requests
        # share both a successful result and any temporary/authentication error.
        task = _AUTH_INFLIGHT.get(cache_key)
        if task is None:
            task = asyncio.create_task(
                _fetch_and_cache_discord_identity(access_token, cache_key),
                name="discord-oauth-identity",
            )
            task.add_done_callback(_observe_auth_task)
            _AUTH_INFLIGHT[cache_key] = task

    # A caller cancellation must not cancel authentication being shared by
    # other requests. Failed results are removed with the task, never cached.
    user_id, manageable_guilds = await asyncio.shield(task)
    return user_id, set(manageable_guilds)


def _observe_auth_task(task: asyncio.Task[Any]) -> None:
    """Retrieve an abandoned shared task's exception after caller cancellation."""
    if not task.cancelled():
        task.exception()


async def _fetch_and_cache_discord_identity(
    access_token: str,
    cache_key: str,
) -> tuple[str, set[str]]:
    """Perform one OAuth verification and cache only its successful result."""
    try:
        headers = {"Authorization": f"Bearer {access_token}"}
        timeout = aiohttp.ClientTimeout(total=12)
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                user_data = await _discord_oauth_get_json(
                    session,
                    "https://discord.com/api/v10/users/@me",
                    headers,
                    endpoint_name="user lookup",
                    failure_detail="Could not validate your Discord account.",
                )
                user_guilds = await _discord_oauth_get_json(
                    session,
                    "https://discord.com/api/v10/users/@me/guilds",
                    headers,
                    endpoint_name="guild lookup",
                    failure_detail="Could not verify your Discord server permissions.",
                    forbidden_detail="Dashboard needs the Discord 'guilds' OAuth scope. Sign in again.",
                )
        except HTTPException:
            raise
        except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
            raise HTTPException(status_code=503, detail="Discord authentication service is temporarily unavailable.") from exc

        user_id = str(user_data.get("id", ""))
        if not user_id:
            raise HTTPException(status_code=401, detail="Discord did not return a valid user identity.")

        manageable_guilds: set[str] = set()
        if isinstance(user_guilds, list):
            for guild in user_guilds:
                try:
                    permissions = int(guild.get("permissions", "0"))
                except (TypeError, ValueError):
                    permissions = 0
                if guild.get("owner") is True or permissions & (0x8 | 0x20):
                    guild_id = str(guild.get("id", ""))
                    if guild_id.isdigit():
                        manageable_guilds.add(guild_id)

        now = time.monotonic()
        async with _AUTH_CACHE_LOCK:
            # Keep the map bounded and cache only fully verified identities.
            if len(_AUTH_CACHE) > 2048:
                expired = [key for key, value in _AUTH_CACHE.items() if value[0] <= now]
                for key in expired:
                    _AUTH_CACHE.pop(key, None)
                if len(_AUTH_CACHE) > 2048:
                    _AUTH_CACHE.clear()
            _AUTH_CACHE[cache_key] = (now + _AUTH_CACHE_TTL, user_id, set(manageable_guilds))

        return user_id, manageable_guilds
    finally:
        async with _AUTH_CACHE_LOCK:
            if _AUTH_INFLIGHT.get(cache_key) is asyncio.current_task():
                _AUTH_INFLIGHT.pop(cache_key, None)


async def _discord_oauth_get_json(
    session: aiohttp.ClientSession,
    url: str,
    headers: dict[str, str],
    *,
    endpoint_name: str,
    failure_detail: str,
    forbidden_detail: Optional[str] = None,
) -> Any:
    """Fetch a Discord OAuth endpoint with bounded handling for HTTP 429."""
    for attempt in range(_DISCORD_RATE_LIMIT_RETRIES + 1):
        async with session.get(url, headers=headers) as response:
            if response.status == 429:
                retry_after = await _discord_retry_after(response)
                logger.warning(
                    "Discord OAuth %s was rate limited; retry_after=%s",
                    endpoint_name,
                    retry_after,
                )
                if attempt >= _DISCORD_RATE_LIMIT_RETRIES or retry_after > _DISCORD_RATE_LIMIT_MAX_WAIT:
                    raise HTTPException(
                        status_code=503,
                        detail="Discord authentication is temporarily rate limited. Please retry shortly.",
                        headers={"Retry-After": str(max(1, math.ceil(retry_after)))},
                    )
                await asyncio.sleep(retry_after)
                continue

            if response.status == 401:
                raise HTTPException(status_code=401, detail="Discord login expired. Sign in again.")
            if response.status == 403 and forbidden_detail is not None:
                raise HTTPException(status_code=403, detail=forbidden_detail)
            if response.status != 200:
                raise HTTPException(status_code=502, detail=failure_detail)
            return await response.json()


async def _discord_retry_after(response: aiohttp.ClientResponse) -> float:
    """Read Discord's rate-limit delay from its header and/or JSON payload."""
    retry_values = []
    header_value = response.headers.get("Retry-After")
    if header_value:
        try:
            value = float(header_value)
            if math.isfinite(value) and value >= 0:
                retry_values.append(value)
        except (TypeError, ValueError):
            pass

    try:
        payload = await response.json(content_type=None)
    except (aiohttp.ClientError, asyncio.TimeoutError, TypeError, ValueError):
        payload = None
    if isinstance(payload, dict):
        try:
            value = float(payload.get("retry_after"))
            if math.isfinite(value) and value >= 0:
                retry_values.append(value)
        except (TypeError, ValueError):
            pass

    return max(retry_values, default=1.0)


async def verify_api_key(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Security(security),
):
    """Accept the private server key or enforce Discord OAuth guild permissions."""
    # Public endpoints: unauthenticated health probes for containers and
    # uptime monitoring must never require a Bearer token.
    if request.url.path in ("/", "/health"):
        return None

    # Public read-only catalog endpoints for the marketing site's Command
    # Explorer: aggregate counts and command metadata only (no guild data,
    # no tokens). Guild, admin, and all mutation routes stay authenticated.
    if request.method.upper() == "GET" and request.url.path.rstrip("/") in (
        "/api/v1/bot/commands",
        "/api/v1/bot/status",
        "/api/v1/bot/info",
    ):
        return None

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="A valid Bearer token is required.")

    # Throttle state-changing requests before doing any work.
    await _enforce_mutation_limit(request)

    supplied_token = credentials.credentials
    api_key = os.getenv("DASHBOARD_API_KEY", "").strip()
    placeholder_keys = {
        "REPLACE_WITH_A_LONG_RANDOM_SECRET",
        "change_this_to_a_strong_secret",
        "YOUR_DASHBOARD_API_KEY",
        "changeme",
        "secret",
        "password",
        "test",
        "1234567890",
        "abcdefghijklmnopqrstuvwxyz123456",
        "012345678901234567890123456789012",
    }
    trusted_key_is_configured = len(api_key) >= 32 and api_key not in placeholder_keys and api_key.lower() not in {k.lower() for k in placeholder_keys}
    if trusted_key_is_configured and hmac.compare_digest(supplied_token, api_key):
        request.state.auth_type = "server"
        request.state.auth_user_id = None
        request.state.allowed_guild_ids = None
        return "server"

    user_id, manageable_guild_ids = await _get_discord_identity(supplied_token)
    request.state.auth_type = "discord"
    request.state.auth_user_id = user_id
    request.state.allowed_guild_ids = manageable_guild_ids

    path = request.url.path
    if path.startswith("/api/v1/admin/"):
        # The dashboard sidebar reads the global notification for every signed-in
        # user. Stats and mutations remain restricted to configured administrators.
        public_admin_config_read = request.method == "GET" and path.rstrip("/") == "/api/v1/admin/config"
        if not public_admin_config_read and user_id not in _admin_ids():
            raise HTTPException(status_code=403, detail="Administrator access is required.")

    guild_match = _GUILD_PATH_RE.match(path)
    if guild_match and not is_owner(user_id):
        guild_id = guild_match.group(1)
        if guild_id not in manageable_guild_ids:
            raise HTTPException(status_code=403, detail="You need Manage Server or Administrator permission in this Discord server.")

    return user_id


def set_bot(bot_instance: "nylia"):
    """Store the Discord bot instance for FastAPI route dependencies."""
    global _bot_instance
    _bot_instance = bot_instance


def get_bot() -> "nylia":
    """Return the active Discord bot instance."""
    if _bot_instance is None:
        raise HTTPException(status_code=503, detail="Discord bot instance is not initialized yet.")
    return _bot_instance
