"""Shared media resolution for Social Interaction commands (fun.py, socialrp.py).

Resolution order for an action GIF:
1. otakugifs.xyz API (no auth, verified working 2026-12-29)
2. nekos.best API v2 (secondary)
3. Verified FALLBACK_GIFS below (direct otakugifs CDN files, HTTP 200 checked)
4. Local fallback file bot/assets/interactions/<action>.gif (if shipped)

Results are cached per action for 10 minutes (bounded, 64 entries) so bursts
of the same command do not hammer external providers. All requests are async
with a 5s timeout; failures return None and callers fall back gracefully.
"""
from __future__ import annotations

import logging
import random
import time
from pathlib import Path
from typing import Optional

import aiohttp

logger = logging.getLogger("nylia.interaction_media")

_CACHE: dict[str, tuple[float, str]] = {}
_CACHE_TTL = 600
_CACHE_MAX = 64

_LOCAL_DIR = Path(__file__).resolve().parents[1] / "assets" / "interactions"

# Verified 2026-12-29: direct CDN GET returns 200 image/gif. The previous
# list (cdn.weeb.sh 403, fabricated tenor slugs 404, nekos.best files 403
# hotlink-blocked) was largely dead, which broke embeds silently.
FALLBACK_GIFS: dict[str, list[str]] = {
    "hug": ["https://cdn.otakugifs.xyz/gifs/hug/04524ef0040ff2ad.gif", "https://cdn.otakugifs.xyz/gifs/hug/b726e6b16c163d04.gif"],
    "kiss": ["https://cdn.otakugifs.xyz/gifs/kiss/e8620e4b5d4907df.gif", "https://cdn.otakugifs.xyz/gifs/kiss/736a111d8ed929b2.gif"],
    "pat": ["https://cdn.otakugifs.xyz/gifs/pat/13ec930fd42770f6.gif", "https://cdn.otakugifs.xyz/gifs/pat/ea4737750a0447bb.gif"],
    "slap": ["https://cdn.otakugifs.xyz/gifs/slap/8b4aad19774ed00c.gif", "https://cdn.otakugifs.xyz/gifs/slap/56d8426acc62f8fb.gif"],
    "tickle": ["https://cdn.otakugifs.xyz/gifs/tickle/fd7c62aa65f67fc4.gif", "https://cdn.otakugifs.xyz/gifs/tickle/74a3162b93b5addb.gif"],
    "cuddle": ["https://cdn.otakugifs.xyz/gifs/cuddle/66541b358beb59cf.gif", "https://cdn.otakugifs.xyz/gifs/cuddle/800cae6d098dc732.gif"],
    "poke": ["https://cdn.otakugifs.xyz/gifs/poke/dd9a1a19ba6e13de.gif", "https://cdn.otakugifs.xyz/gifs/poke/0fac7376e78ccfe4.gif"],
    "punch": ["https://cdn.otakugifs.xyz/gifs/punch/6Nl4IdAcfX.gif", "https://cdn.otakugifs.xyz/gifs/punch/UAru8Vy4rnU5.gif"],
    "bite": ["https://cdn.otakugifs.xyz/gifs/bite/fde14f48cf99baf0.gif", "https://cdn.otakugifs.xyz/gifs/bite/ba4dffc1a8ba6e4d.gif"],
    "lick": ["https://cdn.otakugifs.xyz/gifs/lick/545b920d46a96b2b.gif", "https://cdn.otakugifs.xyz/gifs/lick/e54181dbdb539fb6.gif"],
    "cry": ["https://cdn.otakugifs.xyz/gifs/cry/3c88374dc26774a3.gif"],
    "dance": ["https://cdn.otakugifs.xyz/gifs/dance/44b2214203a0bc3b.gif", "https://cdn.otakugifs.xyz/gifs/dance/594d5fa6302b0e10.gif"],
    "laugh": ["https://cdn.otakugifs.xyz/gifs/laugh/901f76a2f830492f.gif", "https://cdn.otakugifs.xyz/gifs/laugh/y7aOXjlPRL.gif"],
    "wave": ["https://cdn.otakugifs.xyz/gifs/wave/110af4a9b5c9107f.gif", "https://cdn.otakugifs.xyz/gifs/wave/e2c97f5a33dcfe83.gif"],
    "handhold": ["https://cdn.otakugifs.xyz/gifs/handhold/d4570e85e7711a1f.gif", "https://cdn.otakugifs.xyz/gifs/handhold/66cc07bd7b1b7aff.gif"],
    "nom": ["https://cdn.otakugifs.xyz/gifs/nom/7dd9691a0855d7b5.gif", "https://cdn.otakugifs.xyz/gifs/nom/08b555e737a80c24.gif"],
    # Fictional actions: providers have no kill/stab/bully reactions
    # (otakugifs returns HTTP 400), so playful punch/slap GIFs are the
    # closest supported cartoon media; local files backstop fully offline.
    "kill": ["https://cdn.otakugifs.xyz/gifs/punch/6Nl4IdAcfX.gif", "https://cdn.otakugifs.xyz/gifs/punch/UAru8Vy4rnU5.gif"],
    "stab": ["https://cdn.otakugifs.xyz/gifs/slap/8b4aad19774ed00c.gif", "https://cdn.otakugifs.xyz/gifs/slap/56d8426acc62f8fb.gif"],
    "bully": ["https://cdn.otakugifs.xyz/gifs/slap/bec6d0d98bd68398.gif", "https://cdn.otakugifs.xyz/gifs/slap/bb9bdfcbd5c606f7.gif"],
    "boop": ["https://cdn.otakugifs.xyz/gifs/poke/dd9a1a19ba6e13de.gif", "https://cdn.otakugifs.xyz/gifs/poke/0fac7376e78ccfe4.gif"],
    "highfive": ["https://cdn.otakugifs.xyz/gifs/wave/110af4a9b5c9107f.gif", "https://cdn.otakugifs.xyz/gifs/wave/e2c97f5a33dcfe83.gif"],
    "spank": ["https://cdn.otakugifs.xyz/gifs/slap/8b4aad19774ed00c.gif", "https://cdn.otakugifs.xyz/gifs/slap/56d8426acc62f8fb.gif"],
    "greet": ["https://cdn.otakugifs.xyz/gifs/wave/110af4a9b5c9107f.gif", "https://cdn.otakugifs.xyz/gifs/wave/e2c97f5a33dcfe83.gif"],
}


def _valid_gif_url(url) -> bool:
    return isinstance(url, str) and url.startswith("https://") and ".gif" in url


def fallback_url(action: str) -> Optional[str]:
    urls = FALLBACK_GIFS.get(action)
    return random.choice(urls) if urls else None


def local_fallback_path(action: str) -> Optional[Path]:
    path = _LOCAL_DIR / f"{action}.gif"
    return path if path.is_file() and path.stat().st_size > 0 else None


async def fetch_action_gif(action: str) -> Optional[str]:
    """Resolve a GIF URL for `action` (provider → cache → verified fallback)."""
    now = time.time()
    hit = _CACHE.get(action)
    if hit and now - hit[0] < _CACHE_TTL:
        return hit[1]

    found: Optional[str] = None
    timeout = aiohttp.ClientTimeout(total=5)

    # 1) otakugifs API (reaction names it does not support return HTTP 400)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(f"https://api.otakugifs.xyz/gif?reaction={action}") as resp:
                if resp.status == 200:
                    data = await resp.json()
                    candidate = data.get("url") or data.get("reaction")
                    if _valid_gif_url(candidate):
                        found = candidate
    except Exception as exc:
        logger.debug("otakugifs fetch failed for %s: %s", action, exc)

    # 2) nekos.best API v2
    if not found:
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(f"https://nekos.best/api/v2/{action}") as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        results = data.get("results") or []
                        if results and _valid_gif_url(results[0].get("url")):
                            found = results[0]["url"]
        except Exception as exc:
            logger.debug("nekos.best fetch failed for %s: %s", action, exc)

    # 3) Verified static fallback list
    if not found:
        found = fallback_url(action)

    if found:
        if len(_CACHE) >= _CACHE_MAX:
            _CACHE.pop(next(iter(_CACHE)))
        _CACHE[action] = (now, found)
    return found
