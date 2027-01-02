# ╔══════════════════════════════════════════════════════════════════╗
# ║   Shared embed model: validation, safe variables, templates,    ║
# ║   persistent templates/publications (SQLite, same rr.db file).  ║
# ╚══════════════════════════════════════════════════════════════════╝
"""Nylia embed builder core.

Pure validation/variable logic lives here without importing discord so it can
be unit-tested and reused by the API, the reaction-role panels, and cogs.
Storage helpers use plain sqlite3 against ``bot/db/rr.db`` (the existing
reaction-role database), matching the sync style of the reactionroles cog.
"""

from __future__ import annotations

import json
import re
import sqlite3
import time
from pathlib import Path
from typing import Any, Optional

BOT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = str(BOT_DIR / "db" / "rr.db")

# Discord embed limits.
TITLE_MAX = 256
DESCRIPTION_MAX = 4096
FIELD_NAME_MAX = 256
FIELD_VALUE_MAX = 1024
FIELDS_MAX = 25
FOOTER_MAX = 2048
AUTHOR_MAX = 256
TOTAL_MAX = 6000

# ── Variable system ──────────────────────────────────────────────────────────
# Full placeholder catalog (dotted names). Resolution is case-insensitive,
# supports filters ({user.name|upper}) and {#if}/{#else} conditionals.
# Missing-but-recognized values fall back to "Unknown" at publish time;
# saving a template still rejects truly unknown names (typo protection).
# Legacy flat aliases ({user}=mention, {channel}=mention, {member_count},
# {guild_owner}, {username}, {user_id}, {guild}, {channel_name}) are kept
# for backward compatibility with previously saved templates.
_VARIABLE_GROUPS: dict[str, list[tuple[str, str]]] = {
    "User": [
        ("user", "User mention (alias)"), ("user.name", "Username"), ("user.username", "Discord username"),
        ("user.global_name", "Display name"), ("user.id", "Discord user ID"), ("user.mention", "User mention"),
        ("user.tag", "Legacy username#discriminator"), ("user.avatar", "Avatar URL"),
        ("user.default_avatar", "Default avatar URL"), ("user.banner", "Profile banner URL"),
        ("user.bot", "Is a bot"), ("user.created_at", "Account creation date"),
        ("user.created_timestamp", "Account creation unix timestamp"), ("user.discriminator", "Legacy discriminator"),
        ("user.display_avatar", "Display avatar URL"), ("user.accent_color", "Profile accent color"),
        ("user.public_flags", "Public flags"), ("username", "Display name (alias)"), ("user_id", "User ID (alias)"),
    ],
    "Server": [
        ("server", "Server name"), ("server.name", "Server name"), ("server.id", "Server ID"),
        ("server.icon", "Server icon URL"), ("server.banner", "Server banner"), ("server.splash", "Server splash"),
        ("server.description", "Server description"), ("server.member_count", "Total members"),
        ("server.human_count", "Human members"), ("server.bot_count", "Bot members"),
        ("server.owner", "Owner name"), ("server.owner_id", "Owner ID"), ("server.owner_mention", "Owner mention"),
        ("server.created_at", "Creation date"), ("server.created_timestamp", "Creation unix timestamp"),
        ("server.boost_count", "Total boosts"), ("server.boost_level", "Boost level"),
        ("server.vanity_url", "Vanity URL"), ("server.verification_level", "Verification level"),
        ("server.premium_progress_bar", "Boost progress bar"), ("server.max_members", "Maximum members"),
        ("server.max_presences", "Maximum presences"), ("server.features", "Server features"),
        ("server.rules_channel", "Rules channel mention"), ("server.system_channel", "System channel mention"),
        ("server.afk_channel", "AFK channel mention"), ("server.afk_timeout", "AFK timeout"),
        ("server.preferred_locale", "Server language"), ("guild", "Server name (alias)"),
        ("guild_owner", "Owner mention (alias)"), ("member_count", "Member count (alias)"),
    ],
    "Channel": [
        ("channel", "Channel mention (alias)"), ("channel.name", "Channel name"), ("channel.id", "Channel ID"),
        ("channel.mention", "Channel mention"), ("channel.topic", "Channel topic"),
        ("channel.category", "Category name"), ("channel.category_id", "Category ID"),
        ("channel.position", "Channel position"), ("channel.type", "Channel type"),
        ("channel.created_at", "Creation date"), ("channel.nsfw", "NSFW status"),
        ("channel.parent", "Parent category"), ("channel.url", "Channel URL"), ("channel_name", "Channel name (alias)"),
    ],
    "Role": [
        ("role", "Role name"), ("role.name", "Role name"), ("role.id", "Role ID"), ("role.mention", "Role mention"),
        ("role.color", "Role color (#hex)"), ("role.position", "Role position"), ("role.members", "Member count with role"),
        ("role.hoist", "Displayed separately"), ("role.managed", "Integration-managed"), ("role.mentionable", "Mentionable"),
        ("role.created_at", "Creation date"), ("role.icon", "Role icon URL"), ("role.unicode_emoji", "Role emoji"),
    ],
    "Message": [
        ("message", "Message content"), ("message.content", "Full message content"), ("message.id", "Message ID"),
        ("message.author", "Author mention"), ("message.author.id", "Author ID"), ("message.author.mention", "Author mention"),
        ("message.channel", "Channel"), ("message.channel.id", "Channel ID"), ("message.guild.id", "Server ID"),
        ("message.created_at", "Message timestamp"), ("message.edited_at", "Last edit timestamp"),
        ("message.jump_url", "Message jump URL"), ("message.attachments", "Attachment URLs"),
        ("message.embeds", "Embed count"), ("message.reference", "Referenced message"), ("message.reply", "Reply content"),
        ("message.pinned", "Pinned status"),
    ],
    "Moderation": [
        ("moderator", "Moderator name"), ("moderator.id", "Moderator ID"), ("moderator.mention", "Moderator mention"),
        ("target", "Target user"), ("target.id", "Target ID"), ("target.mention", "Target mention"),
        ("reason", "Action reason"), ("duration", "Duration"), ("action", "Moderation action"),
        ("action.type", "Action type"), ("case", "Case number"), ("case.id", "Case ID"), ("case.reason", "Case reason"),
        ("case.created_at", "Case timestamp"), ("punishment", "Punishment name"), ("expires_at", "Expiration date"),
        ("remaining_time", "Remaining duration"), ("previous_warns", "Previous warnings"), ("total_warns", "Total warnings"),
        ("evidence", "Evidence URL"), ("automod.rule", "Triggered AutoMod rule"), ("automod.trigger", "Trigger reason"),
        ("automod.keyword", "Triggered keyword"),
    ],
    "Member": [
        ("member", "Member mention"), ("member.mention", "Member mention"), ("member.id", "Member ID"),
        ("member.joined_at", "Join date"), ("member.joined_timestamp", "Join unix timestamp"),
        ("member.join_position", "Join sequence"), ("member.account_age", "Account age"),
        ("member.roles", "Member roles"), ("member.role_count", "Role count"), ("member.nickname", "Server nickname"),
        ("member.display_name", "Display name"), ("member.guild_avatar", "Server avatar URL"),
        ("member.pending", "Membership screening pending"),
    ],
    "Invite": [
        ("invite.code", "Invite code"), ("invite.url", "Invite URL"), ("invite.inviter", "Inviter"),
        ("invite.inviter.id", "Inviter ID"), ("invite.inviter.mention", "Inviter mention"), ("invite.uses", "Invite uses"),
        ("invite.max_uses", "Maximum uses"), ("invite.max_age", "Invite expiry"), ("invite.channel", "Invite channel"),
        ("invite.created_at", "Invite creation"), ("invite.temporary", "Temporary invite"), ("invite.vanity", "Vanity invite"),
        ("inviter.total_invites", "Total tracked invites"), ("inviter.fake_invites", "Fake invites"),
        ("inviter.left_invites", "Left-member invites"), ("inviter.bonus_invites", "Bonus invites"),
        ("inviter.regular_invites", "Regular invites"), ("inviter.successful_invites", "Successful invites"),
    ],
    "Boost": [
        ("boost.user", "Booster"), ("boost.user.mention", "Booster mention"), ("boost.user.id", "Booster ID"),
        ("boost.user.premium_since", "Boost start date"), ("boost.count", "Boost count (server total)"),
        ("boost.level", "Boost level"), ("boost.total", "Total boosts"), ("boost.previous_level", "Previous level"),
        ("boost.new_level", "New level"), ("boost.duration", "Boost duration"),
    ],
    "Voice": [
        ("voice.channel", "Voice channel"), ("voice.channel.name", "Channel name"), ("voice.channel.id", "Channel ID"),
        ("voice.member_count", "Members in VC"), ("voice.user", "Voice user"), ("voice.user.mention", "User mention"),
        ("voice.old_channel", "Previous channel"), ("voice.new_channel", "New channel"), ("voice.mute", "Mute status"),
        ("voice.deaf", "Deaf status"), ("voice.self_mute", "Self mute"), ("voice.self_deaf", "Self deaf"),
        ("voice.streaming", "Streaming status"), ("voice.video", "Video status"),
    ],
    "Date & Time": [
        ("date", "Current date"), ("time", "Current time"), ("datetime", "Date and time"),
        ("timestamp", "Discord timestamp (unix)"), ("unix", "Unix timestamp"), ("year", "Year"), ("month", "Month"),
        ("day", "Day"), ("hour", "Hour"), ("minute", "Minute"), ("second", "Second"), ("weekday", "Weekday"),
        ("timezone", "Timezone"), ("relative_time", "Relative Discord timestamp"),
    ],
    "Bot": [
        ("bot", "Bot name"), ("bot.name", "Bot username"), ("bot.id", "Bot ID"), ("bot.mention", "Bot mention"),
        ("bot.avatar", "Bot avatar URL"), ("bot.owner", "Bot owner"), ("bot.owner.id", "Bot owner ID"),
        ("bot.guild_count", "Server count"), ("bot.user_count", "Cached user count"), ("bot.latency", "Gateway latency (ms)"),
        ("bot.ping", "Ping (ms)"), ("bot.uptime", "Uptime"), ("bot.version", "Bot version"), ("bot.prefix", "Current prefix"),
        ("bot.shard_id", "Shard ID"), ("bot.shard_count", "Shard count"), ("bot.memory", "Memory usage"), ("bot.cpu", "CPU usage"),
    ],
    "Ticket": [
        ("ticket.id", "Ticket ID"), ("ticket.name", "Ticket name"), ("ticket.number", "Ticket number"),
        ("ticket.owner", "Ticket creator"), ("ticket.owner.id", "Creator ID"), ("ticket.owner.mention", "Creator mention"),
        ("ticket.channel", "Ticket channel"), ("ticket.category", "Ticket category"), ("ticket.status", "Ticket status"),
        ("ticket.reason", "Ticket reason"), ("ticket.created_at", "Created date"), ("ticket.closed_at", "Closed date"),
        ("ticket.closed_by", "Closed by"), ("ticket.claimed_by", "Claimed staff"), ("ticket.claimed", "Claim status"),
        ("ticket.transcript", "Transcript URL"), ("ticket.duration", "Ticket duration"), ("ticket.rating", "Ticket rating"),
    ],
    "Leveling": [
        ("level", "Current level"), ("xp", "Current XP"), ("total_xp", "Total XP"), ("required_xp", "Required XP"),
        ("remaining_xp", "Remaining XP"), ("rank", "Server rank"), ("leaderboard.rank", "Leaderboard position"),
        ("old_level", "Previous level"), ("new_level", "New level"), ("old_xp", "Previous XP"), ("new_xp", "Updated XP"),
        ("level.user", "Level-up user"), ("level.user.mention", "User mention"),
    ],
    "Economy": [
        ("balance", "Wallet balance"), ("wallet", "Wallet balance"), ("bank", "Bank balance"),
        ("total_balance", "Total balance"), ("currency", "Currency name"), ("currency_symbol", "Currency symbol"),
        ("amount", "Transaction amount"), ("earned", "Earned amount"), ("spent", "Spent amount"), ("daily", "Daily reward"),
        ("weekly", "Weekly reward"), ("work", "Work reward"), ("transaction.id", "Transaction ID"),
        ("transaction.type", "Transaction type"), ("transaction.status", "Transaction status"),
        ("leaderboard.balance_rank", "Economy rank"),
    ],
    "Giveaway": [
        ("giveaway.id", "Giveaway ID"), ("giveaway.prize", "Prize"), ("giveaway.host", "Host"),
        ("giveaway.winners", "Winner count"), ("giveaway.entries", "Total entries"), ("giveaway.ends_at", "End time"),
        ("giveaway.duration", "Giveaway duration"), ("giveaway.channel", "Giveaway channel"),
        ("giveaway.url", "Giveaway message URL"), ("giveaway.winner", "Winner"), ("giveaway.winner.mention", "Winner mention"),
        ("giveaway.requirement", "Entry requirement"),
    ],
    "Reaction": [
        ("reaction.emoji", "Reaction emoji"), ("reaction.emoji.name", "Emoji name"), ("reaction.emoji.id", "Emoji ID"),
        ("reaction.count", "Reaction count"), ("reaction.user", "Reacting user"), ("reaction.user.mention", "User mention"),
        ("reaction.message.id", "Message ID"), ("reaction.message.content", "Message content"),
        ("reaction.added", "Reaction added"), ("reaction.removed", "Reaction removed"),
    ],
    "Audit": [
        ("audit.action", "Audit action"), ("audit.action_type", "Action type"), ("audit.executor", "Action executor"),
        ("audit.executor.id", "Executor ID"), ("audit.target", "Target"), ("audit.target.id", "Target ID"),
        ("audit.reason", "Reason"), ("audit.changes", "Changed properties"), ("audit.created_at", "Action timestamp"),
        ("audit.entry_id", "Audit entry ID"),
    ],
    "AutoRole": [
        ("autorole.role", "Assigned role"), ("autorole.role.id", "Role ID"), ("autorole.user", "Assigned user"),
        ("autorole.reason", "Assignment reason"), ("reaction_role.role", "Reaction role"),
        ("reaction_role.emoji", "Trigger emoji"), ("reaction_role.message_id", "Reaction message"),
        ("reaction_role.action", "Add/remove"),
    ],
    "Advanced": [
        ("random", "Random number 1-100"), ("random.1.100", "Random number in range (random.MIN.MAX)"),
        ("random_user", "Random member mention"), ("random_member", "Random member mention"),
        ("random_color", "Random HEX color"), ("server.random_member", "Random server member mention"),
        ("newline", "New line"), ("space", "Space"), ("empty", "Empty string"), ("true", "Boolean true"),
        ("false", "Boolean false"), ("args", "Command arguments"), ("args.1", "First argument"), ("args.2", "Second argument"),
        ("prefix", "Command prefix"), ("command", "Command name"), ("command.author", "Command invoker"),
        ("command.channel", "Command channel"), ("command.id", "Command name"), ("interaction.id", "Interaction ID"),
    ],
}

VARIABLE_CATALOG: list[dict] = [
    {"name": name, "description": desc, "category": cat}
    for cat, items in _VARIABLE_GROUPS.items()
    for name, desc in items
]
KNOWN_VARIABLES = {v["name"] for v in VARIABLE_CATALOG}
ALLOWED_VARIABLES = KNOWN_VARIABLES  # backward-compat alias

_VAR_RE = re.compile(r"\{([^{}]+)\}")
_RANDOM_RANGE_RE = re.compile(r"^random\.(\d+)\.(\d+)$")
_ARGS_INDEX_RE = re.compile(r"^args\.(\d+)$")
_URL_RE = re.compile(r"^https?://", re.IGNORECASE)
_IF_RE = re.compile(r"\{#if\s+([^{}]+)\}(.*?)(?:\{#else\}(.*?))?\{\s*/if\s*\}", re.DOTALL | re.IGNORECASE)


def parse_color(value: Any, default: int = 0x5865F2) -> int:
    if value is None or value == "":
        return default
    if isinstance(value, int):
        color = value
    elif isinstance(value, str):
        raw = value.strip().lstrip("#")
        if not raw:
            return default
        try:
            color = int(raw, 16)
        except ValueError:
            raise ValueError(f"Invalid color: {value!r} (expected hex like #5865F2)")
    else:
        raise ValueError("Invalid color type (expected hex string or int)")
    if not 0 <= color <= 0xFFFFFF:
        raise ValueError("Color out of range (0x000000-0xFFFFFF)")
    return color


def _is_recognized(name: str, custom: Optional[dict] = None) -> bool:
    n = name.strip().lower()
    if n in KNOWN_VARIABLES or _RANDOM_RANGE_RE.match(n) or _ARGS_INDEX_RE.match(n):
        return True
    if custom and n in custom:
        return True
    return False


def _apply_filter(value: str, spec: str) -> str:
    name, _, arg = spec.partition(":")
    fname = name.strip().lower()
    if fname == "upper":
        return value.upper()
    if fname == "lower":
        return value.lower()
    if fname == "capitalize":
        return value.capitalize()
    if fname == "title":
        return value.title()
    if fname == "truncate":
        try:
            limit = int(arg)
        except (TypeError, ValueError):
            return value
        return value[:limit] + ("…" if len(value) > limit and limit > 0 else "")
    if fname == "number":
        try:
            num = float(value.replace(",", ""))
        except (TypeError, ValueError):
            return value
        return f"{int(num):,}" if num == int(num) else f"{num:,}"
    if fname == "date":
        fmt = arg.strip() or "DD/MM/YYYY"
        return _format_date_value(value, fmt)
    # Bare date-format spec, e.g. {date|DD/MM/YYYY} or {time|HH:mm:ss}:
    # the part after "|" is the format itself, not a filter name.
    if any(tok in spec for tok in ("YYYY", "DD", "MM", "HH", "mm", "ss")):
        return _format_date_value(value, spec.strip())
    return value


def _format_date_value(value: str, fmt: str) -> str:
    from datetime import datetime, timezone

    dt = None
    text = str(value).strip()
    try:
        dt = datetime.fromtimestamp(float(text), tz=timezone.utc)
    except (TypeError, ValueError):
        for pattern in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                dt = datetime.strptime(text[:19], pattern).replace(tzinfo=timezone.utc)
                break
            except ValueError:
                continue
    if dt is None:
        return value
    out = fmt
    for token, repl in (
        ("YYYY", dt.strftime("%Y")), ("YY", dt.strftime("%y")),
        ("MM", dt.strftime("%m")), ("DD", dt.strftime("%d")),
        ("HH", dt.strftime("%H")), ("mm", dt.strftime("%M")), ("ss", dt.strftime("%S")),
    ):
        out = out.replace(token, repl)
    return out


def _truthy(value) -> bool:
    if value is None:
        return False
    text = str(value).strip().lower()
    return text not in ("", "unknown", "false", "0", "none")


def _resolve_conditionals(text: str, resolve) -> str:
    # iterative so one nesting level works; bounded passes
    for _ in range(5):
        match = _IF_RE.search(text)
        if not match:
            return text
        expr = match.group(1).strip()
        cond_name = expr.split("|")[0].strip()
        chosen = match.group(2) if _truthy(resolve(cond_name)) else (match.group(3) or "")
        text = text[:match.start()] + chosen + text[match.end():]
    return text


def substitute_variables(text: Optional[str], context: Optional[dict]) -> Optional[str]:
    """Resolve ``{variables}`` with filters and {#if} conditionals.

    Case-insensitive. Recognized-but-missing values fall back to "Unknown"
    (never raises) — see module docstring/spec. No expression evaluation of
    any kind is performed on user-supplied embed content.
    """
    if text is None:
        return None
    import random as _random

    ctx_in = context or {}
    ctx = {str(k).lower(): v for k, v in ctx_in.items()}
    custom = {str(k).lower(): v for k, v in (ctx.pop("_custom", None) or {}).items()}

    def resolve_raw(name: str):
        n = name.strip().lower()
        if n == "newline":
            return "\n"
        if n == "space":
            return " "
        if n == "empty":
            return ""
        if n == "true":
            return "True"
        if n == "false":
            return "False"
        m = _RANDOM_RANGE_RE.match(n)
        if m:
            lo, hi = int(m.group(1)), int(m.group(2))
            if lo > hi:
                lo, hi = hi, lo
            return str(_random.randint(lo, hi))
        if n == "random":
            return str(_random.randint(1, 100))
        if n == "random_color":
            return "#%06X" % _random.randint(0, 0xFFFFFF)
        if n in ("random_user", "random_member", "server.random_member"):
            members = ctx.get("__members__") or []
            return _random.choice(members) if members else "Unknown"
        m = _ARGS_INDEX_RE.match(n)
        if m:
            args = ctx.get("args") or []
            idx = int(m.group(1)) - 1
            return str(args[idx]) if 0 <= idx < len(args) else "Unknown"
        if n == "args":
            args = ctx.get("args") or []
            return " ".join(str(a) for a in args) if args else "Unknown"
        if n in ctx and ctx[n] is not None:
            return str(ctx[n])
        if n in custom:
            return str(custom[n])
        return "Unknown"

    def resolve_with_filters(inner: str) -> str:
        parts = inner.split("|")
        value = str(resolve_raw(parts[0]))
        for spec in parts[1:]:
            value = _apply_filter(value, spec)
        return value

    def _repl(match: "re.Match[str]") -> str:
        return resolve_with_filters(match.group(1))

    text = _resolve_conditionals(text, lambda n: resolve_raw(n))
    return _VAR_RE.sub(_repl, text)


def _clean_url(value: Optional[str], field: str) -> Optional[str]:
    if value is None:
        return None
    url = str(value).strip()
    if not url:
        return None
    if len(url) > 2048 or not _URL_RE.match(url):
        raise ValueError(f"{field} must be an http(s) URL")
    return url


def validate_embed(data: dict, context: Optional[dict] = None, custom_names: Optional[set] = None) -> dict:
    """Validate + normalize an embed payload; substitutes variables when given."""
    if not isinstance(data, dict):
        raise ValueError("Embed payload must be an object")
    fields_in = data.get("fields") or []
    if not isinstance(fields_in, list):
        raise ValueError("fields must be a list")
    if len(fields_in) > FIELDS_MAX:
        raise ValueError(f"At most {FIELDS_MAX} fields are allowed")

    def sub(value, limit, label):
        if value is None:
            return None
        text = str(value)
        # Always reject unknown variable names (typo protection), whether
        # or not a substitution context is available. Guild custom names
        # and names present in the context's _custom map are recognized.
        custom_map = dict((context or {}).get("_custom") or {})
        recognized_custom = {n: None for n in (custom_names or set())} | {str(k).lower(): None for k in custom_map}
        for match in _VAR_RE.finditer(text):
            inner = match.group(1).strip()
            low = inner.lower()
            if low in ("#else", "/if") or low.startswith("#else") or low.startswith("/if"):
                continue
            if low.startswith("#if"):
                inner = inner[3:].strip()
            vname = inner.split("|")[0].strip()
            if not _is_recognized(vname, recognized_custom):
                raise ValueError(f"Unknown variable {{{vname}}}")
        if context is not None:
            text = substitute_variables(text, context)
        if len(text) > limit:
            raise ValueError(f"{label} exceeds {limit} characters")
        return text

    fields = []
    for i, f in enumerate(fields_in):
        if not isinstance(f, dict):
            raise ValueError(f"Field {i + 1} must be an object")
        name = sub(f.get("name"), FIELD_NAME_MAX, f"Field {i + 1} name")
        value = sub(f.get("value"), FIELD_VALUE_MAX, f"Field {i + 1} value")
        if not name or not value:
            raise ValueError(f"Field {i + 1} needs both a name and a value")
        fields.append({"name": name, "value": value, "inline": bool(f.get("inline", False))})

    embed: dict[str, Any] = {
        "title": sub(data.get("title"), TITLE_MAX, "Title"),
        "description": sub(data.get("description"), DESCRIPTION_MAX, "Description"),
        "color": parse_color(data.get("color")),
        "author": None,
        "thumbnail": _clean_url(data.get("thumbnail"), "Thumbnail"),
        "image": _clean_url(data.get("image"), "Image"),
        "footer": None,
        "timestamp": bool(data.get("timestamp", False)),
        "fields": fields,
    }
    author_in = data.get("author") or {}
    if isinstance(author_in, dict) and (author_in.get("name") or author_in.get("icon_url") or author_in.get("url")):
        embed["author"] = {
            "name": sub(author_in.get("name"), AUTHOR_MAX, "Author name"),
            "icon_url": _clean_url(author_in.get("icon_url"), "Author icon"),
            "url": _clean_url(author_in.get("url"), "Author URL"),
        }
    footer_in = data.get("footer") or {}
    if isinstance(footer_in, dict) and (footer_in.get("text") or footer_in.get("icon_url")):
        embed["footer"] = {
            "text": sub(footer_in.get("text"), FOOTER_MAX, "Footer text"),
            "icon_url": _clean_url(footer_in.get("icon_url"), "Footer icon"),
        }
    elif isinstance(footer_in, str) and footer_in:
        embed["footer"] = {"text": sub(footer_in, FOOTER_MAX, "Footer text"), "icon_url": None}

    total = sum(len(str(embed.get(k) or "")) for k in ("title", "description"))
    total += len(str((embed["author"] or {}).get("name") or ""))
    total += len(str((embed["footer"] or {}).get("text") or ""))
    total += sum(len(f["name"]) + len(f["value"]) for f in fields)
    if total > TOTAL_MAX:
        raise ValueError(f"Embed content exceeds Discord's {TOTAL_MAX}-character total limit")
    if not embed["title"] and not embed["description"] and not fields:
        raise ValueError("Embed needs at least a title, description, or field")
    return embed


def build_embed(data: dict, context: Optional[dict] = None):
    """Build a discord.Embed from a validated payload (imports discord lazily)."""
    import discord

    d = validate_embed(data, context)
    embed = discord.Embed(title=d["title"], description=d["description"], color=d["color"])
    if d["author"]:
        embed.set_author(
            name=d["author"]["name"] or "",
            icon_url=d["author"]["icon_url"] or None,
            url=d["author"]["url"] or None,
        )
    if d["thumbnail"]:
        embed.set_thumbnail(url=d["thumbnail"])
    if d["image"]:
        embed.set_image(url=d["image"])
    if d["footer"]:
        embed.set_footer(text=d["footer"]["text"] or "", icon_url=d["footer"]["icon_url"] or None)
    for f in d["fields"]:
        embed.add_field(name=f["name"], value=f["value"], inline=f["inline"])
    if d["timestamp"]:
        embed.timestamp = discord.utils.utcnow()
    return embed


def _dt_date(dt) -> str:
    return dt.strftime("%Y-%m-%d") if dt is not None else "Unknown"


def _dt_unix(dt) -> str:
    try:
        return str(int(dt.timestamp())) if dt is not None else "Unknown"
    except Exception:
        return "Unknown"


def _url(obj) -> str:
    try:
        return str(obj.url) if obj is not None else ""
    except Exception:
        return ""


def _person_vars(prefix: str, obj, guild=None) -> dict:
    """Dotted variables for a User/Member-like object under ``prefix``."""
    if obj is None:
        return {}
    out: dict[str, str] = {}
    name = getattr(obj, "name", "") or ""
    display = getattr(obj, "display_name", None) or name
    uid = getattr(obj, "id", None)
    out[prefix] = f"<@{uid}>" if uid else display
    out[f"{prefix}.name"] = name
    out[f"{prefix}.username"] = name
    out[f"{prefix}.global_name"] = display
    out[f"{prefix}.id"] = str(uid) if uid else "Unknown"
    out[f"{prefix}.mention"] = f"<@{uid}>" if uid else display
    disc = getattr(obj, "discriminator", None)
    out[f"{prefix}.tag"] = f"{name}#{disc}" if disc else name
    out[f"{prefix}.discriminator"] = str(disc) if disc not in (None, "0") else "0"
    out[f"{prefix}.avatar"] = _url(getattr(obj, "avatar", None) or getattr(obj, "display_avatar", None))
    out[f"{prefix}.display_avatar"] = _url(getattr(obj, "display_avatar", None))
    default_avatar = getattr(obj, "default_avatar", None)
    out[f"{prefix}.default_avatar"] = _url(default_avatar)
    out[f"{prefix}.banner"] = _url(getattr(obj, "banner", None))
    accent = getattr(obj, "accent_color", None)
    out[f"{prefix}.accent_color"] = str(accent) if accent is not None else "Unknown"
    out[f"{prefix}.public_flags"] = str(getattr(obj, "public_flags", "Unknown"))
    out[f"{prefix}.bot"] = "True" if getattr(obj, "bot", False) else "False"
    created = getattr(obj, "created_at", None)
    out[f"{prefix}.created_at"] = _dt_date(created)
    out[f"{prefix}.created_timestamp"] = _dt_unix(created)
    # member-ish extras (present on Member)
    if hasattr(obj, "nick"):
        out[f"{prefix}.display_name"] = display
        out[f"{prefix}.nickname"] = getattr(obj, "nick", None) or display
        roles = getattr(obj, "roles", None) or []
        out[f"{prefix}.roles"] = ", ".join(r.mention for r in roles if getattr(r, "id", None) != getattr(guild, "id", None)) or "None"
        out[f"{prefix}.role_count"] = str(len([r for r in roles if getattr(r, "id", None) != getattr(guild, "id", None)]))
        joined = getattr(obj, "joined_at", None)
        out[f"{prefix}.joined_at"] = _dt_date(joined)
        out[f"{prefix}.joined_timestamp"] = _dt_unix(joined)
        if created is not None:
            from datetime import datetime, timezone

            days = (datetime.now(timezone.utc) - created).days
            out[f"{prefix}.account_age"] = f"{days} days"
        out[f"{prefix}.guild_avatar"] = _url(getattr(obj, "display_avatar", None))
        out[f"{prefix}.pending"] = "True" if getattr(obj, "pending", False) else "False"
    return out


def _flatten_section(ctx: dict, prefix: str, section) -> None:
    if not isinstance(section, dict):
        return
    for key, value in section.items():
        if value is None:
            continue
        ctx[f"{prefix}.{str(key).lower()}"] = str(value)


def guild_context(guild, user=None, channel=None, member=None, role=None, message=None,
                  moderator=None, target=None, invite=None, bot=None, prefix=None,
                  command_name=None, interaction_id=None, args=None, voice_channel=None,
                  ticket=None, level=None, economy=None, giveaway=None, reaction=None,
                  audit=None, boost=None, **extra) -> dict:
    """Server-derived variable context for a publish (never client-supplied).

    Optional sections (ticket/level/economy/giveaway/reaction/audit/boost)
    are plain dicts whose keys are flattened under their prefix. Unknown
    extras land flat. Missing data resolves to "Unknown" at substitution.
    """
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)
    unix_now = int(now.timestamp())
    if member is None and user is not None and guild is not None and hasattr(user, "id"):
        member = guild.get_member(user.id)
    person = member or user
    ctx: dict[str, Any] = {}

    # User / member
    ctx.update(_person_vars("user", person, guild))
    ctx.update(_person_vars("member", member or person, guild))
    display = getattr(person, "display_name", None) or getattr(person, "name", "") if person else ""
    ctx.setdefault("username", display or "")
    ctx.setdefault("user_id", str(getattr(person, "id", "")) if person else "")

    # Moderation parties
    ctx.update(_person_vars("moderator", moderator, guild))
    ctx.update(_person_vars("target", target, guild))
    for key in ("reason", "duration", "action", "punishment", "expires_at", "remaining_time",
                "previous_warns", "total_warns", "evidence"):
        if extra.get(key) is not None:
            ctx[key] = str(extra[key])
    if extra.get("case_id") is not None:
        ctx["case"] = str(extra["case_id"])
        ctx["case.id"] = str(extra["case_id"])
    _flatten_section(ctx, "case", extra.get("case") if isinstance(extra.get("case"), dict) else None)
    _flatten_section(ctx, "automod", extra.get("automod") if isinstance(extra.get("automod"), dict) else None)
    if isinstance(extra.get("action"), dict):
        _flatten_section(ctx, "action", extra["action"])
        ctx["action"] = str(extra["action"].get("type") or extra["action"].get("name") or "Unknown")

    # Server / guild
    if guild is not None:
        owner = guild.get_member(guild.owner_id) if hasattr(guild, "get_member") else None
        humans = sum(1 for m in guild.members if not m.bot) if getattr(guild, "members", None) else 0
        bots = sum(1 for m in guild.members if m.bot) if getattr(guild, "members", None) else 0
        boost_count = int(getattr(guild, "premium_subscription_count", 0) or 0)
        boost_level = int(getattr(guild, "premium_tier", 0) or 0)
        goals = {0: 0, 1: 2, 2: 7, 3: 14}
        goal = goals.get(boost_level, 14)
        filled = min(10, int(boost_count / goal * 10)) if goal else 10
        vanity = getattr(guild, "vanity_url_code", None)
        rules_ch = getattr(guild, "rules_channel", None)
        system_ch = getattr(guild, "system_channel", None)
        afk_ch = getattr(guild, "afk_channel", None)
        ctx.update({
            "server": guild.name, "server.name": guild.name, "guild": guild.name,
            "server.id": str(guild.id), "guild.id": str(guild.id),
            "server.icon": _url(getattr(guild, "icon", None)),
            "server.banner": _url(getattr(guild, "banner", None)),
            "server.splash": _url(getattr(guild, "splash", None)),
            "server.description": getattr(guild, "description", None) or "Unknown",
            "server.member_count": str(guild.member_count or 0), "member_count": str(guild.member_count or 0),
            "server.human_count": str(humans), "server.bot_count": str(bots),
            "server.owner": (owner.display_name if owner else str(guild.owner_id)),
            "server.owner_id": str(guild.owner_id), "server.owner_mention": f"<@{guild.owner_id}>",
            "guild_owner": f"<@{guild.owner_id}>",
            "server.created_at": _dt_date(getattr(guild, "created_at", None)),
            "server.created_timestamp": _dt_unix(getattr(guild, "created_at", None)),
            "server.boost_count": str(boost_count), "boost.count": str(boost_count), "boost.total": str(boost_count),
            "server.boost_level": str(boost_level), "boost.level": str(boost_level),
            "server.vanity_url": f"https://discord.gg/{vanity}" if vanity else "Unknown",
            "server.verification_level": str(getattr(guild, "verification_level", "Unknown")),
            "server.premium_progress_bar": "█" * filled + "░" * (10 - filled) + f" {boost_count}/{goal}",
            "server.max_members": str(getattr(guild, "max_members", "Unknown")),
            "server.max_presences": str(getattr(guild, "max_presences", "Unknown") or "Unknown"),
            "server.features": ", ".join(getattr(guild, "features", []) or []) or "Unknown",
            "server.rules_channel": rules_ch.mention if rules_ch else "Unknown",
            "server.system_channel": system_ch.mention if system_ch else "Unknown",
            "server.afk_channel": afk_ch.mention if afk_ch else "Unknown",
            "server.afk_timeout": str(getattr(guild, "afk_timeout", "Unknown")),
            "server.preferred_locale": str(getattr(guild, "preferred_locale", "Unknown")),
            "__members__": [m.mention for m in (getattr(guild, "members", []) or [])][:200],
        })
        if member is not None:
            ids = [getattr(m, "id", None) for m in (getattr(guild, "members", []) or [])]
            if getattr(member, "id", None) in ids:
                ctx["member.join_position"] = str(ids.index(member.id) + 1)

    # Channel
    if channel is not None:
        category = getattr(channel, "category", None)
        ctx.update({
            "channel": f"<#{channel.id}>", "channel.mention": f"<#{channel.id}>",
            "channel.name": channel.name, "channel_name": channel.name,
            "channel.id": str(channel.id),
            "channel.topic": getattr(channel, "topic", None) or "Unknown",
            "channel.category": category.name if category else "Unknown",
            "channel.category_id": str(category.id) if category else "Unknown",
            "channel.position": str(getattr(channel, "position", "Unknown")),
            "channel.type": str(getattr(channel, "type", "Unknown")),
            "channel.created_at": _dt_date(getattr(channel, "created_at", None)),
            "channel.nsfw": "True" if getattr(channel, "nsfw", False) else "False",
            "channel.parent": category.mention if category and hasattr(category, "mention") else "Unknown",
            "channel.url": f"https://discord.com/channels/{guild.id if guild else 0}/{channel.id}",
        })

    # Role
    if role is not None:
        color = getattr(role, "color", None)
        ctx.update({
            "role": role.name, "role.name": role.name, "role.id": str(role.id),
            "role.mention": role.mention,
            "role.color": str(color) if color else "#000000",
            "role.position": str(getattr(role, "position", "Unknown")),
            "role.members": str(len(getattr(role, "members", []) or [])),
            "role.hoist": "True" if getattr(role, "hoist", False) else "False",
            "role.managed": "True" if getattr(role, "managed", False) else "False",
            "role.mentionable": "True" if getattr(role, "mentionable", False) else "False",
            "role.created_at": _dt_date(getattr(role, "created_at", None)),
            "role.icon": _url(getattr(role, "icon", None)),
            "role.unicode_emoji": str(getattr(role, "unicode_emoji", None) or "Unknown"),
        })

    # Message
    if message is not None:
        m_author = getattr(message, "author", None)
        m_channel = getattr(message, "channel", None)
        ctx.update(_person_vars("message.author", m_author, guild))
        ctx.update({
            "message": str(getattr(message, "content", "") or ""),
            "message.content": str(getattr(message, "content", "") or ""),
            "message.id": str(getattr(message, "id", "Unknown")),
            "message.channel": f"<#{m_channel.id}>" if m_channel else "Unknown",
            "message.channel.id": str(getattr(m_channel, "id", "Unknown")),
            "message.guild.id": str(guild.id) if guild else "Unknown",
            "message.created_at": _dt_date(getattr(message, "created_at", None)),
            "message.edited_at": _dt_date(getattr(message, "edited_at", None)),
            "message.jump_url": getattr(message, "jump_url", "Unknown"),
            "message.attachments": ", ".join(a.url for a in getattr(message, "attachments", []) or []) or "Unknown",
            "message.embeds": str(len(getattr(message, "embeds", []) or [])),
            "message.reference": str(getattr(message, "reference", "Unknown")),
            "message.reply": str(getattr(message, "content", "") or ""),
            "message.pinned": "True" if getattr(message, "pinned", False) else "False",
        })

    # Invite / boost / voice sections (objects flattened by attribute name)
    if invite is not None:
        _flatten_section(ctx, "invite", {
            "code": getattr(invite, "code", None), "url": getattr(invite, "url", None),
            "inviter": getattr(invite, "inviter", None), "uses": getattr(invite, "uses", None),
            "max_uses": getattr(invite, "max_uses", None), "max_age": getattr(invite, "max_age", None),
            "channel": getattr(getattr(invite, "channel", None), "mention", None),
            "created_at": _dt_date(getattr(invite, "created_at", None)),
            "temporary": "True" if getattr(invite, "temporary", False) else "False",
            "vanity": "True" if getattr(invite, "vanity", False) else "False",
        })
        inviter = getattr(invite, "inviter", None)
        ctx.update(_person_vars("invite.inviter", inviter, guild))
        ctx["invite.inviter"] = f"<@{inviter.id}>" if inviter is not None and hasattr(inviter, "id") else "Unknown"
    if voice_channel is not None:
        _flatten_section(ctx, "voice", {
            "channel": getattr(voice_channel, "mention", getattr(voice_channel, "name", None)),
            "channel.name": getattr(voice_channel, "name", None),
            "channel.id": str(getattr(voice_channel, "id", "Unknown")),
            "member_count": str(len(getattr(voice_channel, "members", []) or [])),
        })
        v_member = member or person
        if v_member is not None:
            ctx.update(_person_vars("voice.user", v_member, guild))
            state = getattr(v_member, "voice", None)
            ctx["voice.mute"] = "True" if getattr(state, "mute", False) else "False"
            ctx["voice.deaf"] = "True" if getattr(state, "deaf", False) else "False"
            ctx["voice.self_mute"] = "True" if getattr(state, "self_mute", False) else "False"
            ctx["voice.self_deaf"] = "True" if getattr(state, "self_deaf", False) else "False"
            ctx["voice.streaming"] = "True" if getattr(state, "self_video", False) else "False"
            ctx["voice.video"] = "True" if getattr(state, "self_video", False) else "False"
            old_ch = getattr(state, "channel", None)
            ctx["voice.old_channel"] = old_ch.mention if old_ch else "Unknown"
            ctx["voice.new_channel"] = voice_channel.mention if hasattr(voice_channel, "mention") else "Unknown"

    # Flat dict sections supplied by callers (tickets, leveling, economy, ...)
    for prefix, section in (("ticket", ticket), ("level", level), ("giveaway", giveaway),
                            ("reaction", reaction), ("audit", audit), ("boost", boost)):
        _flatten_section(ctx, prefix, section)
    if isinstance(economy, dict):
        for k, v in economy.items():
            if v is not None:
                ctx[str(k).lower()] = str(v)
    if isinstance(level, dict):
        for k, v in level.items():
            if v is not None:
                ctx[str(k).lower()] = str(v)
        lvl_user = level.get("user")
        if lvl_user is not None and not isinstance(lvl_user, dict):
            ctx.update(_person_vars("level.user", lvl_user, guild))

    # Bot
    if bot is not None:
        bot_user = getattr(bot, "user", None)
        ctx.update(_person_vars("bot", bot_user, guild))
        ctx["bot.name"] = getattr(bot_user, "name", "Nylia") if bot_user else "Nylia"
        ctx["bot.mention"] = f"<@{bot_user.id}>" if bot_user else "Unknown"
        ctx["bot.avatar"] = _url(getattr(bot_user, "display_avatar", None)) if bot_user else "Unknown"
        ctx["bot.guild_count"] = str(len(getattr(bot, "guilds", []) or []))
        try:
            ctx["bot.user_count"] = str(sum(g.member_count or 0 for g in bot.guilds))
        except Exception:
            ctx["bot.user_count"] = "Unknown"
        try:
            ctx["bot.latency"] = str(round(bot.latency * 1000))
            ctx["bot.ping"] = ctx["bot.latency"]
        except Exception:
            ctx["bot.latency"] = ctx["bot.ping"] = "Unknown"
        ctx["bot.uptime"] = str(getattr(bot, "uptime", "Unknown"))
        ctx["bot.version"] = "Nylia"
        ctx["bot.shard_id"] = str(getattr(bot, "shard_id", 0))
        ctx["bot.shard_count"] = str(getattr(bot, "shard_count", 1))
        ctx["bot.memory"] = "Unknown"
        ctx["bot.cpu"] = "Unknown"
    if prefix is not None:
        ctx["bot.prefix"] = str(prefix)
        ctx["prefix"] = str(prefix)
    if command_name is not None:
        ctx["command"] = str(command_name)
        ctx["command.id"] = str(command_name)
    if interaction_id is not None:
        ctx["interaction.id"] = str(interaction_id)
    if args is not None:
        ctx["args"] = list(args)

    # Date & time
    ctx.update({
        "date": now.strftime("%Y-%m-%d"), "time": now.strftime("%H:%M UTC"),
        "datetime": now.strftime("%Y-%m-%d %H:%M UTC"),
        "timestamp": str(unix_now), "unix": str(unix_now),
        "year": now.strftime("%Y"), "month": now.strftime("%m"), "day": now.strftime("%d"),
        "hour": now.strftime("%H"), "minute": now.strftime("%M"), "second": now.strftime("%S"),
        "weekday": now.strftime("%A"), "timezone": "UTC",
        "relative_time": f"<t:{unix_now}:R>",
    })

    # Any remaining caller-supplied flat values win last.
    for key, value in extra.items():
        if isinstance(value, dict) or value is None:
            continue
        ctx[str(key).lower()] = str(value)
    return ctx


BUILTIN_TEMPLATES: dict[str, dict] = {
    "blank": {"title": "", "description": "", "color": 0x5865F2, "fields": []},
    "welcome": {
        "title": "Welcome to {server}!",
        "description": "Hey {user}, glad you're here. Check the channels above to get started.",
        "color": 0x57F287,
        "fields": [{"name": "Members", "value": "{member_count}", "inline": True}],
        "footer": {"text": "{server} · {date}"},
    },
    "leave": {
        "title": "Member left",
        "description": "{username} left {server}.",
        "color": 0xED4245,
        "fields": [],
    },
    "moderation": {
        "title": "Moderation notice",
        "description": "Action taken by staff in {server}.",
        "color": 0xFEE75C,
        "fields": [{"name": "Member", "value": "{user}", "inline": True}],
    },
    "announcement": {
        "title": "Announcement",
        "description": "Write your announcement here...",
        "color": 0x5865F2,
        "fields": [],
    },
    "giveaway": {
        "title": "Giveaway",
        "description": "React to enter! Ends {date} at {time}.",
        "color": 0xEB459E,
        "fields": [{"name": "Prize", "value": "TBD", "inline": False}],
    },
    "ticket": {
        "title": "Support tickets",
        "description": "Need help? Open a ticket below and staff will assist you.",
        "color": 0x2B2D31,
        "fields": [],
    },
    "verification": {
        "title": "Verify to continue",
        "description": "Verify yourself to unlock the rest of {server}.",
        "color": 0x57F287,
        "fields": [],
    },
    "server_info": {
        "title": "{server}",
        "description": "Server information",
        "color": 0x5865F2,
        "fields": [
            {"name": "Members", "value": "{member_count}", "inline": True},
            {"name": "Owner", "value": "{guild_owner}", "inline": True},
        ],
    },
}


# ── Storage (templates + publication history) ────────────────────────────────

def _connect(db_path: str = DB_PATH) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def ensure_embed_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS embed_templates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            data_json TEXT NOT NULL,
            created_by INTEGER,
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS embed_publications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            channel_id INTEGER NOT NULL,
            message_id INTEGER,
            template_id INTEGER,
            data_json TEXT NOT NULL,
            created_by INTEGER,
            created_at INTEGER NOT NULL
        )
        """
    )
    conn.commit()


def ensure_custom_variables_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS embed_custom_variables (
            guild_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            value TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            PRIMARY KEY (guild_id, name)
        )
        """
    )
    conn.commit()


def list_custom_variables(guild_id: int, db_path: str = DB_PATH) -> dict:
    with _connect(db_path) as conn:
        ensure_embed_schema(conn)
        ensure_custom_variables_schema(conn)
        rows = conn.execute(
            "SELECT name, value FROM embed_custom_variables WHERE guild_id = ? ORDER BY name", (guild_id,)
        ).fetchall()
    return {r["name"]: r["value"] for r in rows}


def save_custom_variable(guild_id: int, name: str, value: str, db_path: str = DB_PATH) -> dict:
    clean = name.strip().lower()
    if not re.fullmatch(r"[a-z0-9_]+(\.[a-z0-9_]+)*", clean):
        raise ValueError("Custom variable name must be lowercase letters, digits, underscores and dots")
    if clean in KNOWN_VARIABLES:
        raise ValueError(f"Custom variable {{{clean}}} shadows a built-in variable")
    with _connect(db_path) as conn:
        ensure_embed_schema(conn)
        ensure_custom_variables_schema(conn)
        conn.execute(
            "INSERT OR REPLACE INTO embed_custom_variables (guild_id, name, value, created_at) VALUES (?, ?, ?, ?)",
            (guild_id, clean, str(value)[:500], int(time.time())),
        )
        conn.commit()
    return {"name": clean, "value": str(value)[:500]}


def delete_custom_variable(guild_id: int, name: str, db_path: str = DB_PATH) -> bool:
    with _connect(db_path) as conn:
        ensure_embed_schema(conn)
        ensure_custom_variables_schema(conn)
        cur = conn.execute(
            "DELETE FROM embed_custom_variables WHERE guild_id = ? AND name = ?",
            (guild_id, name.strip().lower()),
        )
        conn.commit()
        return cur.rowcount > 0


def _template_row(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "guild_id": str(row["guild_id"]),
        "name": row["name"],
        "embed": json.loads(row["data_json"]),
        "created_by": str(row["created_by"]) if row["created_by"] else None,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def list_templates(guild_id: int, db_path: str = DB_PATH) -> list[dict]:
    with _connect(db_path) as conn:
        ensure_embed_schema(conn)
        rows = conn.execute(
            "SELECT * FROM embed_templates WHERE guild_id = ? ORDER BY name", (guild_id,)
        ).fetchall()
    return [_template_row(r) for r in rows]


def get_template(template_id: int, guild_id: Optional[int] = None, db_path: str = DB_PATH) -> Optional[dict]:
    with _connect(db_path) as conn:
        ensure_embed_schema(conn)
        if guild_id is None:
            row = conn.execute("SELECT * FROM embed_templates WHERE id = ?", (template_id,)).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM embed_templates WHERE id = ? AND guild_id = ?", (template_id, guild_id)
            ).fetchone()
    return _template_row(row) if row else None


def save_template(guild_id: int, name: str, data: dict, created_by: Optional[int] = None,
                  template_id: Optional[int] = None, db_path: str = DB_PATH) -> dict:
    normalized = validate_embed(data, custom_names=set(list_custom_variables(guild_id, db_path)) | set())
    now = int(time.time())
    payload = json.dumps(normalized)
    with _connect(db_path) as conn:
        ensure_embed_schema(conn)
        if template_id:
            conn.execute(
                "UPDATE embed_templates SET name = ?, data_json = ?, updated_at = ? WHERE id = ? AND guild_id = ?",
                (name[:100], payload, now, template_id, guild_id),
            )
            row = conn.execute("SELECT * FROM embed_templates WHERE id = ?", (template_id,)).fetchone()
        else:
            cur = conn.execute(
                "INSERT INTO embed_templates (guild_id, name, data_json, created_by, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (guild_id, name[:100], payload, created_by, now, now),
            )
            row = conn.execute("SELECT * FROM embed_templates WHERE id = ?", (cur.lastrowid,)).fetchone()
        conn.commit()
    return _template_row(row)


def delete_template(template_id: int, guild_id: int, db_path: str = DB_PATH) -> bool:
    with _connect(db_path) as conn:
        ensure_embed_schema(conn)
        cur = conn.execute(
            "DELETE FROM embed_templates WHERE id = ? AND guild_id = ?", (template_id, guild_id)
        )
        conn.commit()
        return cur.rowcount > 0


def ensure_schedules_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS embed_schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            channel_id INTEGER NOT NULL,
            template_id INTEGER,
            data_json TEXT NOT NULL,
            run_at INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            message_id INTEGER,
            error TEXT,
            created_by INTEGER,
            created_at INTEGER NOT NULL
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_embed_schedules_due ON embed_schedules(status, run_at)")
    conn.commit()


def save_schedule(guild_id: int, channel_id: int, run_at: int, data: dict,
                  created_by: Optional[int] = None, template_id: Optional[int] = None,
                  db_path: str = DB_PATH) -> dict:
    normalized = validate_embed(data)
    now = int(time.time())
    with _connect(db_path) as conn:
        ensure_embed_schema(conn)
        ensure_schedules_schema(conn)
        cur = conn.execute(
            "INSERT INTO embed_schedules (guild_id, channel_id, template_id, data_json, run_at, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (guild_id, channel_id, template_id, json.dumps(normalized), int(run_at), created_by, now),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM embed_schedules WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _schedule_row(row)


def _schedule_row(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "guild_id": str(row["guild_id"]),
        "channel_id": str(row["channel_id"]),
        "template_id": row["template_id"],
        "embed": json.loads(row["data_json"]),
        "run_at": row["run_at"],
        "status": row["status"],
        "message_id": str(row["message_id"]) if row["message_id"] else None,
        "error": row["error"],
        "created_by": str(row["created_by"]) if row["created_by"] else None,
        "created_at": row["created_at"],
    }


def list_schedules(guild_id: int, db_path: str = DB_PATH) -> list[dict]:
    with _connect(db_path) as conn:
        ensure_embed_schema(conn)
        ensure_schedules_schema(conn)
        rows = conn.execute(
            "SELECT * FROM embed_schedules WHERE guild_id = ? ORDER BY run_at", (guild_id,)
        ).fetchall()
    return [_schedule_row(r) for r in rows]


def due_schedules(now: Optional[int] = None, db_path: str = DB_PATH) -> list[dict]:
    ts = int(time.time()) if now is None else int(now)
    with _connect(db_path) as conn:
        ensure_embed_schema(conn)
        ensure_schedules_schema(conn)
        rows = conn.execute(
            "SELECT * FROM embed_schedules WHERE status = 'pending' AND run_at <= ? ORDER BY run_at LIMIT 20",
            (ts,),
        ).fetchall()
    return [_schedule_row(r) for r in rows]


def mark_schedule(schedule_id: int, status: str, message_id: Optional[int] = None,
                  error: Optional[str] = None, db_path: str = DB_PATH) -> None:
    with _connect(db_path) as conn:
        ensure_embed_schema(conn)
        ensure_schedules_schema(conn)
        conn.execute(
            "UPDATE embed_schedules SET status = ?, message_id = ?, error = ? WHERE id = ?",
            (status, message_id, (error or "")[:300] or None, schedule_id),
        )
        conn.commit()


def cancel_schedule(schedule_id: int, guild_id: int, db_path: str = DB_PATH) -> bool:
    with _connect(db_path) as conn:
        ensure_embed_schema(conn)
        ensure_schedules_schema(conn)
        cur = conn.execute(
            "UPDATE embed_schedules SET status = 'cancelled' WHERE id = ? AND guild_id = ? AND status = 'pending'",
            (schedule_id, guild_id),
        )
        conn.commit()
        return cur.rowcount > 0


def record_publication(guild_id: int, channel_id: int, message_id: int, data: dict,
                       created_by: Optional[int] = None, template_id: Optional[int] = None,
                       db_path: str = DB_PATH) -> int:
    with _connect(db_path) as conn:
        ensure_embed_schema(conn)
        cur = conn.execute(
            "INSERT INTO embed_publications (guild_id, channel_id, message_id, template_id, data_json, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (guild_id, channel_id, message_id, template_id, json.dumps(data), created_by, int(time.time())),
        )
        conn.commit()
        return int(cur.lastrowid)


def list_publications(guild_id: int, limit: int = 50, db_path: str = DB_PATH) -> list[dict]:
    with _connect(db_path) as conn:
        ensure_embed_schema(conn)
        rows = conn.execute(
            "SELECT * FROM embed_publications WHERE guild_id = ? ORDER BY id DESC LIMIT ?",
            (guild_id, max(1, min(limit, 200))),
        ).fetchall()
    return [
        {
            "id": r["id"],
            "guild_id": str(r["guild_id"]),
            "channel_id": str(r["channel_id"]),
            "message_id": str(r["message_id"]) if r["message_id"] else None,
            "template_id": r["template_id"],
            "embed": json.loads(r["data_json"]),
            "created_by": str(r["created_by"]) if r["created_by"] else None,
            "created_at": r["created_at"],
        }
        for r in rows
    ]
