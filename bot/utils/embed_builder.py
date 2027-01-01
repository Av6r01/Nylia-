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

ALLOWED_VARIABLES = {
    "user", "username", "user_id", "server", "guild", "member_count",
    "channel", "channel_name", "guild_owner", "date", "time",
}
_VAR_RE = re.compile(r"\{([a-z_]+)\}")
_URL_RE = re.compile(r"^https?://", re.IGNORECASE)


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


def substitute_variables(text: Optional[str], context: Optional[dict]) -> Optional[str]:
    """Substitute whitelisted ``{variables}`` only; unknown names are an error.

    Values are stringified plain text — no formatting/expression evaluation of
    any kind is performed on user-supplied embed content.
    """
    if text is None:
        return None
    context = context or {}

    def _repl(match: "re.Match[str]") -> str:
        name = match.group(1)
        if name not in ALLOWED_VARIABLES:
            raise ValueError(
                f"Unknown variable {{{name}}}. Allowed: " + ", ".join(sorted(ALLOWED_VARIABLES))
            )
        return "" if context.get(name) is None else str(context[name])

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


def validate_embed(data: dict, context: Optional[dict] = None) -> dict:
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
        if context is None:
            # No substitution context (e.g. saving a template): keep
            # {variables} intact for publish-time substitution, but still
            # reject unknown variable names.
            for match in _VAR_RE.finditer(text):
                if match.group(1) not in ALLOWED_VARIABLES:
                    raise ValueError(
                        f"Unknown variable {{{match.group(1)}}}. Allowed: " + ", ".join(sorted(ALLOWED_VARIABLES))
                    )
        else:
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


def guild_context(guild, user=None, channel=None) -> dict:
    """Server-derived variable context for a publish (never client-supplied)."""
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)
    member = None
    if user is not None and guild is not None:
        member = guild.get_member(user.id) if hasattr(user, "id") else None
    display = None
    if member is not None:
        display = member.display_name
    elif user is not None:
        display = getattr(user, "display_name", None) or getattr(user, "name", None)
    return {
        "user": f"<@{user.id}>" if user is not None and hasattr(user, "id") else "",
        "username": display or "",
        "user_id": str(user.id) if user is not None and hasattr(user, "id") else "",
        "server": guild.name if guild else "",
        "guild": guild.name if guild else "",
        "member_count": str(guild.member_count or 0) if guild else "",
        "channel": f"<#{channel.id}>" if channel is not None else "",
        "channel_name": channel.name if channel is not None else "",
        "guild_owner": f"<@{guild.owner_id}>" if guild else "",
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M UTC"),
    }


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
    normalized = validate_embed(data)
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
